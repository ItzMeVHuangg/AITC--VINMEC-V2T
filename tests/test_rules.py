import pytest

from src.v2t.asr.text_input import transcript_from_text
from src.v2t.contract.draft import FormDraft, ungrounded_fields
from src.v2t.extract.rules import RuleExtractor


def run(text: str) -> dict:
    t = transcript_from_text(text, "d1")
    ex = RuleExtractor().extract(t)
    draft = FormDraft(case_id="MOCK_T", dictation_id="d1", fields=ex.fields)
    assert ungrounded_fields(draft, t) == []  # grounded by construction
    return {f.name: f for f in ex.fields}


@pytest.mark.parametrize(
    ("text", "name", "status"),
    [
        ("Không sốt.", "fever", "negative"),
        ("Có sốt về chiều.", "fever", "positive"),
        ("Không có tiền sử ung thư.", "history_of_cancer", "negative"),
        ("Chưa từng bị ung thư.", "history_of_cancer", "negative"),
        ("Lasègue âm tính.", "straight_leg_raise", "negative"),
        ("Lasègue dương tính 45 độ.", "straight_leg_raise", "positive"),
        ("Chưa làm Lasègue.", "straight_leg_raise", "not_assessed"),
        ("Lasègue chưa làm.", "straight_leg_raise", "not_assessed"),
        ("Chưa hỏi về cảm giác vùng yên ngựa.", "saddle_anaesthesia", "not_assessed"),
        ("Tiểu không tự chủ.", "bowel_bladder_symptoms", "positive"),  # "không" inside the trigger
        ("No fever.", "fever", "negative"),
        ("Hoffmann negative.", "upper_motor_neuron_signs", "negative"),
        ("Sụt cân không rõ nguyên nhân.", "unexplained_weight_loss", "positive"),
    ],
)
def test_finding_status(text, name, status):
    assert run(text)[name].status.value == status


def test_negation_scope_is_per_clause():
    f = run("Đau lan xuống chân trái, không tê, có yếu chân.")
    assert f["radiating_pain"].status.value == "positive"
    assert f["numbness"].status.value == "negative"
    assert f["weakness"].status.value == "positive"


def test_negation_before_trigger_only():
    f = run("Tê chân trái và không yếu cơ.")
    assert f["numbness"].status.value == "positive"
    assert f["weakness"].status.value == "negative"


@pytest.mark.parametrize("text", ["Không rõ có sốt hay không.", "Nghi sốt.", "Buồn nôn.", "Yếu tố nguy cơ cao.", "Đã gây tê."])
def test_uncertain_or_unrelated_mentions_stay_silent(text):
    f = run(text)
    assert not {"fever", "repeated_vomiting", "weakness", "numbness"} & set(f)


def test_not_mentioned_is_not_negative():
    f = run("Đau thắt lưng lan xuống chân trái.")
    assert "fever" not in f and "bowel_bladder_symptoms" not in f


def test_section_headers_and_numbers():
    f = run(
        "Bệnh nhân nam 45 tuổi, cân nặng 70 kg. Lý do khám: đau thắt lưng. Thời gian: khoảng 3 tuần. VAS 6. "
        "Khám thần kinh: sức cơ hai chân 5/5, cảm giác bình thường, phản xạ chưa khám. eGFR 85. Dị ứng: không."
    )
    assert f["age_years"].value == 45 and f["weight_kg"].value == 70 and f["egfr"].value == 85
    assert f["chief_complaint"].value == "đau thắt lưng"
    assert f["symptom_duration"].value == "khoảng 3 tuần"
    assert f["pain_vas"].value == 6
    assert f["motor_strength"].value == "hai chân 5/5"
    assert f["sensory_exam"].value == "bình thường"
    assert f["reflexes"].status.value == "not_assessed" and f["reflexes"].value is None
    assert f["allergies"].value == "không"
    assert "bilateral_radicular_symptoms" not in f  # "hai chân" without a symptom word


def test_exam_value_stops_at_next_finding():
    f = run("Sức cơ hai chân 5/5, Lasègue dương tính bên trái, không rối loạn cơ tròn.")
    assert f["motor_strength"].value == "hai chân 5/5"


def test_free_text_duration_and_score():
    f = run("Anh 29 tuổi, đau lưng lan xuống chân phải khoảng 2 tuần nay. Đau 7/10.")
    assert f["symptom_duration"].value == "khoảng 2 tuần nay"
    assert f["pain_vas"].value == 7


def test_history_duration_is_not_symptom_duration():
    f = run("Đã mổ thoát vị đĩa đệm L4-L5 năm 2021.")
    assert "symptom_duration" not in f


def test_mixed_mentions_positive_wins_with_warning():
    t = transcript_from_text("Hoffmann dương tính bên phải, Babinski âm tính.", "d1")
    ex = RuleExtractor().extract(t)
    umn = next(f for f in ex.fields if f.name == "upper_motor_neuron_signs")
    assert umn.status.value == "positive"
    assert any(w.code == "MIXED_MENTIONS" for w in ex.warnings)


def test_multiple_value_field_keeps_each_report():
    f = RuleExtractor().extract(transcript_from_text("MRI: thoát vị L4-L5. MRI cổ: hẹp C5-C6.", "d")).fields
    assert [x.name for x in f].count("mri_report_text") == 2


def test_only_filter():
    ex = RuleExtractor().extract(transcript_from_text("Không sốt. VAS 6.", "d"), only=frozenset({"pain_vas"}))
    assert [f.name for f in ex.fields] == ["pain_vas"]


@pytest.mark.parametrize(
    "text",
    ["Có sốt không?", "Bà có đang uống thuốc chống đông không?", "Có dị ứng thuốc gì không?",
     "Chị bao nhiêu tuổi?", "Có tê chân không", "Any numbness?"],
)
def test_questions_are_not_findings(text):
    assert run(text) == {}


@pytest.mark.parametrize(
    ("text", "name", "status"),
    [
        ("Huyết áp thì có, còn thuốc chống đông thì không.", "anticoagulant_use", "negative"),
        ("Hơi buồn nôn nhưng chưa nôn.", "repeated_vomiting", "negative"),
        ("Không, không sốt.", "fever", "negative"),
        ("Có, chiều chiều hay sốt.", "fever", "positive"),
        ("My leg isn't weak though.", "weakness", "negative"),
    ],
)
def test_conversational_answers(text, name, status):
    assert run(text)[name].status.value == status


@pytest.mark.parametrize("text", [
    "Nếu chân yếu đi hoặc bí tiểu thì vào viện ngay.",
    "Có yếu tay thì khám ngay, hẹn hai tuần.",
    "Đau đầu tăng hay nôn nhiều thì báo ngay.",
    "If your arm gets weak or you have trouble walking, come back right away.",
    "No MRI for now unless you get weakness or bladder problems.",
])
def test_return_precautions_are_not_findings(text):
    """Advice names findings the patient does not have (T-045)."""
    fields = run(text)
    assert not {"weakness", "bowel_bladder_symptoms", "repeated_vomiting"} & fields.keys()


def test_patient_conditional_and_chu_yeu_stay_correct():
    assert run("Đi bộ lâu thì đau tăng, tê chân trái.")["numbness"].status == "positive"
    assert "weakness" not in run("6 điểm, có hôm 7, mà chủ yếu là 6.")
