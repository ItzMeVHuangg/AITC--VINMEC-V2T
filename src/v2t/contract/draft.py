"""Transcript + form draft models and the export to AITC's raw input shape (specs/form_contract.md).

Invariants enforced here (AGENT.md §1b):
- Every non-unknown field carries evidence: a verbatim quote from one transcript segment (grounded or silent).
- Output is always a draft: provenance = ``ai_inferred`` + ``unverified`` until a clinician confirms it.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.v2t.contract.catalog import FieldKind, ValueStatus, field_specs

SOURCE_TYPE_DRAFT = "ai_inferred"  # AITC SourceType; a dedicated "voice_dictation" value is OQ-04


class TranscriptSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    segment_id: str = Field(min_length=1)
    start_s: float = Field(ge=0)
    end_s: float = Field(ge=0)
    text: str
    confidence: float | None = Field(default=None, ge=0, le=1)
    raw_text: str | None = None  # ASR output before normalization; set only when the normalizer changed it


class Transcript(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dictation_id: str = Field(min_length=1)
    language: str = "vi"
    asr_model: str = Field(min_length=1)
    segments: list[TranscriptSegment] = Field(default_factory=list)

    def segment(self, segment_id: str) -> TranscriptSegment | None:
        return next((s for s in self.segments if s.segment_id == segment_id), None)


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    segment_id: str = Field(min_length=1)
    quote: str = Field(min_length=1)  # verbatim substring of the segment text


class FieldDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    status: ValueStatus
    value: str | float | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def _consistent(self) -> FieldDraft:
        spec = field_specs().get(self.name)
        if spec is None:
            raise ValueError(f"unknown field name: {self.name}")
        if self.status not in spec.allowed_statuses():
            raise ValueError(f"status {self.status.value} not allowed for {spec.kind.value} field {self.name}")
        if self.status in (ValueStatus.UNKNOWN, ValueStatus.NOT_ASSESSED) and self.value is not None:
            raise ValueError(f"{self.name}: value must be empty when status is {self.status.value}")
        if self.status is ValueStatus.PRESENT and (self.value is None or self.value == ""):
            raise ValueError(f"{self.name}: status present requires a value")
        if spec.kind is FieldKind.NUMBER and self.value is not None:
            if isinstance(self.value, str):
                raise ValueError(f"{self.name}: numeric field requires a number")
            if spec.min_value is not None and self.value < spec.min_value:
                raise ValueError(f"{self.name}: below scale minimum")
            if spec.max_value is not None and self.value > spec.max_value:
                raise ValueError(f"{self.name}: above scale maximum")
        if spec.kind is FieldKind.TEXT and self.value is not None and not isinstance(self.value, str):
            raise ValueError(f"{self.name}: text field requires a string")
        if self.status is not ValueStatus.UNKNOWN and not self.evidence:
            raise ValueError(f"{self.name}: recorded value requires evidence from the transcript")
        return self


class FormDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(min_length=1)
    dictation_id: str = Field(min_length=1)
    fields: list[FieldDraft] = Field(default_factory=list)

    @model_validator(mode="after")
    def _cardinality(self) -> FormDraft:
        counts: dict[str, int] = {}
        for f in self.fields:
            counts[f.name] = counts.get(f.name, 0) + 1
        for name, n in counts.items():
            if n > 1 and not field_specs()[name].multiple:
                raise ValueError(f"field {name} allows a single value")
        return self


def ungrounded_fields(draft: FormDraft, transcript: Transcript) -> list[str]:
    """Names of fields whose evidence does not appear verbatim in the transcript (must be dropped/flagged)."""
    if draft.dictation_id != transcript.dictation_id:
        return [f.name for f in draft.fields if f.evidence]
    bad: list[str] = []
    for f in draft.fields:
        for ev in f.evidence:
            seg = transcript.segment(ev.segment_id)
            if seg is None or ev.quote.casefold() not in seg.text.casefold():
                bad.append(f.name)
                break
    return bad


def to_aitc_raw(draft: FormDraft) -> dict:
    """Export to the raw input accepted by AITC ``src.processing.normalize.normalize_case``.

    Unknown fields are omitted (AITC materializes missing catalogue fields as ``unknown`` itself).
    """
    out_fields: dict[str, object] = {}
    for f in draft.fields:
        if f.status is ValueStatus.UNKNOWN:
            continue
        entry: dict[str, object] = {
            "status": f.status.value,
            "source_type": SOURCE_TYPE_DRAFT,
            "source_id": draft.dictation_id,
            "source_location": "transcript " + ",".join(e.segment_id for e in f.evidence),
            "verification_status": "unverified",
        }
        if f.value is not None:
            entry["value"] = f.value
        if field_specs()[f.name].multiple:
            out_fields.setdefault(f.name, [])
            out_fields[f.name].append(entry)  # type: ignore[union-attr]
        else:
            out_fields[f.name] = entry
    return {
        "case_id": draft.case_id,
        "source": {"source_type": SOURCE_TYPE_DRAFT, "source_id": draft.dictation_id},
        "fields": out_fields,
    }
