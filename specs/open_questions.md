# Open questions

| ID | Question | Ask | Interim default | Status |
|---|---|---|---|---|
| OQ-01 | Do doctors prefer dictating (with section keywords or free) or ambient capture of the conversation? When — during or after the visit? | Mentor, outpatient doctors | Owner 2026-11-19: sample scenarios are **doctor–patient conversations** (ADR 06); dictation still supported | Open (needs real doctors) |
| OQ-02 | May audio be stored, and for how long? | Department, IT | Delete after review / eval | Open |
| OQ-03 | The real field list of the outpatient exam sheet (EForm schema) | Operations IT (week-2 report §5) | The 53 fields of `form_catalog.json` | Open |
| OQ-04 | Should voice-derived values get their own source type instead of `ai_inferred`? | Owner | Use `ai_inferred` | Open |
| OQ-05 | Pilot hardware (clinic workstation GPU/CPU)? | Vinmec IT | RTX 4050 laptop for dev | Open |
| OQ-06 | Term lexicon: do doctors have an abbreviation / shortcut list in use? | Outpatient doctors | Built from the reports + ICD-10 | Open |
| OQ-07 | Is "positive wins on mixed mentions" (ADR 04 §3) and the 0.6 confidence cue (ADR 04 §4) acceptable? | Clinical mentor | As implemented | Open |
| OQ-08 | Where does the reviewed form go: exported JSON only, or pushed to an EMR / EForm? | Owner, Vinmec IT | JSON export | Open |
