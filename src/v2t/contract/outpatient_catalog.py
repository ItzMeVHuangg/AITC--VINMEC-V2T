"""Form layout and shared field definitions for the combined outpatient workflow."""

from __future__ import annotations

from typing import NamedTuple

VERSION = "2026-12-01"


class Slot(NamedTuple):
    name: str
    label: str
    kind: str = "text"
    options: tuple[str, ...] = ()
    when: tuple[str, str] | None = None
    manual: bool = False


YES_NO = ("Không", "Có")
NA = (*YES_NO, "Không áp dụng")
SYMPTOMS = ("Sốt", "Ho và khó thở", "Phát ban", "Tiêu chảy", "Không")
MEDICATION_COLUMNS = ("name", "strength", "dose", "days", "route", "last_used")
MEDICATION_LABELS = ("Tên thuốc", "Hàm lượng", "Liều", "Số ngày", "Đường dùng", "Lần dùng gần nhất")

FORMS = {
    "examination": ("Phiếu khám ngoại trú", (
        ("Hành chính", (
            Slot("patient_id", "Mã người bệnh", manual=True),
            Slot("patient_name", "Họ tên", manual=True),
            Slot("birth_date", "Ngày sinh", "date", manual=True),
            Slot("age_years", "Tuổi", "number"),
            Slot("sex", "Giới", "choice", ("Nam", "Nữ", "Khác"), manual=True),
            Slot("occupation", "Nghề nghiệp", manual=True),
            Slot("ethnicity", "Dân tộc", manual=True),
            Slot("foreign_nationality", "Ngoại kiều", manual=True),
            Slot("address", "Địa chỉ", manual=True),
            Slot("workplace", "Nơi làm việc", manual=True),
            Slot("payer_type", "Đối tượng", "choice", ("BHYT", "Thu phí", "Miễn", "Khác"), manual=True),
            Slot("insurance_number", "Số thẻ BHYT", manual=True),
            Slot("insurance_expiry", "Hạn BHYT", "date", manual=True),
            Slot("contact_name", "Người liên hệ", manual=True),
            Slot("contact_address", "Địa chỉ người liên hệ", manual=True),
            Slot("contact_phone", "Điện thoại người liên hệ", manual=True),
            Slot("visit_time", "Thời gian khám", "datetime-local", manual=True),
            Slot("clinic", "Phòng khám", manual=True),
            Slot("examiner", "Bác sĩ khám", manual=True),
            Slot("referral_source", "Nơi giới thiệu", manual=True),
            Slot("referral_diagnosis", "Chẩn đoán nơi giới thiệu", manual=True),
        )),
        ("Lý do vào viện", (Slot("chief_complaint", "Lý do khám"),)),
        ("Hỏi bệnh", (
            Slot("illness_course", "Quá trình bệnh lý"),
            Slot("medical_history", "Tiền sử bản thân"),
            Slot("family_history", "Tiền sử gia đình"),
            Slot("previous_surgery", "Tiền sử phẫu thuật"),
            Slot("allergy_status", "Dị ứng", "choice", ("Không", "Không xác định", "Có")),
            Slot("allergens", "Chất dị ứng", when=("allergy_status", "Có")),
            Slot("home_medication_status", "Có dùng thuốc tại nhà", "choice", ("Không", "Không xác định", "Có")),
            Slot("home_medications", "Thuốc đang dùng tại nhà", "medications"),
        )),
        ("Khám bệnh", (
            Slot("general_exam", "Khám toàn thân"),
            Slot("specialty_exam", "Khám chuyên khoa"),
            Slot("cardiopulmonary_exam", "Khám tim mạch và hô hấp"),
            Slot("other_exam", "Khám các bộ phận khác"),
            Slot("working_diagnosis", "Chẩn đoán ban đầu"),
            Slot("icd10", "Mã ICD-10 ban đầu"),
            Slot("completed_investigations", "Các xét nghiệm, thăm dò chính đã thực hiện"),
            Slot("discharge_diagnosis", "Chẩn đoán khi ra viện"),
            Slot("discharge_icd10", "Mã ICD-10 khi ra viện"),
            Slot("secondary_diagnoses", "Bệnh kèm theo"),
            Slot("performed_treatment", "Đã xử lý (thuốc, chăm sóc)"),
            Slot("treatment_direction", "Hướng điều trị"),
            Slot("follow_up", "Lời dặn và theo dõi"),
            Slot("confirmed_appointment", "Ngày hẹn tái khám", "date", manual=True),
            Slot("discharge_condition", "Tình trạng người bệnh ra viện", "choice",
                 ("Khỏi", "Đỡ", "Chưa thay đổi", "Nặng hơn", "Khác"), manual=True),
        )),
    )),
    "assessment": ("Đánh giá ban đầu người bệnh ngoại trú thông thường", (
        ("Đánh giá chung và sinh hiệu", (
            Slot("initial_assessment", "Đánh giá chung"),
            Slot("pulse_bpm", "Mạch (lần/phút)", "number"),
            Slot("temperature_c", "Nhiệt độ (°C)", "number"),
            Slot("blood_pressure", "Huyết áp (mmHg)", "pressure"),
            Slot("oxygen_saturation", "SpO₂ (%)", "number"),
            Slot("respiratory_rate", "Nhịp thở (lần/phút)", "number"),
            Slot("weight_kg", "Cân nặng (kg)", "number"),
            Slot("height_cm", "Chiều cao (cm)", "number"),
            Slot("bmi", "BMI", "number", manual=True),
            Slot("vitals_note", "Ghi chú sinh hiệu"),
        )),
        ("Dị ứng và đau", (
            Slot("allergy_status", "Dị ứng", "choice", ("Không", "Không xác định", "Có")),
            Slot("allergens", "Chất dị ứng", when=("allergy_status", "Có")),
            Slot("pain_present", "Đau", "choice", YES_NO),
            Slot("pain_vas", "Điểm đau (VAS 0–10)", "number", when=("pain_present", "Có")),
            Slot("pain_location", "Vị trí đau", when=("pain_present", "Có")),
            Slot("pain_onset", "Thời điểm bắt đầu đau", when=("pain_present", "Có")),
            Slot("pain_frequency", "Tần suất đau", "choice",
                 ("Đau theo cơn", "Đau liên tục", "Đau khi kích thích", "Khác"), ("pain_present", "Có")),
            Slot("pain_quality", "Tính chất đau", when=("pain_present", "Có")),
            Slot("analgesic_used", "Đã dùng thuốc giảm đau", "choice", YES_NO, ("pain_present", "Có")),
            Slot("analgesics", "Thuốc giảm đau đã dùng", when=("analgesic_used", "Có")),
            Slot("analgesia_effect", "Hiệu quả giảm đau", "choice",
                 ("Tốt", "Không tốt", "Không áp dụng"), ("analgesic_used", "Có")),
            Slot("pregnancy", "Có thai", "choice", NA),
            Slot("breastfeeding", "Cho con bú", "choice", NA),
        )),
        ("Sàng lọc bệnh dịch truyền nhiễm trong 14 ngày", (
            Slot("travel_14d", "Đi du lịch hoặc đến vùng dịch trong 14 ngày qua", "choice", YES_NO),
            Slot("exposure_14d", "Tiếp xúc gần người hoặc động vật nghi nhiễm trong 14 ngày qua", "choice", YES_NO),
            Slot("symptoms_14d", "Triệu chứng trong 14 ngày qua", "multi", SYMPTOMS),
            Slot("screening_result", "Kết quả sàng lọc", "choice", ("Âm tính", "Dương tính"), manual=True),
        )),
    )),
    "care_plan": ("Kế hoạch điều trị và chăm sóc", (
        ("Kế hoạch", (
            Slot("plan_diagnosis", "Chẩn đoán"),
            Slot("plan_methods", "Phương pháp điều trị và kế hoạch chăm sóc chính"),
            Slot("planned_procedures", "Kế hoạch can thiệp"),
            Slot("planned_investigations", "Kế hoạch xét nghiệm, thăm dò chính"),
            Slot("special_care", "Yêu cầu đặc biệt về chăm sóc và theo dõi"),
            Slot("care_level", "Phân cấp chăm sóc", manual=True),
            Slot("health_education", "Kế hoạch giáo dục sức khỏe"),
        )),
        ("Mục tiêu và đánh giá", (
            Slot("treatment_goals", "Mục tiêu"),
            Slot("observed_outcome", "Kết quả", manual=True),
            Slot("plan_author", "Người xây dựng", manual=True),
        )),
    )),
}

SLOTS = {slot.name: slot for _, groups in FORMS.values() for _, slots in groups for slot in slots}

# VM20 ADR 17 section codes. Options map to VM21 destinations, with explicit review per item.
PLAN_TARGETS = {
    "working_diagnosis": ("plan_diagnosis",),
    "treatment_goals": ("treatment_goals",),
    "non_pharmacological": ("plan_methods", "treatment_direction"),
    "medication": ("plan_methods", "treatment_direction"),
    "procedure_indication": ("plan_methods", "treatment_direction", "planned_procedures"),
    "investigations": ("planned_investigations",),
    "follow_up": ("special_care", "follow_up"),
    "patient_instructions": ("health_education", "follow_up"),
}


def catalog() -> dict:
    return {
        "version": VERSION,
        "medication_columns": dict(zip(MEDICATION_COLUMNS, MEDICATION_LABELS, strict=True)),
        "forms": [
            {"id": name, "label": label, "groups": [
                {"label": title, "fields": [slot._asdict() for slot in slots]} for title, slots in groups
            ]}
            for name, (label, groups) in FORMS.items()
        ],
    }
