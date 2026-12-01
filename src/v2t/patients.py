"""Patient directory adapter (ADR 12): administrative data the visit starts from.

The clinic's patient database supplies name, birth date, sex, address and payer; the visit never asks for them again.
This adapter reads a JSON file. The repository ships synthetic patients only (invariant 5); a connection to the
hospital information system is another adapter behind ``ports.PatientDirectory``.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DEFAULT_PATIENTS = Path(__file__).resolve().parents[2] / "eval" / "patients" / "synthetic_patients.json"


YES_NO_UNKNOWN = Literal["Không", "Không xác định", "Có"]
CARRYABLE = ("medical_history", "allergy_status", "allergens", "home_medication_status", "home_medications")


class LastVisit(BaseModel):
    """What the previous visit recorded (ADR 13). Fields in ``CARRYABLE`` can be carried into the new record."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    visit_date: str
    diagnosis: str = Field(default="", max_length=400)
    medical_history: str | None = Field(default=None, max_length=4000)
    allergy_status: YES_NO_UNKNOWN | None = None
    allergens: str | None = Field(default=None, max_length=400)
    home_medication_status: YES_NO_UNKNOWN | None = None
    home_medications: tuple[dict[str, str], ...] | None = None

    @field_validator("visit_date")
    @classmethod
    def _iso_visit(cls, value: str) -> str:
        return date.fromisoformat(value).isoformat()

    def carried(self) -> dict:
        """Carryable values present in this visit."""
        return {name: getattr(self, name) for name in CARRYABLE if getattr(self, name) not in (None, "", ())}


class Patient(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    patient_id: str = Field(min_length=1, max_length=100)
    patient_name: str = Field(min_length=1, max_length=200)
    birth_date: str
    sex: Literal["Nam", "Nữ", "Khác"]
    address: str = Field(default="", max_length=400)
    payer_type: Literal["BHYT", "Thu phí", "Miễn", "Khác"]
    insurance_number: str | None = Field(default=None, max_length=50)
    last_visit: LastVisit | None = None

    @field_validator("birth_date")
    @classmethod
    def _iso_date(cls, value: str) -> str:
        return date.fromisoformat(value).isoformat()


class JsonPatientDirectory:
    """Loads once at start-up; ids must be unique."""

    def __init__(self, path: Path = DEFAULT_PATIENTS):
        rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        patients = [Patient.model_validate(row) for row in rows]
        self._by_id = {p.patient_id: p for p in patients}
        if len(self._by_id) != len(patients):
            raise ValueError("duplicate patient_id in the patient directory")

    def list(self) -> list[Patient]:
        return sorted(self._by_id.values(), key=lambda p: p.patient_id)

    def get(self, patient_id: str) -> Patient | None:
        return self._by_id.get(patient_id)
