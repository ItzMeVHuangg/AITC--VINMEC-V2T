# T-008 — Eval harness

- Sprint: 01 · Trạng thái: [x]
- Đọc trước: `specs/metrics.md`
- Clinical review: không

## Mục tiêu
Đo field P/R/F1, status confusion, hallucination, value accuracy theo kiểu A/B.

## Kết quả (2026-11-19)
- `src/v2t/eval/{metrics,spokenize}.py`, `eval/run_extraction_eval.py`; kết quả `eval/results/extraction_rules_v1*.json`.
- Test `tests/test_eval_cases.py`.
