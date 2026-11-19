# T-005 — TranscriptNormalizer

- Sprint: 01 · Trạng thái: [x]
- Đọc trước: `specs/pipeline.md` §3
- Clinical review: không

## Mục tiêu
Dạng nói → dạng viết, tất định, giữ bản gốc.

## Kết quả (2026-11-19)
- `src/v2t/normalize/{spoken,lexicon,normalizer}.py`; `RuleNormalizer` giữ `raw_text`.
- Test `tests/test_normalize.py` (19 cặp nói→viết, 7 câu thường không được đổi, 20 transcript gold ổn định).
- `--spoken` eval: F1 giữ nguyên 0,954 khi đầu vào ở dạng lời nói.
