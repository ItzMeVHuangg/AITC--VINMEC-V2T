"""Doctor directory adapter (ADR 13): who examines, with their specialty, clinic and default phrases.

The repository ships synthetic doctors only; the hospital's staff directory is another adapter behind
``ports.DoctorDirectory``. Phrases are defaults: each doctor's own phrases are kept on their workstation.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

DEFAULT_DOCTORS = Path(__file__).resolve().parents[2] / "eval" / "doctors" / "synthetic_doctors.json"


class Doctor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    doctor_id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    title: str = Field(default="", max_length=50)
    specialty: str = Field(default="", max_length=200)
    clinic: str = Field(default="", max_length=200)
    phrases: dict[str, tuple[str, ...]] = Field(default_factory=dict)


class JsonDoctorDirectory:
    def __init__(self, path: Path = DEFAULT_DOCTORS):
        rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        doctors = [Doctor.model_validate(row) for row in rows]
        self._by_id = {d.doctor_id: d for d in doctors}
        if len(self._by_id) != len(doctors):
            raise ValueError("duplicate doctor_id in the doctor directory")

    def list(self) -> list[Doctor]:
        return sorted(self._by_id.values(), key=lambda d: d.doctor_id)

    def get(self, doctor_id: str) -> Doctor | None:
        return self._by_id.get(doctor_id)
