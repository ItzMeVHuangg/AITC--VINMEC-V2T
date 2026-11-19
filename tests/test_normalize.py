import json
from pathlib import Path

import pytest

from src.v2t.contract.draft import Transcript
from src.v2t.normalize.lexicon import DEFAULT_LEXICON, load_lexicon, parse_lexicon
from src.v2t.normalize.normalizer import RuleNormalizer

CASES = sorted((Path(__file__).parents[1] / "eval" / "scripts").glob("case_*.json"))


@pytest.fixture(scope="module")
def norm() -> RuleNormalizer:
    return RuleNormalizer()


@pytest.mark.parametrize(
    ("spoken", "written"),
    [
        ("thoát vị đĩa đệm lờ bốn lờ năm", "thoát vị đĩa đệm L4-L5"),
        ("lờ năm ét một", "L5-S1"),
        ("hẹp ống sống xê năm xê sáu", "hẹp ống sống C5-C6"),
        ("L 5 S 1", "L5-S1"),
        ("xẹp tê mười hai lờ một", "xẹp T12-L1"),
        ("L4 L5", "L4-L5"),
        ("VAS sáu", "VAS 6"),
        ("VAS sáu phẩy năm", "VAS 6.5"),
        ("đau khoảng ba tuần", "đau khoảng 3 tuần"),
        ("hai mươi năm nay", "20 năm nay"),  # 25 is "hai mươi lăm"
        ("ông năm mươi lăm tuổi", "ông 55 tuổi"),
        ("sức cơ bốn trên năm", "sức cơ 4/5"),
        ("đau 7 trên 10", "đau 7/10"),
        ("cân nặng năm mươi hai kg", "cân nặng 52 kg"),
        ("eGFR ba mươi tám", "eGFR 38"),
        ("lát xếch dương tính bốn mươi lăm độ", "Lasègue dương tính 45 độ"),
        ("em rờ i cột sống thắt lưng", "MRI cột sống thắt lưng"),
        ("x quang cột sống", "X-quang cột sống"),
        ("thoát vị đĩa đện", "thoát vị đĩa đệm"),  # fuzzy correction
    ],
)
def test_spoken_to_written(norm, spoken, written):
    assert norm.normalize_text(spoken)[0] == written


@pytest.mark.parametrize(
    "text",
    [
        "Tê mặt ngoài cẳng chân trái, không yếu chân.",  # "tê" is numbness, not T
        "không sốt, một số triệu chứng",  # "không" is never 0
        "sức cơ hai chân 5/5",  # "hai chân" stays words
        "mổ L4-L5 năm 2021",  # year, not "5 năm"
        "trượt L4 trên L5 độ 1",  # not a score
        "L3 L5",  # non-adjacent levels are not joined
        "vitamin C 500",
    ],
)
def test_leaves_ordinary_text_alone(norm, text):
    assert norm.normalize_text(text)[0] == text


def test_keeps_raw_text_only_when_changed(norm):
    t = Transcript(dictation_id="d", asr_model="m", segments=[
        {"segment_id": "s1", "start_s": 0, "end_s": 1, "text": "VAS sáu"},
        {"segment_id": "s2", "start_s": 1, "end_s": 2, "text": "Không sốt."},
    ])
    out = norm.normalize(t)
    assert out.segments[0].text == "VAS 6" and out.segments[0].raw_text == "VAS sáu"
    assert out.segments[1].raw_text is None
    assert [s.segment_id for s in out.segments] == ["s1", "s2"]
    assert norm.last_changes == 1


@pytest.mark.parametrize("path", CASES, ids=lambda p: p.stem)
def test_gold_transcripts_are_already_written_form(norm, path):
    """Gold transcripts = ideal ASR + normalizer output, so normalizing must not change them (quotes stay valid)."""
    t = Transcript(**json.loads(path.read_text(encoding="utf-8"))["transcript"])
    assert [s.text for s in norm.normalize(t).segments] == [s.text for s in t.segments]


def test_lexicon_size_and_aliases():
    lex = load_lexicon(DEFAULT_LEXICON)
    assert len(lex.terms) >= 150
    assert lex.aliases["lát xếch"] == "Lasègue"
    assert "Lasègue" in lex.hotwords
    assert len(lex.initial_prompt()) <= 600


def test_parse_lexicon_ignores_comments():
    lex = parse_lexicon("# c\nMRI | em rờ i\n\nSLR\n")
    assert lex.terms == ("MRI", "SLR") and lex.aliases == {"em rờ i": "MRI"}
