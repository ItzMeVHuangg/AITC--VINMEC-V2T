"""T-002 acceptance + eval harness smoke tests (gold cases are 100% synthetic)."""

import json
from collections import Counter
from pathlib import Path

import pytest

from src.v2t.contract.draft import FormDraft, Transcript, ungrounded_fields
from src.v2t.eval.metrics import entity_accuracy, score_extraction, term_error_rate, value_similarity, wer_cer

SCRIPTS = Path(__file__).parents[1] / "eval" / "scripts"
CASES = sorted(SCRIPTS.glob("case_*.json"))


def load(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    return d, Transcript(**d["transcript"]), FormDraft(**d["gold"])


def test_at_least_20_conversation_cases_both_styles():
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in CASES]
    styles = Counter(d["style"] for d in docs)
    assert len(CASES) >= 20 and styles["C1"] >= 5 and styles["C2"] >= 5
    assert all(d["format"] == "conversation" for d in docs)
    # speaker roles only in the reading script, never in the transcript (ASR has no diarization)
    assert all(len(d["script"]) == len(d["transcript"]["segments"]) for d in docs)


@pytest.mark.parametrize("path", CASES, ids=lambda p: p.stem)
def test_gold_is_valid_grounded_synthetic(path):
    d, t, g = load(path)
    assert "SYNTHETIC" in d["_comment"] and d["case_id"].startswith("MOCK_")
    assert g.dictation_id == t.dictation_id and ungrounded_fields(g, t) == []
    assert (SCRIPTS / f"{path.stem}.txt").is_file()


def test_gold_covers_negative_not_assessed_and_unknown():
    statuses = Counter(f.status.value for p in CASES for f in load(p)[2].fields)
    assert statuses["negative"] >= 10 and statuses["not_assessed"] >= 3 and statuses["positive"] >= 10
    # unknown = everything not mentioned: each case leaves most of the 53 fields empty
    assert all(len(load(p)[2].fields) < 30 for p in CASES)


def test_score_extraction_counts():
    gold = FormDraft(case_id="MOCK", dictation_id="d", fields=[
        {"name": "fever", "status": "negative", "evidence": [{"segment_id": "s1", "quote": "không sốt"}]},
        {"name": "pain_vas", "status": "present", "value": 6, "evidence": [{"segment_id": "s1", "quote": "VAS 6"}]},
    ])
    pred = FormDraft(case_id="MOCK", dictation_id="d", fields=[
        {"name": "pain_vas", "status": "present", "value": 6, "evidence": [{"segment_id": "s1", "quote": "VAS 6"}]},
        {"name": "numbness", "status": "negative", "evidence": [{"segment_id": "s1", "quote": "không tê"}]},
    ])
    sc = score_extraction(pred, gold)
    assert (sc.tp, sc.fp, sc.fn, sc.hallucinated) == (1, 1, 1, 1)
    assert sc.dangerous_negatives == 1  # gold unknown predicted negative
    assert sc.status_confusion[("negative", "unknown")] == 1


def test_value_similarity():
    assert value_similarity(6.0, 6) == 1.0 and value_similarity(5, 6) == 0.0
    assert value_similarity("hai chân 5/5, Lasègue", "hai chân 5/5") == 1.0
    assert value_similarity(None, None) is None


def test_asr_metrics():
    wer, cer = wer_cer("Thoát vị đĩa đệm L4-L5.", "thoát vị đĩa đệm L4-L5")
    assert wer == 0 and cer == 0
    mter, n = term_error_rate("thoát vị đĩa đệm, Lasègue dương tính", "thoát vị đĩa đệm, la sê gơ dương tính",
                              ["thoát vị đĩa đệm", "Lasègue"])
    assert n == 2 and mter == 0.5
    acc = entity_accuracy("L4-L5, VAS 6", "L4 L5, VAS 6")
    assert acc["spine_levels"] == 0.0 and acc["numbers"] == 1.0


@pytest.mark.parametrize("path", CASES, ids=lambda p: p.stem)
def test_gold_passes_validators(path):
    """Every gold field survives the deterministic checks (they must never drop a correct field)."""
    from src.v2t.validate.checks import validate_fields

    _, t, g = load(path)
    kept, warnings = validate_fields(g.fields, t)
    assert [w.code.value for w in warnings] == [] and len(kept) == len(g.fields)
