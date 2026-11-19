# T-002 — Lexicon + kịch bản dictation giả lập

- Sprint: 01 · Trạng thái: [x] (chờ mentor duyệt)
- Đọc trước: `specs/form_contract.md`, `specs/metrics.md`, `specs/pipeline.md` §2–3
- Clinical review: cần (mentor xem lexicon + tính hợp lý kịch bản)

## Mục tiêu
`eval/lexicon/neurosurgery_vi.txt` (≥ 150 thuật ngữ + biến thể đọc) và `eval/scripts/case_XXX.{txt,json}` (20 ca, gold = FormDraft hợp lệ, grounded).

## Tiêu chí hoàn thành
- [x] Mỗi gold JSON qua `FormDraft` + `ungrounded_fields == []` (test tự động)
- [x] Có cả trường negative / not_assessed / unknown trong bộ
- [x] 100% giả lập, có `_comment` SYNTHETIC

## Kết quả (2026-11-19)
- `eval/lexicon/neurosurgery_vi.txt`: 235 thuật ngữ + 66 bí danh đọc/nghe nhầm (Lasègue, MRI, VAS, tầng cột sống…).
- `eval/scripts/case_001..020.{json,txt}`: 10 kiểu A, 10 kiểu B; 2 ca tiếng Anh, còn lại Việt chen thuật ngữ Anh;
  bao phủ red flag (chùm đuôi ngựa, nhiễm trùng, ung thư, chấn thương đầu, đau đầu sét đánh) và an toàn thuốc.
- Test `tests/test_eval_cases.py`: gold hợp lệ + grounded + SYNTHETIC; đủ negative/not_assessed/unknown.
- Hạn chế: gold do agent viết — cần mentor duyệt tính hợp lý lâm sàng và cách gán trường (vd. "bệnh thận mạn" không gán `renal_impairment`).

## Cập nhật 2026-11-19 (Owner): kịch bản → hội thoại
- `eval/scripts/case_001..020` viết lại thành **hội thoại bác sĩ – bệnh nhân (– người nhà)**: 8 ca C1 (tương đối rõ),
  12 ca C2 (ậm ừ, sửa lời, trả lời mơ hồ, người nhà nói thay, kể lan man); 2 ca tiếng Anh.
- JSON: `transcript` không có nhãn người nói (như ASR thật), `script[].speaker` giữ vai để ghi âm; `.txt` có `BS:/BN:/Người nhà:`.
- Gold theo luật: câu hỏi không phải dữ kiện; trạng thái lấy từ câu trả lời (evidence = cả hỏi + đáp); trả lời mơ hồ → không điền;
  sửa lời → lấy ý sau cùng. Test: mọi gold qua validator (`test_gold_passes_validators`).
