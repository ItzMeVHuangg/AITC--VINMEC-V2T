# T-007 — LLM extractor

- Sprint: 01 · Trạng thái: [~]
- Đọc trước: `specs/pipeline.md` §4, ADR 04
- Clinical review: không

## Mục tiêu
LLM local điền phần rules bỏ trống, mọi output qua validator.

## Kết quả (2026-11-19)
- `src/v2t/extract/{llm,composite}.py`, `prompts/extract.v1.md`, `src/v2t/validate/checks.py`; test với client giả (`tests/test_llm.py`, `tests/test_validate.py`).
- Chặn host LLM công khai; lỗi LLM không chặn pipeline.
- **Chưa đo**: chưa cài Ollama. Việc tiếp: `ollama pull qwen2.5:7b-instruct` (hoặc 3B nếu VRAM thiếu), đặt `LLM_BASE_URL`/`LLM_MODEL_EXTRACT`, chạy `eval/run_extraction_eval.py --out eval/results/extraction_rules_llm.json`, so với rules-only (đặc biệt hallucination + negative nguy hiểm).
