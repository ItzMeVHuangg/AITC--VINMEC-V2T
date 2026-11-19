from src.v2t.contract.draft import FieldDraft, Transcript
from src.v2t.validate.checks import validate_fields

T = Transcript(dictation_id="d", asr_model="m", segments=[
    {"segment_id": "s1", "start_s": 0, "end_s": 2, "text": "Có sốt, VAS 6.", "confidence": 0.9},
    {"segment_id": "s2", "start_s": 2, "end_s": 4, "text": "Phản xạ chưa khám, không tê.", "confidence": 0.4},
])


def fd(name, status, value=None, seg="s1", quote="x"):
    return FieldDraft(name=name, status=status, value=value, evidence=[{"segment_id": seg, "quote": quote}])


def codes(ws):
    return [(w.code.value, w.field) for w in ws]


def test_ungrounded_quote_dropped():
    kept, ws = validate_fields([fd("allergies", "present", "penicillin", quote="dị ứng penicillin")], T)
    assert kept == [] and codes(ws) == [("UNGROUNDED_FIELD_DROPPED", "allergies")]


def test_number_must_appear_in_quote():
    kept, ws = validate_fields([fd("pain_vas", "present", 8, quote="VAS 6")], T)
    assert kept == [] and codes(ws) == [("VALUE_NOT_IN_EVIDENCE", "pain_vas")]
    kept, _ = validate_fields([fd("pain_vas", "present", 6, quote="VAS 6")], T)
    assert len(kept) == 1


def test_negative_without_negation_cue_becomes_unknown():
    """An LLM saying fever=negative while quoting 'Có sốt' must never pass (unknown ≠ negative)."""
    kept, ws = validate_fields([fd("fever", "negative", quote="Có sốt")], T)
    assert kept == [] and codes(ws) == [("NEGATION_NOT_IN_EVIDENCE", "fever")]


def test_not_assessed_needs_cue():
    kept, ws = validate_fields([fd("reflexes", "not_assessed", seg="s2", quote="Phản xạ")], T)
    assert kept == [] and codes(ws) == [("NOT_ASSESSED_NOT_IN_EVIDENCE", "reflexes")]


def test_low_confidence_flagged_but_kept():
    kept, ws = validate_fields([fd("numbness", "negative", seg="s2", quote="không tê")], T)
    assert len(kept) == 1 and codes(ws) == [("LOW_ASR_CONFIDENCE", "numbness")]


def test_single_value_duplicates_collapsed():
    kept, _ = validate_fields([fd("fever", "positive", quote="sốt"), fd("fever", "positive", quote="Có sốt")], T)
    assert len(kept) == 1


def test_number_said_in_words_is_grounded():
    t = Transcript(dictation_id="d", asr_model="m", segments=[
        {"segment_id": "s1", "start_s": 0, "end_s": 1, "text": "Đau mấy điểm trên 10?"},
        {"segment_id": "s2", "start_s": 1, "end_s": 2, "text": "Chắc tầm bảy."},
    ])
    f = FieldDraft(name="pain_vas", status="present", value=7,
                   evidence=[{"segment_id": "s1", "quote": "Đau mấy điểm"}, {"segment_id": "s2", "quote": "tầm bảy"}])
    kept, ws = validate_fields([f], t)
    assert len(kept) == 1 and ws == []


def test_negative_from_answer_segment_passes():
    t = Transcript(dictation_id="d", asr_model="m", segments=[
        {"segment_id": "s1", "start_s": 0, "end_s": 1, "text": "Đi tiểu đi cầu bình thường chứ?"},
        {"segment_id": "s2", "start_s": 1, "end_s": 2, "text": "Dạ bình thường."},
    ])
    f = FieldDraft(name="bowel_bladder_symptoms", status="negative",
                   evidence=[{"segment_id": "s1", "quote": "Đi tiểu đi cầu"}, {"segment_id": "s2", "quote": "Dạ bình thường"}])
    assert len(validate_fields([f], t)[0]) == 1


def test_negative_must_quote_its_topic():
    """An LLM mapping 'Sốt không? – Không' onto pregnancy must not produce pregnancy=negative."""
    t = Transcript(dictation_id="d", asr_model="m", segments=[
        {"segment_id": "s1", "start_s": 0, "end_s": 1, "text": "Sốt không?"},
        {"segment_id": "s2", "start_s": 1, "end_s": 2, "text": "Không."},
    ])
    ev = [{"segment_id": "s1", "quote": "Sốt không"}, {"segment_id": "s2", "quote": "Không"}]
    kept, ws = validate_fields([FieldDraft(name="pregnancy", status="negative", evidence=ev),
                                FieldDraft(name="fever", status="negative", evidence=ev)], t)
    assert [f.name for f in kept] == ["fever"]
    assert codes(ws) == [("NEGATION_OFF_TOPIC", "pregnancy")]


def test_vague_answer_is_not_a_negative():
    t = Transcript(dictation_id="d", asr_model="m", segments=[
        {"segment_id": "s1", "start_s": 0, "end_s": 1, "text": "Vùng hậu môn, chỗ ngồi có tê không?"},
        {"segment_id": "s2", "start_s": 1, "end_s": 2, "text": "Cái đó... tôi cũng không để ý."},
    ])
    f = FieldDraft(name="saddle_anaesthesia", status="negative",
                   evidence=[{"segment_id": "s1", "quote": "Vùng hậu môn, chỗ ngồi có tê không"},
                             {"segment_id": "s2", "quote": "tôi cũng không để ý"}])
    kept, ws = validate_fields([f], t)
    assert kept == [] and codes(ws) == [("NEGATION_VAGUE", "saddle_anaesthesia")]
