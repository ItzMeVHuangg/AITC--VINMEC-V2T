# Changelog

Dated, newest first. One entry per working day; closed tasks are summarized here and their detail files removed.

## 2026-12-01

- T-045 (ADR 14): all 22 samples completed and rewritten as natural visits with updated gold (`eval/author_samples.py`). The supplemental pass reads vital signs and tick fields from natural sentences; requirements accept `includes`; the rule extractor skips return precautions (B-011). Rules baseline: P 0.983, F1 0.485, 0 dangerous negatives; LLM metrics need re-measuring.
- T-041–T-044 (ADR 13): personalization. Doctor directory port, synthetic doctors and a remembered doctor selector; previous-visit summary with carry-over recorded as `prior_visit` (values read server-side); pregnancy and breastfeeding hidden and derived “Không áp dụng” for male patients; age-specific screening note; per-doctor phrase books on each text field. OQ-11 records the open age threshold.
- T-040: treatment suggestions moved onto the care plan tab (opened automatically), with a pending badge, review progress, one compact card per suggestion with status colors and a one-line source; confirmed suggestions appear in their form field as values.
- T-039: drafts are written into fields character by character again; sources are an icon beside ✓/✕; date and number fields match the underlined inputs; BMI hint; chips use form labels; the highlighter wash plays only during the visit; treatment suggestions are edited in place with one demo label and no repeated headings.
- T-038 (ADR 12): a visit starts by choosing a registered patient. Added the `PatientDirectory` port, a JSON adapter with eight synthetic patients and `GET /v2t/v2/patients`. Administrative data enters the record from the directory, age is derived, and the forms start at Lý do vào viện. Removed redundant display: case-id field, version, group tallies, status captions, repeated quotes, idle footer and inapplicable conditional fields.
- T-033–T-035 (ADR 11): the visit shows only the three outpatient forms in the Owner's order. Removed family and surgical history, ICD-10, secondary diagnoses, the procedure plan field and the medication strength column; home medications use four columns. Each form is its own tabbed page, every field is directly editable during and after the visit, choice fields are tick boxes, Hành chính is reduced to ten essential fields, and the sheets have no rows for specialty fields; a recorded specialty finding is shown inside its outpatient field. Procedural indications go to plan methods with `section:target` RAG outcomes. Screening over six is derived as (question 1 or 2) and at least two symptoms.
- Updated the displayed application version to v1.0.4.
- Enabled medication, procedure and investigation drafts in synthetic RAG, added a separate procedure plan field, and connected the 20 numbered samples to RAG. Added a Vietnamese source manifest by case and improved import category detection.
- Updated the displayed application version to v1.0.2.
- Improved L4–L5 RAG retrieval with bilingual terms, section-specific evidence and a functional-goals fixture. Carried confirmed diagnoses with record provenance and added five-target diagnostics to the visit and comparison.
- Preserved section headings and inferred passage categories in HTML knowledge imports. Documented parser-verified starter URLs and mapped additional sources to the 20 synthetic cases.

- Updated the product name, A12 icon and displayed application version.

- T-025 added ranked retrieval by suggestion section, a source and model trace, and a side-by-side lexical evaluation.
- T-026 added a knowledge page for URL extraction and OpenAI embedding import into Supabase staging.

- T-024 added a synthetic L4-L5 RAG clone with passage retrieval, structured OpenAI proposals and export of the reviewed run.

## 2026-11-27

- Prefilled the clinician name with Nguyễn Văn An.

- T-023 aligned review icons with each recorded value and kept the action group together at narrow widths.

- T-022 aligned review actions with the original icon controls, simplified the review screen, and replaced mock identifiers in the visible visit header.

- T-021 restored the printed sectioned review sheet, added explicit bulk confirmation, and shows treatment proposals beneath the form after the clinician requests them.

- T-019 consolidated post-visit review into one three-tab workspace with inline sources and blank fields hidden by default. T-020 unified progress, navigation and equivalent review decisions across the two export representations.

- T-018 made the L4–L5 demo plan concrete with cited treatment options, a conditional medication example, named tests, and a follow-up and return plan. Medication and investigation proposals cite the additional reviewed inputs they require.

- T-017 replaced repeated empty L4–L5 demo results with a single instruction that names the missing reviewed fields and where to find them.

- T-016 added a synthetic L4–L5 visit that exercises all eight plan sections and exports per-item review decisions. The mock medication section covers reconciliation; clinical medication suggestions retain their existing safety gate.

- T-015 added the three-form review panel, conversation summary, versioned outpatient exports and the reviewed-record treatment workflow based on VM20's eight sections. A local registry supplies reviewed suggestions and a synthetic reference supports demos.

- T-014 documented the combined VM21 product scope, three outpatient forms, findings from 14 reference images, VM20 plan-section mapping and open clinical questions. ADR 10 proposes the reviewed-record handoff. The Vietnamese brief preserves the November 20 demo as a historical section.

## 2026-11-20

- `docs/product_brief_vi.md`: product brief in Vietnamese mapped to the mid-term screening criteria (conditions 01–06,
  scores A1–E1) + a 3-minute demo-video script; team-specific facts left as `[Nhóm điền]` placeholders.
- **UI pass (T-009):** start card in the empty conversation column; patient / relative turns on paper; ink chips under
  each turn naming the entries written from it (click → jump + focus); sticky section index with live counts; review
  guide after the visit ("Còn N mục chưa duyệt", "Duyệt mục tiếp theo") + keys A / S / X / N with auto-advance; dock
  shows "Đã duyệt x/y" with a meter; red flags in one column (labels no longer squeezed); larger labels and ink;
  case-id / doctor fields stay visible on tablets and phones (were hidden below 1100 px). 11 Vitest tests.
