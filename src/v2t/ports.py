"""Ports (interfaces) for every swappable stage of the pipeline (specs/pipeline.md).

Adapters (faster-whisper, rule-based / LLM extractors...) implement these; business code depends on the
Protocols only. ``src/v2t/container.py`` is the single composition root that wires them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from src.v2t.contract.draft import FieldDraft, Transcript
from src.v2t.contract.result import PipelineWarning
from src.v2t.doctors import Doctor
from src.v2t.patients import Patient


@dataclass
class Extraction:
    """Extractor output: candidate fields (not yet grounding-checked) + PHI-free warnings."""

    fields: list[FieldDraft] = field(default_factory=list)
    warnings: list[PipelineWarning] = field(default_factory=list)
    prompt_version: str | None = None


class SpeechToText(Protocol):
    """Stages 1–2: audio file (any format ffmpeg/PyAV decodes) -> segmented transcript. Must run on-prem."""

    model_name: str

    def transcribe(self, audio_path: Path, dictation_id: str) -> Transcript: ...


class TranscriptNormalizer(Protocol):
    """Stage 3: spoken-form -> written-form (numbers, spine levels, medical term correction).

    Keeps segment ids/timestamps; a changed segment keeps its original text in ``raw_text``.
    """

    def normalize(self, transcript: Transcript) -> Transcript: ...


class FormExtractor(Protocol):
    """Stage 4: transcript -> grounded field candidates. Never invents un-dictated values.

    ``only`` restricts extraction to these field names (used to let the LLM fill what rules left empty).
    """

    name: str

    def extract(self, transcript: Transcript, only: frozenset[str] | None = None) -> Extraction: ...


class PatientDirectory(Protocol):
    """The clinic's patient database: administrative data a visit starts from (ADR 12). Read-only."""

    def list(self) -> list[Patient]: ...

    def get(self, patient_id: str) -> Patient | None: ...


class DoctorDirectory(Protocol):
    """The clinic's staff directory: the examining doctor's name, specialty and clinic (ADR 13). Read-only."""

    def list(self) -> list[Doctor]: ...

    def get(self, doctor_id: str) -> Doctor | None: ...
