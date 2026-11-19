"""Deterministic post-extraction checks (specs/pipeline.md §5) — applied to rule AND LLM output.

Never "repairs" a value: a field that fails a check is dropped (left ``unknown``) with a PHI-free warning.
- grounding: every quote must appear verbatim (case-insensitive) in its segment
- numbers: a numeric value must appear in its quote ("VAS 6" → 6)
- negation: ``negative`` needs a negation cue in a quote ("không", "âm tính", "no" …) — unknown ≠ negative
- topic: ``negative`` needs a quote that names the field's topic ("Sốt không? – Không" never denies pregnancy)
- vague: ``negative`` built on "không để ý / không nhớ / hình như …" is not a denial
- not_assessed: needs a "chưa khám / chưa làm / not assessed …" cue
- low ASR confidence: kept, flagged "cần nghe lại"
"""

from __future__ import annotations

from src.v2t.contract.catalog import FieldKind, ValueStatus, field_specs
from src.v2t.contract.draft import FieldDraft, Transcript
from src.v2t.contract.result import PipelineWarning, WarningCode
from src.v2t.extract.vocab import NEGATION_CUES, NOT_ASSESSED, VAGUE_ANSWER, topic_terms
from src.v2t.normalize.spoken import numbers_in_text
from src.v2t.text import contains_phrase, fold

# Technical default (not a clinical threshold): faster-whisper exp(avg_logprob) below this → "listen again".
DEFAULT_LOW_CONFIDENCE = 0.6


def _grounded(f: FieldDraft, transcript: Transcript) -> bool:
    for ev in f.evidence:
        seg = transcript.segment(ev.segment_id)
        if seg is None or fold(ev.quote) not in fold(seg.text):
            return False
    return True


def _number_in_quotes(f: FieldDraft) -> bool:
    """The value must be said in a quote, as digits or words ("chắc tầm bảy" → 7)."""
    target = float(f.value)  # type: ignore[arg-type]
    return any(abs(n - target) < 1e-9 for ev in f.evidence for n in numbers_in_text(ev.quote))


def _has_cue(f: FieldDraft, cues: tuple[str, ...]) -> bool:
    return any(contains_phrase(ev.quote, c) for ev in f.evidence for c in cues)


def _on_topic(f: FieldDraft) -> bool:
    """Substring match on folded quotes: topic stems ("pregnan", "confus") are allowed to be word prefixes."""
    quotes = " ".join(fold(ev.quote) for ev in f.evidence)
    return any(t in quotes for t in topic_terms(f.name))


def validate_fields(
    fields: list[FieldDraft], transcript: Transcript, low_confidence: float = DEFAULT_LOW_CONFIDENCE
) -> tuple[list[FieldDraft], list[PipelineWarning]]:
    kept: list[FieldDraft] = []
    warnings: list[PipelineWarning] = []
    seen: set[str] = set()
    for f in fields:
        if f.status is ValueStatus.UNKNOWN:
            continue
        spec = field_specs()[f.name]
        first_seg = f.evidence[0].segment_id if f.evidence else None
        if not _grounded(f, transcript):
            warnings.append(PipelineWarning(code=WarningCode.UNGROUNDED_FIELD_DROPPED, field=f.name, segment_id=first_seg))
            continue
        if spec.kind is FieldKind.NUMBER and f.value is not None and not _number_in_quotes(f):
            warnings.append(PipelineWarning(code=WarningCode.VALUE_NOT_IN_EVIDENCE, field=f.name, segment_id=first_seg))
            continue
        if f.status is ValueStatus.NEGATIVE and not _has_cue(f, NEGATION_CUES):
            warnings.append(PipelineWarning(code=WarningCode.NEGATION_NOT_IN_EVIDENCE, field=f.name, segment_id=first_seg))
            continue
        if f.status is ValueStatus.NEGATIVE and _has_cue(f, VAGUE_ANSWER):
            warnings.append(PipelineWarning(code=WarningCode.NEGATION_VAGUE, field=f.name, segment_id=first_seg))
            continue
        if f.status is ValueStatus.NEGATIVE and not _on_topic(f):
            warnings.append(PipelineWarning(code=WarningCode.NEGATION_OFF_TOPIC, field=f.name, segment_id=first_seg))
            continue
        if f.status is ValueStatus.NOT_ASSESSED and not _has_cue(f, NOT_ASSESSED):
            warnings.append(
                PipelineWarning(code=WarningCode.NOT_ASSESSED_NOT_IN_EVIDENCE, field=f.name, segment_id=first_seg)
            )
            continue
        if not spec.multiple:
            if f.name in seen:
                continue
            seen.add(f.name)
        for ev in f.evidence:
            seg = transcript.segment(ev.segment_id)
            if seg is not None and seg.confidence is not None and seg.confidence < low_confidence:
                warnings.append(PipelineWarning(code=WarningCode.LOW_ASR_CONFIDENCE, field=f.name, segment_id=seg.segment_id))
                break
        kept.append(f)
    return kept, warnings
