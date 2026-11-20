# 09. Standalone repo; Vite + React + TypeScript frontend

- Date: 2026-11-20
- Status: Accepted (Owner decisions 2026-11-20: "separate the two repos completely, this repo no longer relates to
  AITC--VINMEC"; "move the frontend to Vite React for easier customization"; one requirements file)
- Supersedes: ADR 03. Replaces the UI row of ADR 02 and the plain HTML/JS app of ADR 05/07/08 (behavior unchanged).

## Context

V2T started as a companion of AITC--VINMEC: its form was a generated snapshot of AITC's `FIELD_CATALOG`, its export had
AITC's `normalize_case()` input shape, and tests ran AITC in a subprocess (ADR 03). The Owner now wants V2T to stand
alone. The live-writing web app (ADR 08) was ~600 lines of hand-written DOM code, hard to extend.

## Decision

1. **No AITC dependency.** `src/v2t/contract/form_catalog.json` is this repo's own form definition (53 fields, edited by
   hand, validated by `test_catalog_is_valid`); `scripts/sync_form_catalog.py`, the sha256 snapshot check, the AITC
   round-trip tests and `AITC_REPO` are removed. The export keeps its shape and provenance values
   (`ai_inferred` / `clinician_entry`, `unverified` / `clinician_verified`) but is ours: `to_export()`, API field `form`.
2. **Frontend = Vite + React 19 + TypeScript** in `frontend/`. Plain CSS with the existing design tokens (no Tailwind,
   no UI kit); fonts bundled with `@fontsource` (no CDN at runtime). State lives in one `VisitController` class
   (`src/lib/visit.ts`, imperative engines for replay and microphone chunking) that React reads through
   `useSyncExternalStore`; pure logic (`lib/fields.ts`, `lib/paste.ts`) is unit-tested with Vitest.
3. **Serving:** dev — Vite on :5173 proxies `/v2t` and `/health` to FastAPI on :8090 (same origin, so CORS was
   removed). Prod — `npm run build` → `frontend/dist`, mounted by FastAPI at `/` after the API routes; hashed
   `/assets/*` are cached immutably, `index.html` is `no-cache`. Without a build, `/` answers 503 with the build command.
4. **One `requirements.txt`** (backend + dev tools + faster-whisper). The ~1 GB CUDA wheels stay a documented, opt-in
   command; unused packages (PyYAML, silero-vad, soundfile, numpy) were dropped.

## Alternatives considered

- Next.js — SSR and a Node server add nothing here (FastAPI already serves the API) and add a second runtime holding PHI.
- Keep plain JS — no build step, but every new view means more manual DOM diffing.
- Tailwind — matched AITC's frontend; that reason disappeared with the split.

## Consequences

- Node ≥ 20 is needed to build the UI (`scripts/setup.sh` builds it). `frontend/dist` is git-ignored.
- The form can now diverge from AITC's; any future integration needs an explicit mapping (new ADR).
- On Windows, run Vitest from the uppercase drive path (`D:\…`): a lowercase `d:\` cwd loads Vitest twice
  ("Cannot read properties of undefined (reading 'config')").
