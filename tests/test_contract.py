import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.v2t.contract.catalog import FieldKind, field_specs, load_catalog
from src.v2t.contract.draft import FieldDraft, FormDraft, Transcript, to_export, ungrounded_fields

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_dictation_001.json"


@pytest.fixture
def sample() -> tuple[Transcript, FormDraft]:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return Transcript(**data["transcript"]), FormDraft(**data["draft"])


GROUPS = {"symptoms", "neuro_exam", "history", "paraclinical", "assessment", "red_flags", "medication_safety"}


def test_catalog_has_unique_field_names():
    names = [f["name"] for f in load_catalog()["fields"]]
    assert len(names) == len(set(names)) == len(field_specs()) == 53


def test_catalog_is_valid():
    """form_catalog.json is edited by hand: every field must be renderable and checkable."""
    assert load_catalog()["version"]
    for spec in field_specs().values():
        assert spec.group in GROUPS, spec.name
        assert spec.label_vi.strip(), spec.name
        assert spec.name.isidentifier() and spec.name == spec.name.lower(), spec.name
        if spec.kind is FieldKind.NUMBER:
            assert spec.min_value is not None and spec.max_value is not None and spec.min_value < spec.max_value, spec.name
        if spec.multiple:
            assert spec.kind is FieldKind.TEXT, spec.name


def test_fixture_is_grounded(sample):
    transcript, draft = sample
    assert ungrounded_fields(draft, transcript) == []


def test_fabricated_quote_is_detected(sample):
    transcript, draft = sample
    draft.fields.append(
        FieldDraft(name="allergies", status="present", value="Penicillin",
                   evidence=[{"segment_id": "s2", "quote": "dị ứng penicillin"}])
    )
    assert ungrounded_fields(draft, transcript) == ["allergies"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "favorite_color", "status": "present", "value": "blue", "evidence": [{"segment_id": "s1", "quote": "x"}]},
        {"name": "numbness", "status": "present", "value": "x", "evidence": [{"segment_id": "s1", "quote": "x"}]},
        {"name": "pain_vas", "status": "present", "value": 11, "evidence": [{"segment_id": "s1", "quote": "x"}]},
        {"name": "chief_complaint", "status": "present", "value": "đau lưng"},  # no evidence
        {"name": "reflexes", "status": "not_assessed", "value": "x", "evidence": [{"segment_id": "s1", "quote": "x"}]},
    ],
)
def test_invalid_field_drafts_rejected(kwargs):
    with pytest.raises(ValidationError):
        FieldDraft(**kwargs)


def test_export_shape(sample):
    _, draft = sample
    raw = to_export(draft)
    assert raw["source"] == {"source_type": "ai_inferred", "source_id": "DICT_MOCK_001"}
    assert "weakness" not in raw["fields"]  # unknown omitted
    assert isinstance(raw["fields"]["mri_report_text"], list)
    assert all(
        (e if isinstance(e, dict) else e[0])["verification_status"] == "unverified" for e in raw["fields"].values()
    )
