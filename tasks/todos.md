# Todos

Open tasks have a detail file in `tasks/detail/`; closed tasks are summarized in `CHANGELOG.md`.

| Task | Description | Sprint | Status |
|---|---|---|---|
| T-014 | Reconcile three outpatient forms with 14 reference images and map VM20 suggestions to VM21 fields | Discovery | [x] documented; clinical questions in OQ-03/09/10 |
| T-015 | Combine three outpatient forms, summary, reviewed snapshot and treatment proposal review in VM21 | 01 | [x] prototype and synthetic verification complete |
| T-016 | Exercise all eight plan sections from a reviewed synthetic L4–L5 encounter | 01 | [x] sample, proposal review and export covered |
| T-017 | Explain which reviews are missing when the L4–L5 demo plan is empty | 01 | [x] field-specific instructions in the plan panel |
| T-018 | Use sourced medication, investigations and follow-up examples in the L4–L5 demo | 01 | [x] fixture, conditions and export examples covered |
| T-019 | Replace stacked live and review panels with one workspace after the visit | 01 | [x] single workspace and shorter sample label |
| T-020 | Unify decisions across overlapping review entries and preserve source navigation | 01 | [x] shared review queue, progress, navigation and export mapping |
| T-021 | Restore the sectioned sheet with bulk confirmation and an on-demand plan below | 01 | [x] one form with the clinician's requested review flow |
| T-022 | Unify review icons and simplify the visit header and navigation | 01 | [x] icon actions and simplified visit display |
| T-023 | Keep review actions aligned with each value | 01 | [x] responsive value and action layout |
| T-024 | Add a RAG clone of the L4-L5 sample with local and Supabase retrieval sources | 01 | [x] synthetic workflow implemented |
| T-025 | Trace and compare baseline and grouped lexical retrieval on the same outpatient fixture | 01 | [x] comparison and source quote validation |
| T-026 | Add URL ingestion and Supabase vector writes to VM21 | 01 | [x] knowledge import page and adapter |
| T-027 | Improve L4–L5 retrieval and confirmed-diagnosis handoff | 01 | [x] bilingual ranking, goal fixture and regression coverage |
| T-028 | Preserve HTML section metadata and map source URLs to fixtures | 01 | [x] section-aware imports and starter URLs verified by the parser |
| T-029 | Explain RAG coverage and omissions per target | 01 | [x] visit and comparison statuses |
| T-030 | Add medication, procedure and investigation targets to synthetic RAG | 01 | [x] section-level evidence and separate procedure field |
| T-031 | Connect numbered fixtures to synthetic RAG review and export | 01 | [x] same-run export regression check |
| T-032 | Load Vietnamese reference documents for existing fixtures | 01 | [x] case-mapped manifest and Supabase import |
| T-033 | Match the three outpatient forms to the Owner's field list and score screening over six | 01 | [x] catalog 2026-12-01.2, aliases, ADR 11 |
| T-034 | Send procedural indications to the plan methods field with section-scoped RAG outcomes | 01 | [x] shared target, trace keys |
| T-035 | Show only the three forms' fields in the live and review sheets; recorded specialty findings inside their field | 01 | [x] `lib/sections.ts` + Vitest |
| T-036 | One page per outpatient form and tick boxes for choice fields | 01 | [x] tabs, reveal opens the form, Vitest |
| T-037 | Always-editable fields, essential administrative fields only | 01 | [x] inline inputs, live entries carry to review, export verified |
| T-038 | Start the visit from a registered patient; remove redundant display | 01 | [x] port + synthetic directory, UI flow, export verified |
| T-039 | Typing effect in editable fields, source icon, suggestion and field polish | 01 | [x] browser-verified, export checked |
| T-040 | Suggestion panel on the care plan page, compact cards, progress | 01 | [x] browser-verified, export checked |
| T-041 | Form adapts to patient sex and age | 01 | [x] male: not applicable; age threshold OQ-11 |
| T-042 | Previous visit summary and carry-over with `prior_visit` provenance | 01 | [x] server-side values, tests |
| T-043 | Doctor directory and remembered doctor selector | 01 | [x] port, endpoint, record examiner |
| T-044 | Per-doctor phrase books on text fields | 01 | [x] localStorage, Vitest |
| T-045 | Complete and naturalize all samples; spoken numbers and ticks; conditional advice in rules | 01 | [x] gold checked, rules eval re-run; LLM eval pending |
| T-003 | Record the scenarios (≥ 3 voices, C1 + C2) into `data/audio/` | 01 | [ ] needs speakers |
| T-004 | faster-whisper adapter + Whisper vs PhoWhisper benchmark (WER/CER/MTER/RTF) | 01 | [~] code done, not measured (needs T-003 + GPU) |
| T-007 | Local LLM extractor via Ollama + prompt + grounding validators | 01 | [~] code + fake-client tests done, not measured with Ollama |
| T-009 | Live-writing review UI timed against the 8.5-min baseline | 01 | [~] web app working, not measured with doctors |
| T-001 | Environment + form contract | 00 | [x] |
| T-010 | 53-field form definition + validity test | 01 | [x] |
| T-002 | Neurosurgery lexicon + 20 synthetic scenarios + gold forms | 01 | [x] awaiting mentor review |
| T-005 | TranscriptNormalizer: numbers, spine levels, term repair | 01 | [x] |
| T-006 | Rule extractor (section headers, VAS, negation / not assessed) | 01 | [x] awaiting mentor review of `extract/vocab.py` |
| T-008 | Eval harness: field F1, status confusion, hallucinations | 01 | [x] |
| T-011 | OpenAI provider (ASR + LLM) + end-to-end web app (ADR 05) | 01 | [x] |
| T-013 | Standalone repo, Vite + React frontend, single requirements file (ADR 09) | 01 | [x] |
| T-012 | Conversation scenarios + prompt v3 + on-topic / vague negation validators (ADR 06) | 01 | [x] |
