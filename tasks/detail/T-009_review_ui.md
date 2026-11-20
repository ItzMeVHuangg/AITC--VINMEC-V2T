# T-009 — Review UI + API

- Sprint: 01 · Status: [~]
- Read first: `specs/pipeline.md` §6–7, `specs/form_contract.md`, ADR 08, ADR 09
- Clinical review: needed (a doctor tries the review flow)

## Goal

Speech → form written live → per-field review → JSON export; time it against the 8.5-min baseline.

## Result so far (2026-11-19 → 2026-11-20)

- Review flow backed by `contract/result.py::apply_review` and `POST /v2t/v1/exports`.
- Verified in Chrome against a fake OpenAI server: upload, sample scenario, source highlight, VAS edit (11 rejected as out
  of range), accept/reject, export with correct `clinician_verified` / `clinician_entry` / `unverified`, non-`MOCK_` case
  refused, 0 console errors.
- Review counts + timing logged to `data/review_sessions.csv` (no content).
- The Gradio prototype was removed (ADR 07).
- 2026-11-20: redesigned as a live-writing visit view (ADR 08): the form is written as the conversation goes. Verified in
  Chrome with the rule extractor (sample replay, pasted text, accept, export, 390 px layout). Live microphone chunking
  not yet tried with a real microphone + OpenAI key.
- 2026-11-20: ported to Vite + React + TS (`frontend/`, ADR 09); same flow re-verified in Chrome (sample replay, edit,
  accept, source highlight, export) and the Vite dev proxy.

## Next

Try the live microphone with a real OpenAI key and tune the pause detector (`VAD` in `frontend/src/lib/visit.ts`); time doctors on
synthetic scenarios (talk + review vs typing).
