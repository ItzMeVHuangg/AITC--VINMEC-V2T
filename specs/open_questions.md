# Open questions

| ID | Câu hỏi | Hỏi ai | Mặc định tạm | Trạng thái |
|---|---|---|---|---|
| OQ-01 | Bác sĩ thích đọc có từ khóa mục (A) hay tự do (B)? Đọc lúc nào: trong khi khám hay sau khi bệnh nhân ra? | Mentor, bác sĩ ngoại trú | Owner 19/11: kịch bản mẫu chuyển sang **hội thoại BS–BN** (ADR 06); dictation vẫn được hỗ trợ | Mở (cần bác sĩ thật xác nhận) |
| OQ-02 | Có được lưu audio không, bao lâu? | Khoa, CNTT | Xóa sau khi duyệt/eval | Mở |
| OQ-03 | Danh sách trường thật của Phiếu khám ngoại trú (schema EForm) | IT vận hành (báo cáo tuần 2 §5) | Dùng 24 trường AITC | Mở |
| OQ-04 | Thêm `voice_dictation` vào `SourceType` của AITC? | Owner (repo AITC) | Dùng `ai_inferred` | Mở |
| OQ-05 | Phần cứng chạy pilot (GPU/CPU máy trạm phòng khám)? | CNTT Vinmec | Laptop RTX 4050 cho dev | Mở |
| OQ-06 | Lexicon thuật ngữ: bác sĩ có danh sách viết tắt/phím tắt đang dùng không? | Bác sĩ ngoại trú | Tự lập từ báo cáo + ICD-10 | Mở |
