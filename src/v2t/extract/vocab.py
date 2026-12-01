"""Vocabulary of the rule extractor: section headers, finding triggers, status cues (vi + en).

Data, not logic — reviewed by the clinical mentor together with eval/lexicon (OQ-06). Triggers map ONLY literal
wording to a field ("loãng xương" → osteoporosis); no clinical inference (a drug name never implies a drug class).
"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------- status cues

NEGATION_PRE = (
    "không có", "không bị", "không thấy", "không ghi nhận", "không dùng", "không", "chưa từng bị", "chưa từng",
    "chưa bao giờ", "chưa có", "chưa", "phủ nhận", "no", "denies", "denied", "without", "negative for", "not",
    "isn't", "doesn't", "don't", "never", "none",
)
# after the trigger: "Lasègue âm tính", "thuốc chống đông thì không", "đi tiểu vẫn bình thường"
NEGATION_POST = ("âm tính", "(-)", "negative", "thì không", "thì chưa", "bình thường", "normal")
POSITIVE_POST = ("dương tính", "(+)", "positive")
NOT_ASSESSED = (
    "chưa khám", "chưa thăm khám", "chưa đánh giá", "chưa hỏi", "chưa làm", "chưa kiểm tra", "không đánh giá",
    "not assessed", "not examined", "not tested", "not asked",
)
UNCERTAIN_PRE = ("không rõ", "chưa rõ", "không nhớ", "nghi ngờ", "nghi", "có thể", "possible", "possibly", "suspected", "?")

# A denial that is really "I don't know": never enough for a "negative" (invariant 2).
VAGUE_ANSWER = (
    "không để ý", "không nhớ", "không rõ", "chưa rõ", "không biết", "không chắc", "hình như", "chắc không",
    "có lẽ", "không dám chắc", "don't know", "not sure", "don't remember", "i guess", "maybe",
)

# every cue the negation validator accepts as proof of a "negative" status
NEGATION_CUES = NEGATION_PRE + NEGATION_POST


# ---------------------------------------------------------------- findings


@dataclass(frozen=True)
class Trigger:
    phrase: str
    fields: tuple[str, ...]
    requires: tuple[str, ...] = ()  # at least one of these words must appear in the clause
    excludes: tuple[str, ...] = ()  # skip when the trigger sits inside one of these phrases


_SYMPTOM_WORDS = ("đau", "tê", "yếu", "pain", "numbness", "weakness")


def _t(fields: str | tuple[str, ...], *phrases: str, requires: tuple[str, ...] = (), excludes: tuple[str, ...] = ()):
    fs = (fields,) if isinstance(fields, str) else fields
    return [Trigger(p, fs, requires, excludes) for p in phrases]


FINDING_TRIGGERS: tuple[Trigger, ...] = tuple(
    _t("radiating_pain", "đau lan", "lan xuống", "lan ra", "lan tới", "lan dọc", "đau kiểu rễ", "radiating", "radiates")
    + _t("numbness", "tê bì", "tê", "dị cảm", "numbness", "numb", excludes=("gây tê", "thuốc tê"))
    + _t("weakness", "yếu cơ", "yếu liệt", "yếu", "weakness", "weak", excludes=("yếu tố", "chủ yếu", "thận yếu"))
    + _t("straight_leg_raise", "nghiệm pháp nâng chân thẳng", "nâng chân thẳng", "Lasègue", "SLR", "straight leg raise")
    + _t("bowel_bladder_symptoms", "rối loạn cơ tròn", "rối loạn đại tiểu tiện", "rối loạn tiểu tiện", "bí tiểu",
         "tiểu không tự chủ", "đại tiện không tự chủ", "són tiểu", "bowel or bladder dysfunction",
         "bladder dysfunction", "bowel dysfunction", "urinary retention", "incontinence")
    + _t("saddle_anaesthesia", "tê vùng yên ngựa", "tê yên ngựa", "mất cảm giác vùng yên ngựa",
         "giảm cảm giác vùng yên ngựa", "cảm giác vùng yên ngựa", "saddle anesthesia", "saddle anaesthesia",
         "saddle numbness")
    + _t("bilateral_radicular_symptoms", "cả hai chân", "hai chân", "hai bên chân", "both legs", "bilateral leg",
         requires=_SYMPTOM_WORDS)
    + _t("progressive_neuro_deficit", "tiến triển nhanh", "rapidly progressive", "progressive weakness")
    + _t(("progressive_neuro_deficit", "weakness"), "yếu tăng dần")
    + _t(("progressive_neuro_deficit", "numbness"), "tê tăng dần")
    + _t("gait_disturbance", "rối loạn dáng đi", "dáng đi bất thường", "đi lại loạng choạng", "đi loạng choạng",
         "loạng choạng", "mất thăng bằng", "vấp ngã", "gait disturbance", "unsteady gait")
    + _t("hand_clumsiness", "vụng về bàn tay", "vụng về", "khó cài cúc", "khó cầm nắm", "làm rơi đồ", "rơi đồ",
         "hand clumsiness", "clumsy")
    + _t("upper_motor_neuron_signs", "dấu hiệu neuron vận động trên", "Hoffmann", "Babinski", "tăng phản xạ",
         "clonus", "upper motor neuron")
    + _t("non_mechanical_pain", "đau về đêm", "tăng về đêm", "đau cả về đêm", "đau cả khi nghỉ", "cả khi nghỉ",
         "đau liên tục", "không giảm khi nghỉ", "night pain", "rest pain")
    + _t("thoracic_pain", "đau cột sống ngực", "đau lưng ngực", "thoracic pain", "thoracic back pain")
    + _t("fever", "sốt", "fever", excludes=("hạ sốt",))
    + _t("unexplained_weight_loss", "sụt cân", "giảm cân", "weight loss")
    + _t("history_of_cancer", "tiền sử ung thư", "ung thư", "khối u ác tính", "history of cancer", "cancer")
    + _t("immunosuppression", "suy giảm miễn dịch", "corticoid kéo dài", "ức chế miễn dịch", "HIV",
         "immunosuppression", "long-term steroids")
    + _t("iv_drug_use", "tiêm chích ma túy", "tiêm chích", "IV drug use", "intravenous drug")
    + _t("significant_trauma", "chấn thương", "tai nạn giao thông", "tai nạn", "ngã từ trên cao", "ngã cao",
         "significant trauma", "trauma")
    + _t("osteoporosis", "loãng xương", "osteoporosis")
    + _t("head_injury", "chấn thương sọ não", "chấn thương đầu", "va đập đầu", "đập đầu", "head injury", "head trauma")
    + _t("thunderclap_headache", "đau đầu dữ dội đột ngột", "đau đầu sét đánh", "như sét đánh", "kiểu sét đánh",
         "thunderclap")
    + _t("altered_consciousness", "rối loạn ý thức", "thay đổi ý thức", "giảm ý thức", "mất ý thức", "lú lẫn",
         "lơ mơ", "confusion", "altered consciousness", "loss of consciousness")
    + _t("seizure", "co giật", "động kinh", "seizure", "seizures")
    + _t("new_focal_deficit", "dấu thần kinh khu trú", "dấu hiệu thần kinh khu trú", "liệt nửa người",
         "focal deficit", "focal neurological deficit")
    + _t(("new_focal_deficit", "weakness"), "yếu nửa người")
    + _t("repeated_vomiting", "nôn nhiều lần", "nôn vọt", "nôn", "vomiting", excludes=("buồn nôn",))
    + _t("anticoagulant_use", "thuốc chống đông", "chống đông", "kháng đông", "chống kết tập tiểu cầu",
         "anticoagulant", "anticoagulants", "antiplatelet")
    + _t("renal_impairment", "suy thận", "renal impairment", "kidney failure")
    + _t("hepatic_impairment", "suy gan", "hepatic impairment", "liver failure")
    + _t("pregnancy", "đang mang thai", "mang thai", "có thai", "pregnant", "pregnancy")
    + _t("breastfeeding", "cho con bú", "breastfeeding")
)


# ---------------------------------------------------------------- section headers (kiểu A)


@dataclass(frozen=True)
class Header:
    phrase: str
    field: str | None  # None = group header ("Khám thần kinh:") — stripped, not a field
    stop_at_findings: bool = False  # end the value at the next comma-clause that starts a finding/negation
    not_followed_by: tuple[str, ...] = ()


def _h(field: str | None, *phrases: str, stop: bool = False, not_followed_by: tuple[str, ...] = ()):
    return [Header(p, field, stop, not_followed_by) for p in phrases]


HEADERS: tuple[Header, ...] = tuple(
    _h("chief_complaint", "lý do khám", "lý do vào viện", "lý do đến khám", "đến khám vì", "khám vì",
       "chief complaint")
    + _h("symptom_duration", "thời gian triệu chứng", "thời gian", "khởi phát", "duration", stop=True)
    + _h("motor_strength", "sức cơ", "motor strength", "motor", "strength", stop=True)
    + _h("sensory_exam", "cảm giác", "sensory", "sensation", stop=True)
    + _h("reflexes", "phản xạ", "reflexes", stop=True, not_followed_by=("ánh sáng",))
    + _h("medical_history", "tiền sử bệnh", "tiền sử", "bệnh nền", "past medical history", "medical history",
         stop=True)
    + _h("previous_surgery", "tiền sử phẫu thuật", "tiền sử mổ", "đã phẫu thuật", "đã mổ", "surgical history",
         stop=True)
    + _h("prior_treatment", "điều trị trước đó", "điều trị trước", "đã điều trị", "prior treatment")
    + _h("current_medications", "thuốc đang dùng", "đang dùng thuốc", "đang dùng", "đang uống",
         "current medications", "medications", stop=True)
    + _h("allergies", "tiền sử dị ứng", "dị ứng", "allergies", "allergic to")
    + _h("mri_report_text", "phim MRI", "MRI", "cộng hưởng từ", "chụp cộng hưởng từ")
    + _h("xray_report_text", "X-quang", "xray", "x-ray")
    + _h("emg_eeg_report_text", "điện cơ", "EMG", "điện não", "EEG")
    + _h("other_tests", "cận lâm sàng khác", "xét nghiệm", "CT", "other tests")
    + _h("working_diagnosis", "chẩn đoán sơ bộ", "chẩn đoán làm việc", "chẩn đoán", "hướng tới chẩn đoán",
         "hướng tới", "diagnosis", "impression")
    + _h("icd10", "mã ICD-10", "mã ICD", "ICD-10", "ICD")
    + _h("clinician_notes", "ghi chú", "notes", "note")
    + _h("clinician_red_flag_notes", "dấu hiệu cảnh báo", "red flags", "red flag")
    + _h(None, "khám thần kinh thấy", "khám thần kinh", "khám thấy", "khám lâm sàng", "triệu chứng", "bệnh sử",
         "cận lâm sàng", "neuro exam", "neurological exam", "examination", "exam")
)

HEADER_PREFIXES = ("có",)  # "Có tiền sử loãng xương" → header "tiền sử"
NA_HEADER_PREFIXES = ("chưa khám", "chưa đánh giá", "chưa làm")  # "chưa khám phản xạ" → reflexes not_assessed

# ---------------------------------------------------------------- free-text symptom duration (kiểu B)

DURATION_CUES = (
    "đau", "tê", "yếu", "triệu chứng", "khởi phát", "xuất hiện", "co giật", "ngã", "đập đầu", "tai nạn",
    "pain", "numbness", "weakness", "symptom",
)
DURATION_EXCLUDES = (
    "tiền sử", "phẫu thuật", "mổ", "điều trị", "uống", "dùng", "mang thai", "hóa trị", "sụt cân", "châm cứu",
)


# ---------------------------------------------------------------- topic of a finding (validator)
# A "negative" must quote the TOPIC it denies: "Sốt không? – Không" can never make pregnancy negative.
# Topic terms = every trigger phrase of the field + these extra words used in questions/answers.
_TOPIC_EXTRA: dict[str, tuple[str, ...]] = {
    "radiating_pain": ("lan", "radiate", "radiating", "shoot", "shoots", "going down"),
    "numbness": ("tê", "numb"),
    "weakness": ("yếu", "liệt", "weak"),
    "straight_leg_raise": ("lasègue", "slr", "nâng chân"),
    "bowel_bladder_symptoms": ("tiểu", "đi cầu", "đại tiện", "tiểu tiện", "bladder", "bowel", "pee", "peeing", "urinary"),
    "saddle_anaesthesia": ("yên ngựa", "hậu môn", "tầng sinh môn", "chỗ kín", "saddle", "bottom", "perineal"),
    "bilateral_radicular_symptoms": ("hai chân", "hai bên", "both legs", "bilateral"),
    "progressive_neuro_deficit": ("tiến triển", "nhanh", "tăng dần", "progressive", "worsening"),
    "gait_disturbance": ("đi lại", "dáng đi", "thăng bằng", "vấp", "loạng choạng", "gait", "balance", "walking"),
    "hand_clumsiness": ("vụng", "cầm nắm", "cài cúc", "clumsy", "buttons"),
    "upper_motor_neuron_signs": ("hoffmann", "babinski", "clonus", "tăng phản xạ"),
    "non_mechanical_pain": ("về đêm", "ban đêm", "khi nghỉ", "liên tục", "night", "rest"),
    "thoracic_pain": ("ngực", "giữa lưng", "thoracic"),
    "fever": ("sốt", "fever"),
    "unexplained_weight_loss": ("sụt cân", "giảm cân", "gầy", "weight"),
    "history_of_cancer": ("ung thư", "khối u", "cancer", "tumor"),
    "immunosuppression": ("miễn dịch", "corticoid", "steroid", "hiv"),
    "iv_drug_use": ("tiêm chích", "ma túy", "drug"),
    "significant_trauma": ("chấn thương", "tai nạn", "ngã", "trauma", "fall", "injury"),
    "osteoporosis": ("loãng xương", "osteoporosis"),
    "head_injury": ("đầu", "head"),
    "thunderclap_headache": ("đau đầu", "dữ dội", "đột ngột", "headache", "sudden"),
    "altered_consciousness": ("ý thức", "lú lẫn", "lơ mơ", "bất tỉnh", "ngất", "tỉnh", "confus", "conscious"),
    "seizure": ("co giật", "động kinh", "seizure"),
    "new_focal_deficit": ("khu trú", "liệt", "yếu nửa", "focal"),
    "repeated_vomiting": ("nôn", "vomit"),
    "anticoagulant_use": ("chống đông", "kháng đông", "kết tập tiểu cầu", "anticoagul", "blood thinner"),
    "renal_impairment": ("thận", "kidney", "renal"),
    "hepatic_impairment": ("gan", "liver", "hepatic"),
    "pregnancy": ("thai", "bầu", "pregnan"),
    "breastfeeding": ("cho con bú", "cho bú", "breastfeed"),
}


def topic_terms(field: str) -> tuple[str, ...]:
    return tuple({t.phrase.casefold() for t in FINDING_TRIGGERS if field in t.fields} | set(_TOPIC_EXTRA.get(field, ())))

