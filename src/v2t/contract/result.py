"""Pipeline output (``DictationResult``) and clinician review → AITC export (specs/form_contract.md).

``DictationResult`` keeps what ``to_aitc_raw`` drops: segment timestamps (audio playback), warnings and a PHI-free
trace. The review export marks only clinician-confirmed fields as ``clinician_verified``.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.v2t.contract.catalog import ValueStatus
from src.v2t.contract.draft import FieldDraft, FormDraft, Transcript, to_aitc_raw


class WarningCode(StrEnum):
    UNGROUNDED_FIELD_DROPPED = "UNGROUNDED_FIELD_DROPPED"  # evidence quote not found verbatim
    VALUE_NOT_IN_EVIDENCE = "VALUE_NOT_IN_EVIDENCE"  # number not present in its quote → dropped
    NEGATION_NOT_IN_EVIDENCE = "NEGATION_NOT_IN_EVIDENCE"  # "negative" without a negation cue → unknown
    NEGATION_OFF_TOPIC = "NEGATION_OFF_TOPIC"  # "negative" whose quotes never mention the field's topic → unknown
    NEGATION_VAGUE = "NEGATION_VAGUE"  # "negative" built on a vague answer ("không để ý", "không nhớ") → unknown
    NOT_ASSESSED_NOT_IN_EVIDENCE = "NOT_ASSESSED_NOT_IN_EVIDENCE"  # "not_assessed" without "chưa khám…" → unknown
    LOW_ASR_CONFIDENCE = "LOW_ASR_CONFIDENCE"  # evidence segment needs listening again
    MIXED_MENTIONS = "MIXED_MENTIONS"  # same finding dictated with different statuses
    INVALID_EXTRACTION = "INVALID_EXTRACTION"  # extractor item failed schema validation → dropped
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE"  # LLM call failed; rule results only
    EMPTY_TRANSCRIPT = "EMPTY_TRANSCRIPT"


class PipelineWarning(BaseModel):
    """No PHI: codes, field names and segment ids only."""

    model_config = ConfigDict(extra="forbid")

    code: WarningCode
    field: str | None = None
    segment_id: str | None = None
    detail: str | None = None


class Trace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    durations_ms: dict[str, int] = Field(default_factory=dict)
    extractor: str = ""
    prompt_version: str | None = None
    normalizer_changes: int = 0
    audio_duration_s: float | None = None


class DictationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dictation_id: str
    case_id: str
    asr_model: str
    transcript: Transcript  # normalized text; each changed segment keeps ``raw_text``
    draft: FormDraft
    warnings: list[PipelineWarning] = Field(default_factory=list)
    trace: Trace = Field(default_factory=Trace)


# ---------------------------------------------------------------- clinician review → AITC


class ReviewAction(StrEnum):
    ACCEPT = "accept"
    EDIT = "edit"
    REJECT = "reject"


class FieldDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    index: int = Field(ge=0)  # position in draft.fields
    action: ReviewAction
    status: ValueStatus | None = None  # EDIT only
    value: str | float | None = None  # EDIT only


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verified_by: str = Field(min_length=1)
    decisions: list[FieldDecision] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique(self) -> Review:
        idx = [d.index for d in self.decisions]
        if len(idx) != len(set(idx)):
            raise ValueError("one decision per field index")
        return self


class ReviewStats(BaseModel):
    accepted: int = 0
    edited: int = 0
    rejected: int = 0
    undecided: int = 0


def apply_review(draft: FormDraft, review: Review) -> tuple[dict, ReviewStats]:
    """AITC raw input after clinician review.

    - accept → ``ai_inferred`` + ``clinician_verified`` + ``verified_by``
    - edit   → the clinician authored the value: ``clinician_entry`` + ``clinician_verified``
    - reject → omitted
    - no decision → stays ``unverified`` (invariant 1: never auto-confirmed)
    """
    decisions = {d.index: d for d in review.decisions}
    for i in decisions:
        if i >= len(draft.fields):
            raise ValueError(f"decision index {i} out of range")
    stats = ReviewStats()
    kept: list[FieldDraft] = []
    marks: list[tuple[str, ReviewAction | None]] = []
    for i, f in enumerate(draft.fields):
        d = decisions.get(i)
        if f.status is ValueStatus.UNKNOWN:
            continue
        if d is None:
            stats.undecided += 1
            kept.append(f)
            marks.append((f.name, None))
        elif d.action is ReviewAction.REJECT:
            stats.rejected += 1
        elif d.action is ReviewAction.ACCEPT:
            stats.accepted += 1
            kept.append(f)
            marks.append((f.name, ReviewAction.ACCEPT))
        else:
            stats.edited += 1
            status = d.status or f.status
            value = None if status in (ValueStatus.UNKNOWN, ValueStatus.NOT_ASSESSED) else d.value
            edited = FieldDraft(name=f.name, status=status, value=value, evidence=f.evidence, confidence=None)
            if edited.status is ValueStatus.UNKNOWN:  # clinician cleared it
                continue
            kept.append(edited)
            marks.append((f.name, ReviewAction.EDIT))

    raw = to_aitc_raw(FormDraft(case_id=draft.case_id, dictation_id=draft.dictation_id, fields=kept))
    # Walk entries in the same order as ``kept`` to attach verification.
    cursor: dict[str, int] = {}
    for name, action in marks:
        entry = raw["fields"][name]
        if isinstance(entry, list):
            k = cursor.get(name, 0)
            cursor[name] = k + 1
            entry = entry[k]
        if action is None:
            continue
        entry["verification_status"] = "clinician_verified"
        entry["verified_by"] = review.verified_by
        if action is ReviewAction.EDIT:
            entry["source_type"] = "clinician_entry"
    return raw, stats

