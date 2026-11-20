"""``SpeechToText`` adapter on faster-whisper (CTranslate2) — Whisper large-v3(-turbo) or PhoWhisper converted to CT2.

Runs fully local (invariant 3). faster-whisper is imported lazily so the rest of the package works without a GPU;
CUDA needs the nvidia-* wheels noted in requirements.txt. PhoWhisper (HF format) must be converted once (pip install
"transformers[torch]" ctranslate2):
    ct2-transformers-converter --model vinai/PhoWhisper-medium --output_dir models/phowhisper-medium-ct2 \
        --copy_files tokenizer.json preprocessor_config.json --quantization int8_float16
"""

from __future__ import annotations

import gc
import math
from pathlib import Path
from typing import Any

from src.v2t.contract.draft import Transcript, TranscriptSegment
from src.v2t.normalize.lexicon import Lexicon


def logprob_to_confidence(avg_logprob: float | None, no_speech_prob: float | None = None) -> float | None:
    """exp(avg_logprob) in [0, 1], damped by the no-speech probability. A UI cue, not a calibrated probability."""
    if avg_logprob is None:
        return None
    c = math.exp(min(0.0, avg_logprob))
    if no_speech_prob is not None:
        c *= 1.0 - min(max(no_speech_prob, 0.0), 1.0)
    return round(max(0.0, min(1.0, c)), 3)


class FasterWhisperStt:
    def __init__(
        self,
        model: str,
        device: str = "cuda",
        compute_type: str = "int8_float16",
        beam_size: int = 5,
        vad_filter: bool = True,
        language: str = "vi",
        lexicon: Lexicon | None = None,
        download_root: str | None = None,
        engine: Any = None,  # injected WhisperModel-like object (tests)
    ):
        self.model_name = Path(model).name if Path(model).exists() else model
        self._model_id = model
        self.device = device
        self.compute_type = compute_type
        self.beam_size = beam_size
        self.vad_filter = vad_filter
        self.language = language
        self.lexicon = lexicon
        self.download_root = download_root
        self._engine = engine
        self.last_audio_duration_s: float | None = None

    def _load(self) -> Any:
        if self._engine is None:
            from faster_whisper import WhisperModel  # noqa: PLC0415 — optional heavy dependency

            self._engine = WhisperModel(
                self._model_id, device=self.device, compute_type=self.compute_type, download_root=self.download_root
            )
        return self._engine

    def close(self) -> None:
        """Free the model (VRAM) — call before loading the LLM on a 6 GB GPU (specs/pipeline.md §6)."""
        self._engine = None
        gc.collect()

    def transcribe(self, audio_path: Path, dictation_id: str) -> Transcript:
        engine = self._load()
        kwargs: dict[str, Any] = {
            "language": self.language,  # forced: auto-detect flips code-switched speech to English
            "beam_size": self.beam_size,
            "vad_filter": self.vad_filter,
            "condition_on_previous_text": False,  # limits hallucinated repetitions on short dictations
        }
        if self.lexicon is not None:
            kwargs["initial_prompt"] = self.lexicon.initial_prompt()
            kwargs["hotwords"] = ", ".join(self.lexicon.hotwords[:80])
        segments, info = engine.transcribe(str(audio_path), **kwargs)
        out: list[TranscriptSegment] = []
        for i, s in enumerate(segments, 1):
            text = (s.text or "").strip()
            if not text:
                continue
            out.append(
                TranscriptSegment(
                    segment_id=f"s{i}",
                    start_s=round(max(0.0, float(s.start)), 2),
                    end_s=round(max(float(s.start), float(s.end)), 2),
                    text=text,
                    confidence=logprob_to_confidence(getattr(s, "avg_logprob", None), getattr(s, "no_speech_prob", None)),
                )
            )
        self.last_audio_duration_s = getattr(info, "duration", None)
        return Transcript(dictation_id=dictation_id, language=self.language, asr_model=self.model_name, segments=out)
