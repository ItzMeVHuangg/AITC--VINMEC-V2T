# AITC--VINMEC-V2T — Coding Agent Instructions

Read `AGENT.md` first; the rules below supplement it.

- Work on **one** task (`T-xxx`) per request: Inspect → Plan → Implement → Verify → Report.
- Every pipeline stage is a port in `src/v2t/ports.py`; adapters (ASR, LLM, normalizer) never leak into business code.
- Output is a **draft**: provenance `ai_inferred` + `unverified`. Every recorded field needs verbatim transcript evidence;
  run `ungrounded_fields()` and drop/flag failures — never "fix" them by inventing quotes.
- Audio and transcripts are PHI: local inference only; never log transcript text or field values (log field names / ids only).
- Do not edit `src/v2t/contract/form_catalog.json` by hand — regenerate with `scripts/sync_form_catalog.py`.
- No real patient audio/text, model download to the repo, cloud ASR/LLM call, or new paid resource without Owner approval.
- Before marking done: `.venv/Scripts/python.exe -m pytest -q` and `.venv/Scripts/ruff.exe check src/ tests/` pass;
  report in `docs/implementation-reports/<task-id>.md` for non-trivial tasks.
