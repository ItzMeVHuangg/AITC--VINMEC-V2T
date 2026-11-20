# T-007 — Local LLM extractor

- Sprint: 01 · Status: [~]
- Read first: `specs/pipeline.md` §4, ADR 04
- Clinical review: not needed

## Goal

A local LLM fills what the rules leave empty; every output passes the validators.

## Result so far (2026-11-19)

- `src/v2t/extract/{llm,composite}.py`, `prompts/extract.v3.md`, `src/v2t/validate/checks.py`; fake-client tests
  (`tests/test_llm.py`, `tests/test_validate.py`).
- Public LLM hosts refused; LLM failure never blocks the pipeline.
- Measured with OpenAI models only (`specs/metrics.md`). **Not measured locally**: Ollama not installed.

## Next

`ollama pull qwen2.5:7b-instruct` (or 3B if VRAM is short), set `V2T_PROVIDER=local`, `LLM_BASE_URL` / `LLM_MODEL_EXTRACT`,
run `eval/run_extraction_eval.py --out eval/results/conversation_local_<model>.json` and compare with gpt-4.1
(especially hallucinations and dangerous negatives).
