# 05. OpenAI API (ASR + LLM) for the synthetic-data phase

- Date: 2026-11-19
- Status: Accepted (Owner decision 2026-11-19: "no local pretrained model or quality guarantee needed yet; use the OpenAI
  API entirely; the web app must get the flow right")

## Context

The dev machine lacks a GPU (MX550 2 GB) and has no Ollama; the current priority is **a correct end-to-end product flow on
the web**, not model quality or cost. Invariant 3 forbids sending audio/transcripts to the cloud **except 100% synthetic
data with Owner approval**.

## Decision

1. `V2T_PROVIDER=openai` (default): ASR = OpenAI `whisper-1` (`verbose_json`, segments + timestamps + avg_logprob),
   extraction = OpenAI chat (`gpt-4o-mini` at the time, strict JSON schema, one call). `EXTRACTOR_MODE=llm` by default.
2. **Hard lock**: `provider=openai` is refused at startup unless `V2T_SYNTHETIC_ONLY` is on; the API/web accept only
   `case_id`s starting with `MOCK_`; the web shows a "cloud mode — synthetic data only" banner.
3. No server-side audio storage (temp file deleted immediately); replay audio lives only in the browser (object URL).
4. The deterministic validators (ADR 04) **still run** after the LLM; transcript normalization (code, not a model) still
   runs before it.
5. The web app (`src/v2t/web/static`) is served by FastAPI at `/` — flow: case → record / upload / paste → fill the
   form → review each field (accept / edit / reject, no "accept all") → AITC JSON export + timer vs 8.5 min.
6. `V2T_PROVIDER=local` (faster-whisper + Ollama) is kept for real data / GPU later.

## Alternatives considered

- Stay local: correct for real data but does not run on the current machine.
- Official OpenAI SDK: an extra dependency; plain `httpx` is enough for two endpoints and easy to mock in tests.

## Consequences

- **Never** used with real patient data or voices. Before a pilot, switch back to `local` (or Vinmec-approved
  infrastructure) — record a new ADR then.
- API cost per use; the key lives in `.env` (git-ignored).
- Quality not measured at decision time (as requested); `eval/run_extraction_eval.py` runs with this provider when a key
  is present. Default model later moved to `gpt-4.1` after eval (ADR 06, `specs/metrics.md`).
