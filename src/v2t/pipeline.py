"""DictationService — the sequential pipeline (specs/pipeline.md): ASR → normalize → extract → validate.

Depends on ports only; ``container.service_from_env`` wires adapters. The trace holds timings and counts,
never transcript text or field values (PHI).
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from src.v2t.asr.text_input import transcript_from_text
from src.v2t.contract.catalog import field_specs
from src.v2t.contract.draft import FormDraft, Transcript
from src.v2t.contract.result import DictationResult, PipelineWarning, Trace, WarningCode
from src.v2t.ports import FormExtractor, SpeechToText, TranscriptNormalizer
from src.v2t.validate.checks import DEFAULT_LOW_CONFIDENCE, validate_fields

if TYPE_CHECKING:
    from src.v2t.outpatient import SpokenExtractor


def new_dictation_id() -> str:
    return "dict_" + uuid.uuid4().hex[:12]


class DictationService:
    def __init__(
        self,
        normalizer: TranscriptNormalizer,
        extractor: FormExtractor,
        stt: SpeechToText | None = None,
        low_confidence: float = DEFAULT_LOW_CONFIDENCE,
        before_extract: Callable[[], None] | None = None,  # e.g. free ASR VRAM before the LLM runs
        spoken_extractor: SpokenExtractor | None = None,
    ):
        self.stt = stt
        self.normalizer = normalizer
        self.extractor = extractor
        self.low_confidence = low_confidence
        self.before_extract = before_extract
        self.spoken_extractor = spoken_extractor

    @property
    def asr_ready(self) -> bool:
        return self.stt is not None

    def transcribe(self, audio_path: Path, dictation_id: str | None = None) -> Transcript:
        """ASR only (raw, not normalized) — used by the live web view, which re-extracts on the growing transcript."""
        if self.stt is None:
            raise RuntimeError("ASR is not configured (set ASR_MODEL, or OPENAI_API_KEY with V2T_PROVIDER=openai)")
        return self.stt.transcribe(Path(audio_path), dictation_id or new_dictation_id())

    def run_audio(self, audio_path: Path, case_id: str, dictation_id: str | None = None) -> DictationResult:
        did = dictation_id or new_dictation_id()
        t0 = time.perf_counter()
        transcript = self.transcribe(audio_path, did)
        asr_ms = int((time.perf_counter() - t0) * 1000)
        result = self.run_transcript(transcript, case_id)
        result.trace.durations_ms = {"asr": asr_ms, **result.trace.durations_ms}
        result.trace.audio_duration_s = getattr(self.stt, "last_audio_duration_s", None)
        return result

    def run_text(self, text: str, case_id: str, dictation_id: str | None = None) -> DictationResult:
        return self.run_transcript(transcript_from_text(text, dictation_id or new_dictation_id()), case_id)

    def run_transcript(self, transcript: Transcript, case_id: str) -> DictationResult:
        durations: dict[str, int] = {}
        warnings: list[PipelineWarning] = []

        t = time.perf_counter()
        normalized = self.normalizer.normalize(transcript)
        durations["normalize"] = int((time.perf_counter() - t) * 1000)

        if not any(s.text.strip() for s in normalized.segments):
            warnings.append(PipelineWarning(code=WarningCode.EMPTY_TRANSCRIPT))

        if self.before_extract is not None:
            self.before_extract()
        t = time.perf_counter()
        extraction = self.extractor.extract(normalized)
        durations["extract"] = int((time.perf_counter() - t) * 1000)
        warnings += extraction.warnings

        t = time.perf_counter()
        fields, check_warnings = validate_fields(extraction.fields, normalized, self.low_confidence)
        durations["validate"] = int((time.perf_counter() - t) * 1000)
        warnings += check_warnings
        order = {name: i for i, name in enumerate(field_specs())}
        fields.sort(key=lambda f: order[f.name])  # form order for review (stable for multiple-value fields)

        draft = FormDraft(case_id=case_id, dictation_id=normalized.dictation_id, fields=fields)
        return DictationResult(
            dictation_id=normalized.dictation_id,
            case_id=case_id,
            asr_model=normalized.asr_model,
            transcript=normalized,
            draft=draft,
            warnings=warnings,
            trace=Trace(
                durations_ms=durations,
                extractor=getattr(self.extractor, "name", type(self.extractor).__name__),
                prompt_version=extraction.prompt_version,
                normalizer_changes=getattr(self.normalizer, "last_changes", 0),
            ),
        )
