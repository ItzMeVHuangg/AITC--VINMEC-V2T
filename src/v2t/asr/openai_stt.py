"""``SpeechToText`` over the OpenAI audio API (ADR 05 — synthetic data only, Owner-approved).

``whisper-1`` + ``verbose_json`` returns segments with timestamps and avg_logprob/no_speech_prob → evidence and
replay work exactly as with faster-whisper. Other models (e.g. ``gpt-4o-transcribe``) return plain text only: the
text is split into sentences with estimated timestamps and no confidence.
"""

from __future__ import annotations

from pathlib import Path

from src.v2t.asr.faster_whisper import logprob_to_confidence
from src.v2t.asr.text_input import transcript_from_text
from src.v2t.contract.draft import Transcript, TranscriptSegment
from src.v2t.normalize.lexicon import Lexicon

MIME = {".wav": "audio/wav", ".webm": "audio/webm", ".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".m4a": "audio/mp4",
        ".mp4": "audio/mp4", ".flac": "audio/flac"}
PROMPT_CHARS = 800  # whisper prompt budget (~224 tokens)


class OpenAiStt:
    def __init__(self, api_key: str, model: str = "whisper-1", base_url: str = "https://api.openai.com/v1",
                 language: str = "vi", lexicon: Lexicon | None = None, timeout_s: float = 120.0, transport=None):
        self.api_key = api_key
        self.model_name = f"openai:{model}"
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.language = language
        self.lexicon = lexicon
        self.timeout_s = timeout_s
        self.transport = transport
        self.last_audio_duration_s: float | None = None

    @property
    def verbose(self) -> bool:
        return self.model.startswith("whisper")

    def transcribe(self, audio_path: Path, dictation_id: str) -> Transcript:
        import httpx  # noqa: PLC0415

        audio_path = Path(audio_path)
        data = {"model": self.model, "language": self.language, "temperature": "0",
                "response_format": "verbose_json" if self.verbose else "json"}
        if self.verbose:
            data["timestamp_granularities[]"] = "segment"
        if self.lexicon is not None:
            data["prompt"] = self.lexicon.initial_prompt(PROMPT_CHARS)
        mime = MIME.get(audio_path.suffix.lower(), "application/octet-stream")
        with audio_path.open("rb") as fh, httpx.Client(transport=self.transport, timeout=self.timeout_s) as client:
            r = client.post(f"{self.base_url}/audio/transcriptions", data=data,
                            files={"file": (audio_path.name, fh, mime)},
                            headers={"Authorization": f"Bearer {self.api_key}"})
        r.raise_for_status()
        body = r.json()
        self.last_audio_duration_s = body.get("duration")
        if not self.verbose or not body.get("segments"):
            t = transcript_from_text(body.get("text", ""), dictation_id)
            return t.model_copy(update={"asr_model": self.model_name, "language": self.language})
        segs: list[TranscriptSegment] = []
        for s in body["segments"]:
            text = (s.get("text") or "").strip()
            if not text:
                continue
            start = max(0.0, float(s.get("start", 0)))
            segs.append(TranscriptSegment(
                segment_id=f"s{len(segs) + 1}", start_s=round(start, 2),
                end_s=round(max(start, float(s.get("end", start))), 2), text=text,
                confidence=logprob_to_confidence(s.get("avg_logprob"), s.get("no_speech_prob")),
            ))
        return Transcript(dictation_id=dictation_id, language=self.language, asr_model=self.model_name, segments=segs)
