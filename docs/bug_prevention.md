# Bug prevention

## Before coding

- Read the task detail + related spec; a new adapter implements its port exactly.
- Never log transcript text or field values.

## After coding

- `pytest -q` + `ruff check src/ tests/` pass; specs match the code.

## Bug log

| ID | Date | Description | Cause | Prevention |
|---|---|---|---|---|
| B-010 | 2026-12-01 | RAG rendered the same empty message for unsupported fields and absent suggestions | The response grouped every plan field without an outcome for each RAG target | Emit target outcomes, show unsupported sections explicitly and test returned, omitted, rejected and no-source targets |
| B-009 | 2026-11-27 | The same recorded finding could need review in the live sheet and again in an outpatient tab | Two surfaces used separate review controls for overlapping drafts | Mount one review workspace after the visit and synchronize decisions only when evidence and values match |
| B-008 | 2026-11-27 | The L4–L5 demo showed eight identical empty sections | A generic response obscured which reviewed values were missing | Match missing fields against the same requirements as proposals and render a shared message once |
| B-001 | 2026-11-19 | Finding value cut at the next trigger ("tê bì hai chân" → empty value) | value ran to the next trigger instead of the end of the clause | value = end of clause; cue scope handled separately |
| B-002 | 2026-11-19 | "50 year old" detected as symptom duration | duration regex did not exclude "old" | lookahead `(?![ -]old)` + test |
| B-003 | 2026-11-19 | ASR hotwords contained only the first 80 anatomy entries of the file | taken in file order | abbreviations / proper names first (most often misheard) + test |
| B-004 | 2026-11-19 | Value match failed on punctuation ("5/5," ≠ "5/5") | token_set_ratio on raw text | strip punctuation before comparing |
| B-005 | 2026-11-19 | Web: closing quote mark rendered after the timestamp | `::after` attached to the div holding the timestamp too | quote in its own span |
| B-006 | 2026-11-20 | Vitest: "Cannot read properties of undefined (reading 'config')" at `describe` | lowercase `d:\` cwd on Windows loads Vitest twice | run Vitest from the uppercase `D:\` path (AGENT.md §8) |
| B-007 | 2026-11-27 | Second medication cut off at a semicolon in the text endpoint | text input splits sentences into segments | use a labeled line per medication and aggregate grounded rows across segments |
| B-011 | 2026-12-01 | Rules read return precautions ("nếu chân yếu đi … thì vào viện ngay") and "chủ yếu" as positive findings | conditional advice was not excluded like questions; "yếu" matched inside "chủ yếu" | skip sentences with a condition plus an action; exclude "chủ yếu" / "thận yếu"; test_return_precautions_are_not_findings |
