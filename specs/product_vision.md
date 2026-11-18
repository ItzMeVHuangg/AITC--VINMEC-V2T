# Product vision — AITC--VINMEC-V2T

## Vấn đề (báo cáo tuần 1–2, CP-02)

- Bác sĩ khám ngoại trú Ngoại thần kinh – Cột sống vừa hỏi bệnh vừa gõ EForm (phiếu đánh giá ban đầu, bệnh sử, đơn thuốc, ký số 3 lần).
- Nhập liệu **8,5 phút (7–10)** / lượt 30 phút; **2/7** lượt quan sát quá giờ 5–15 phút; 18–25 lượt/bác sĩ/buổi.
- Nhiều trường đã được nói ra khi trao đổi nhưng vẫn phải gõ lại (BN02). Bác sĩ tự tạo phím tắt để xoay xở.
- Trích dẫn: *"Vừa nhập liệu vừa hỏi khám … tạo áp lực lớn, dễ mất tập trung."*
- Báo cáo tuần 2 = **Vấn đề 2**; kế hoạch tuần 3 so sánh "mẫu câu chuẩn hóa / bóc tách văn bản tự do sang trường EForm /
  trợ lý tóm tắt hội thoại" — V2T là phương án 2+3 dạng dictation.

## Người dùng

Bác sĩ khám ngoại trú (chính). Sau này: bác sĩ nội trú, điều dưỡng (BN01 — ghi nhớ rồi nhập lại).

## Giải pháp

Bác sĩ đọc → hệ thống điền nháp form bệnh án AITC → bác sĩ duyệt từng trường. Chạy local. Không thay EMR, không ký.

## KPI (đề xuất — Owner/mentor chốt)

- Thời gian hoàn thiện phần bệnh sử/khám trên form: giảm so với baseline đo cùng điều kiện (mục tiêu đề xuất ≥ 40%).
- Field F1 ≥ 0,85; nhầm `negative`↔`unknown` = 0 trên eval set; trường không grounded lọt qua validator = 0.

## Phạm vi

- P0: dictation tiếng Việt, 24 trường AITC, duyệt + xuất JSON, eval trên dữ liệu giả lập.
- P1: chế độ đọc tự do + LLM; nghe lại đoạn audio; lexicon mở rộng.
- P2: ambient (nghe hội thoại), đơn thuốc, tích hợp API AITC/EForm, điều dưỡng.
- Ngoài phạm vi: ký số, gửi EMR thật, chẩn đoán/gợi ý điều trị (thuộc AITC), dữ liệu bệnh nhân thật khi chưa duyệt.
