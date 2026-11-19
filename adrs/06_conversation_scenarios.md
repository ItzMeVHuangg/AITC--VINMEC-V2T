# 06. Kịch bản mẫu dạng hội thoại bác sĩ – bệnh nhân

- Ngày: 2026-11-19
- Trạng thái: Accepted (quyết định Owner 2026-11-19: "sửa các case mẫu thành các đoạn hội thoại, cấu trúc lời nói có thể không rõ ràng")

## Bối cảnh

Bộ 20 kịch bản cũ là bác sĩ **đọc** bệnh án (dictation, kiểu A/B). Owner muốn thử với lời nói thực tế hơn: hội thoại
trong buổi khám, nhiều người nói, câu hỏi – trả lời, ậm ừ, sửa lời, trả lời mơ hồ. (Trước đây "ambient" là P2 — vẫn chỉ
dữ liệu giả lập, OQ-01 vẫn mở với bác sĩ thật.)

## Quyết định

1. `eval/scripts/case_001..020` = hội thoại; `style` C1 (tương đối rõ, 8 ca) / C2 (lộn xộn, 12 ca); transcript **không có
   nhãn người nói** (whisper không tách người nói), vai chỉ nằm trong `script` / `.txt` để ghi âm.
2. Luật gold (và prompt): câu hỏi không phải dữ kiện; trạng thái lấy từ câu trả lời, evidence gồm cả câu hỏi và câu trả lời;
   trả lời mơ hồ không được làm rõ → bỏ trống (`unknown`); sửa lời → lấy ý sau cùng.
3. Prompt mặc định `extract.v2` (hội thoại); `extract.v1` giữ nguyên cho dictation.
4. Code tất định bổ sung: rule extractor **bỏ qua câu hỏi**; phủ định kiểu hội thoại ("thì không", "chưa nôn",
   "vẫn bình thường", "isn't"); validator chấp nhận số đọc bằng chữ trong trích dẫn ("tầm bảy" → 7) và
   **`negative` phải trích dẫn đúng chủ đề của trường** (`NEGATION_OFF_TOPIC`) — chặn lỗi đo được ở gpt-4o-mini:
   "Sốt không? – Không" bị gán thành `pregnancy = negative`.

## Hệ quả

- Rule-only không còn đủ (recall thấp trên hội thoại) → LLM là đường chính; validator là lưới an toàn.
- Kết quả đo theo model: `specs/metrics.md`.
- Việc tiếp: thử `gpt-4o-transcribe-diarize` (tách người nói) khi có audio ghi âm (T-003).
