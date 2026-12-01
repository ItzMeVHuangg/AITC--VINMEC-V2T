# Form contract (code: `src/v2t/contract/`)

This describes the specialty draft and v1 export. The three-form layout, reviewed snapshot and treatment review export are defined in [Combined outpatient workflow](outpatient_workflow.md).

## Form definition

`form_catalog.json` is the form definition (ADR 09). `version` + `value_statuses` + `fields[{name, group, kind, label_vi, min_value, max_value, multiple}]`.
**53 fields** in 7 groups: `symptoms` (6), `neuro_exam` (6), `history` (5), `paraclinical` (4, all `multiple`),
`assessment` (3), `red_flags` (22), `medication_safety` (7). Edited by hand; `test_catalog_is_valid` checks unique
snake_case names, known groups, Vietnamese labels, ranges for `number` fields and `multiple` only on `text` fields.
The UI does not show these groups: a recorded field is shown inside an outpatient field (`frontend/src/lib/sections.ts`, ADR 11).

## Status

| kind | valid statuses | Spoken example |
|---|---|---|
| finding | `positive` / `negative` / `not_assessed` / `unknown` | "có tê" / "không rối loạn cơ tròn" / "chưa khám phản xạ" / (not mentioned) |
| text, number | `present` / `not_assessed` / `unknown` | "VAS 6" → 6 |

`unknown` is **never** read as `negative`.

## Models

- `Transcript{dictation_id, asr_model, segments[{segment_id, start_s, end_s, text, confidence, raw_text}]}`
  (`raw_text` = ASR output before normalization, present only when the normalizer changed the segment)
- `FieldDraft{name, status, value, evidence[{segment_id, quote}], confidence}` — a recorded field must have evidence.
- `FormDraft{case_id, dictation_id, fields[]}`; `ungrounded_fields(draft, transcript)` → names of fields whose quote
  does not match the transcript.

## Export (`to_export`, API field `form`)

```json
{"case_id": "...", "source": {"source_type": "ai_inferred", "source_id": "<dictation_id>"},
 "fields": {"numbness": {"status": "positive", "value": "...", "source_type": "ai_inferred",
            "source_id": "<dictation_id>", "source_location": "transcript s3", "verification_status": "unverified"},
            "mri_report_text": [{...}]}}
```

`unknown` fields are omitted: a consumer treats every missing field as `unknown`. `multiple` fields are lists.
`source_location` names the transcript segments quoted as evidence.

## DictationResult (pipeline / API output, `contract/result.py`)

`{dictation_id, case_id, asr_model, transcript, draft, warnings[{code, field, segment_id, detail}], trace{durations_ms,
extractor, prompt_version, normalizer_changes, audio_duration_s}}` — warnings and trace **contain no PHI**.

Warning codes: `UNGROUNDED_FIELD_DROPPED`, `VALUE_NOT_IN_EVIDENCE`, `NEGATION_NOT_IN_EVIDENCE`, `NEGATION_OFF_TOPIC`,
`NEGATION_VAGUE`, `NOT_ASSESSED_NOT_IN_EVIDENCE`, `LOW_ASR_CONFIDENCE`, `MIXED_MENTIONS`, `INVALID_EXTRACTION`,
`LLM_UNAVAILABLE`, `EMPTY_TRANSCRIPT`.

## After clinician review (`apply_review(draft, Review{verified_by, decisions[{index, action, status?, value?}]})`)

| Decision | Export |
|---|---|
| accept | `source_type=ai_inferred`, `verification_status=clinician_verified`, `verified_by` |
| edit | the clinician's value/status, `source_type=clinician_entry`, `clinician_verified`, `verified_by` |
| reject | removed from the export |
| (no decision) | `unverified` — never auto-confirmed (invariant 1) |

Tests: `test_apply_review`, `test_api_export`, `test_full_web_flow_audio_to_reviewed_export`. The web view maps its
decisions (keyed by `name#n`) to draft indexes at export time (`frontend/src/lib/fields.ts::reviewPayload`).