- Web renamed **VoiceForm** (tab title, top bar, API title); the "OpenAI cloud, synthetic data only" notice removed at
  the Owner's request (the missing-API-key warning stays). The `MOCK_` case-id guard is unchanged.
- **T-013 Standalone repo (ADR 09, supersedes ADR 03):** no dependency on AITC--VINMEC any more — `form_catalog.json`
  is our own form (validated by `test_catalog_is_valid`), `scripts/sync_form_catalog.py`, the AITC round-trip / sha256
  tests and `AITC_REPO` removed; export renamed `to_export()`, API field `aitc_raw` → `form`.
- **Frontend → Vite + React 19 + TypeScript** (`frontend/`): same live-writing design, `VisitController` +
  `useSyncExternalStore`, fonts bundled with @fontsource, 8 Vitest tests. FastAPI serves `frontend/dist` (hashed assets
  cached immutably); CORS removed (Vite dev proxy). `src/v2t/web/static/` removed.
- One `requirements.txt` (dropped unused PyYAML, silero-vad, soundfile, numpy; CUDA wheels opt-in). `.gitignore` reduced
  to the whitelist + sub-folder patterns; `.env.example` reduced to the settings people change.

- Repo cleanup: removed the Gradio prototype (`src/v2t/app/`, `requirements-ui.txt`, its tests — ADR 07), superseded
  prompts `extract.v1`/`extract.v2`, superseded eval result files, the original weekly-report PDFs (summarized in `specs/`),
  `docs/architecture_proposal.md` (folded into `specs/` and ADRs 04–06), per-session devlogs, closed task details,
  `AGENTS.md` (merged into `AGENT.md`), leftover AI-log launcher scripts and empty placeholders.
- All repository documentation rewritten in English and aligned with the code.
- **Live-writing visit view (ADR 08, T-009):** web app redesigned as a real visit — conversation streams on the left,
  the full printed outpatient form on the right is written in blue draft ink as things are said (typed values, ticked
  boxes, fading highlight), accepted entries turn black. Live microphone cut into chunks at pauses; sample visits /
  pasted text / uploaded audio replayed at 1×/2×/4×. New endpoints `POST /v2t/v1/transcriptions` and
  `POST /v2t/v1/dictations/transcript`; samples carry display-only speakers. Fonts IBM Plex Sans + Literata.
  Verified in Chrome (desktop + 390 px): replay, live fill, source highlight, accept, export, no console errors.
  186 tests passing.

## 2026-11-19

- New dev machine (Windows, MX550 2 GB, no Ollama): `.venv` 3.12 via uv.
- **T-010** Form synced to 53 fields (AITC `ccde95c`); test fails when the snapshot sha256 is stale.
- **T-002** Lexicon (235 terms + 66 spoken/misheard aliases) and 20 synthetic scenarios with gold forms.
- **T-005** Deterministic normalizer (numbers, spine levels, lexicon aliases, fuzzy term repair, keeps `raw_text`).
- **T-006** Rule extractor (section headers, numbers, finding triggers + negation / not-assessed cues).
- **T-008** Eval harness (field P/R/F1, status confusion, hallucinations, dangerous negatives, `--spoken`).
- T-004 / T-007 code: faster-whisper adapter + ASR benchmark script; local LLM extractor + validators (not yet measured).
- ADR 04 (Proposed): rules → LLM, deterministic validators, mixed mentions → `positive` ⚠, confidence cue 0.6 ⚠,
  public LLM hosts refused, `MOCK_` cases only. API + review UI working; reviewed export round-trips through AITC.
- **T-011** ADR 05 (Accepted): OpenAI provider (whisper-1 + chat with strict JSON schema), locked to synthetic data;
  FastAPI web app at `/` (record / upload / sample → form by group → per-field review, no "accept all" → AITC export +
  timer vs 8.5 min). Fixed quote rendering (B-005).
- **T-012** ADR 06 (Accepted): the 20 scenarios rewritten as doctor–patient conversations (C1 clear / C2 messy); rules skip
  questions; conversational negation; validators accept spelled-out numbers, `NEGATION_OFF_TOPIC`, `NEGATION_VAGUE`.
  Prompt `extract.v3`. Real OpenAI eval: gpt-4.1 + v3 F1 0.945, 0 dangerous negatives → default model.
- Web redesigned as a white clinical sheet (Be Vietnam Pro, round record button with live level ring, ruled form by
  group, status dots, highlighter-style source quote, bottom bar with review progress + export). Pasted text no longer
  splits sentences at "...". 185 tests passing.

## 2026-11-18

- Architecture proposal written after reading AITC `dev` (later folded into ADRs 04–06).
- AI-log removed at the Owner's request (`.ai-log/`, log hooks, setup scripts).

## 2026-11-16

- **T-001** Repo created from the AITC--VINMEC / P-107 template: `AGENT.md`, specs, ADRs 01–03, planning, tasks.
- `.venv` Python 3.12; `requirements.txt` (light) + `requirements-asr.txt`.
- `scripts/sync_form_catalog.py` → `form_catalog.json` (24 fields, AITC `3185bfc`); contract models, ports; 10 tests.
- Pipeline proposal: `specs/pipeline.md`.
