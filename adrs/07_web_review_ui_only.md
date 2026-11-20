# 07. The web app is the only review UI; Gradio prototype removed

- Date: 2026-11-20
- Status: Accepted (Owner decision 2026-11-20: repo cleanup, remove the old Gradio UI)

## Context

ADR 02 proposed a Gradio prototype for review and ADR 04 §10 kept it as the dev/eval UI. ADR 05 added the FastAPI web app
at `/`, which now covers the whole flow (capture, per-field review, export, timer, review-session log). Maintaining two
UIs duplicated review logic and an optional dependency (`requirements-ui.txt`).

## Decision

- Remove `src/v2t/app/review_ui.py`, `requirements-ui.txt` and `tests/test_review_ui.py`.
- `src/v2t/web/static/` served by `src/v2t/api/app.py` is the only review UI. Supersedes the UI row of ADR 02 and ADR 04 §10.
- Where clinicians ultimately review (V2T web vs inside AITC) remains open (OQ-08); the API stays available for AITC.

## Consequences

One UI to keep in sync with the contract; the Gradio code remains in git history if ever needed.
