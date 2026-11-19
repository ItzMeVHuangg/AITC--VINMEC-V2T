import json
import os
import subprocess
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.v2t.contract.catalog import field_specs, load_snapshot
from src.v2t.contract.draft import FieldDraft, FormDraft, Transcript, to_aitc_raw, ungrounded_fields

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_dictation_001.json"
AITC_REPO = Path(os.environ.get("AITC_REPO", Path(__file__).resolve().parents[2] / "AITC--VINMEC"))


@pytest.fixture
def sample() -> tuple[Transcript, FormDraft]:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return Transcript(**data["transcript"]), FormDraft(**data["draft"])


def test_snapshot_has_unique_field_names():
    names = [f["name"] for f in load_snapshot()["fields"]]
    assert len(names) == len(set(names)) == len(field_specs())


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
    raw = to_aitc_raw(draft)
    assert raw["source"] == {"source_type": "ai_inferred", "source_id": "DICT_MOCK_001"}
    assert "weakness" not in raw["fields"]  # unknown omitted
    assert isinstance(raw["fields"]["mri_report_text"], list)
    assert all(
        (e if isinstance(e, dict) else e[0])["verification_status"] == "unverified" for e in raw["fields"].values()
    )


@pytest.mark.skipif(not (AITC_REPO / "src" / "processing" / "normalize.py").is_file(), reason="AITC repo not found")
def test_export_accepted_by_aitc_normalize(sample):
    """Round-trip through AITC's real normalize_case (subprocess: both repos use the `src` package)."""
    _, draft = sample
    code = (
        "import json,sys;from src.processing.normalize import normalize_case;"
        "r=normalize_case(json.load(sys.stdin));"
        "print(json.dumps({'issues':[i.code for i in r.issues if i.severity!='info'],"
        "'recorded':sorted({f.name for f in r.case.fields if f.status!='unknown'})}))"
    )
    proc = subprocess.run(
        [os.sys.executable, "-c", code], input=json.dumps(to_aitc_raw(draft)), cwd=AITC_REPO,
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    result = json.loads(proc.stdout)
    assert result["issues"] == []
    assert result["recorded"] == sorted(f.name for f in draft.fields if f.status != "unknown")


@pytest.mark.skipif(not (AITC_REPO / "src" / "domain" / "clinical_case.py").is_file(), reason="AITC repo not found")
def test_snapshot_matches_current_aitc_catalog():
    """Fails when AITC changed clinical_case.py → run scripts/sync_form_catalog.py (AGENT.md §5)."""
    import hashlib

    current = hashlib.sha256((AITC_REPO / "src" / "domain" / "clinical_case.py").read_bytes()).hexdigest()
    assert load_snapshot()["source"]["sha256"] == current, "form_catalog.json is stale: re-run sync_form_catalog.py"
