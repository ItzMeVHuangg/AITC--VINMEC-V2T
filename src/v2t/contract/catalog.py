"""Read-only view of the form definition ``form_catalog.json`` (specs/form_contract.md, ADR 09)."""

from __future__ import annotations

import json
from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict

CATALOG_PATH = Path(__file__).with_name("form_catalog.json")


class FieldKind(StrEnum):
    FINDING = "finding"
    TEXT = "text"
    NUMBER = "number"


class ValueStatus(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    PRESENT = "present"
    NOT_ASSESSED = "not_assessed"
    UNKNOWN = "unknown"


FINDING_STATUSES = frozenset({ValueStatus.POSITIVE, ValueStatus.NEGATIVE, ValueStatus.NOT_ASSESSED, ValueStatus.UNKNOWN})
VALUE_STATUSES = frozenset({ValueStatus.PRESENT, ValueStatus.NOT_ASSESSED, ValueStatus.UNKNOWN})


class FieldSpec(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    group: str
    kind: FieldKind
    label_vi: str
    min_value: float | None = None
    max_value: float | None = None
    multiple: bool = False

    def allowed_statuses(self) -> frozenset[ValueStatus]:
        return FINDING_STATUSES if self.kind is FieldKind.FINDING else VALUE_STATUSES


@lru_cache(maxsize=1)
def load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def field_specs() -> dict[str, FieldSpec]:
    return {f["name"]: FieldSpec(**f) for f in load_catalog()["fields"]}
