# T-002 — Lexicon + kịch bản dictation giả lập

- Sprint: 01 · Trạng thái: [ ]
- Đọc trước: `specs/form_contract.md`, `specs/metrics.md`, `specs/pipeline.md` §2–3
- Clinical review: cần (mentor xem lexicon + tính hợp lý kịch bản)

## Mục tiêu
`eval/lexicon/neurosurgery_vi.txt` (≥ 150 thuật ngữ + biến thể đọc) và `eval/scripts/case_XXX.{txt,json}` (20 ca, gold = FormDraft hợp lệ, grounded).

## Tiêu chí hoàn thành
- [ ] Mỗi gold JSON qua `FormDraft` + `ungrounded_fields == []` (test tự động)
- [ ] Có cả trường negative / not_assessed / unknown trong bộ
- [ ] 100% giả lập, có `_comment` SYNTHETIC
