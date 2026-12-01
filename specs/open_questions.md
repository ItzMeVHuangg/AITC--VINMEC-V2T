# Open questions

| ID | Question | Ask | Interim default | Status |
|---|---|---|---|---|
| OQ-01 | Do doctors prefer dictating (with section keywords or free) or ambient capture of the conversation? When — during or after the visit? | Mentor, outpatient doctors | Owner 2026-11-19: sample scenarios are **doctor–patient conversations** (ADR 06); dictation still supported | Open (needs real doctors) |
| OQ-02 | May audio be stored, and for how long? | Department, IT | Delete after review / eval | Open |
| OQ-03 | What are the official field IDs, option lists, units, roles and conditional sections of all three forms? | Outpatient team, nursing, Operations IT | [Inventory from field notes and 14 images](../docs/product_brief_vi.md) and versioned outpatient catalog | Partially documented. Official initial-assessment and care-plan screens outstanding. |
| OQ-04 | Should voice-derived values get their own source type instead of `ai_inferred`? | Owner | Use `ai_inferred` | Open |
| OQ-05 | Pilot hardware (clinic workstation GPU/CPU)? | Vinmec IT | RTX 4050 laptop for dev | Open |
| OQ-06 | Term lexicon: do doctors have an abbreviation / shortcut list in use? | Outpatient doctors | Built from the reports + ICD-10 | Open |
| OQ-07 | Is "positive wins on mixed mentions" (ADR 04 §3) and the 0.6 confidence cue (ADR 04 §4) acceptable? | Clinical mentor | As implemented | Open |
| OQ-08 | Where does the reviewed form go: exported JSON only, or pushed to an EMR / EForm? | Owner, Vinmec IT | JSON export | Open |
| OQ-09 | For patients over six, how do exposure and symptom count combine? Does “ho và khó thở” count as one option? Which questionnaire version applies? | Clinical and infection-control teams | Owner 2026-12-01 (ADR 11): over six, question 1 or 2 *Có* **and** ≥ 2 symptoms; *Ho và khó thở* is one option. Clinician entry takes precedence. | Partially answered. Questionnaire version outstanding. |
| OQ-11 | From which age (and up to which age) do pregnancy and breastfeeding apply, so the form can hide them for children? | Clinical mentor, nursing | Hidden for male patients only (ADR 13) | Open |
| OQ-10 | Which treatment sources and medication catalog have clinical approval for the clinic, and who can review each care-plan field? | Clinical lead, pharmacy, nursing | Proposed field-level review and citations; missing evidence yields an empty proposal with a reason | Open |
