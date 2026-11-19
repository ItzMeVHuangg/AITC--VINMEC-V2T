# T-006 — Rule extractor

- Sprint: 01 · Trạng thái: [x]
- Đọc trước: `specs/pipeline.md` §4, `specs/form_contract.md`
- Clinical review: cần (mentor xem `extract/vocab.py`)

## Mục tiêu
Trích xuất tất định kiểu A + finding/phủ định cho cả A và B.

## Kết quả (2026-11-19)
- `src/v2t/extract/{vocab,rules}.py`; test `tests/test_rules.py`.
- Eval: A F1 0,996 · B F1 0,912 · 0 hallucination · 0 negative nguy hiểm (gold cùng tác giả → lạc quan).
- Quyết định cần duyệt: positive thắng khi nhắc nhiều lần khác nhau (ADR 04 ⚠).
