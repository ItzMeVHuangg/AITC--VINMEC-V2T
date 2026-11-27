# Combined outpatient workflow

## Documentation and review

VM21 hosts the visit. Its 53-field specialty catalog powers live transcription, extraction and review. After the encounter, the outpatient panel shows a grounded summary and three forms for the examination, initial assessment and treatment/care plan. Summary statements link to transcript segments. The configured VM21 model can select complete statements for supplemental narrative fields. Explicit field labels and clinician entries also work in rules-only mode. For multiple home medications in pasted text, use one `Thuốc tại nhà:` line per medication.

The outpatient catalog defines choice, multi-choice, dates, blood pressure and repeated medication rows. Allergies are shared across the examination and assessment. The export can derive age at visit and BMI from reviewed values. The supplied screening rule applies through age six. A clinician can enter the result for older patients while OQ-09 remains open.

## Treatment

The service adapts VM20's eight plan sections, section-to-field mapping and reviewed-source filtering. It matches the reference conditions against the clinician-reviewed VM21 snapshot and selects up to four approved entries per section. A clinician can accept, edit or reject each entry. Export rechecks both the record revision and the available suggestions. The plan audit retains proposed text, revised text, sources and reviewer decisions.

This implementation uses deterministic matching against approved reference entries. Medication suggestions remain blocked pending the site's approved medication catalog and checks. The bundled follow-up proposal is labeled **Mô phỏng** and runs only on `MOCK_` visits in synthetic-only mode with no configured registry.

Set `V2T_TREATMENT_KB_PATH` to the local JSON file and restart the app. Each registry row has `document_id`, `chunk_id`, `version`, `title`, `excerpt`, `status`, `section`, `target`, `requirements`, `text` and `rationale`. A requirement has `field` and `equals`. All requirements must match verified values. Supported destinations are defined by `PLAN_TARGETS` in [the catalog](../src/v2t/contract/outpatient_catalog.py). Only `approved` and `published` entries are eligible. `V2T_TREATMENT_ENABLED=false` disables suggestions. Withdrawn sources and new versions take effect after a restart.

## API and compatibility

The original `/v2t/v1` contract serves the 53-field workflow. The outpatient panel uses `/v2t/v2/outpatient`.

- `GET /catalog` returns the version, screen groups, field types and conditions.
- `POST /drafts` accepts the specialty draft and normalized transcript. It returns summary statements and additional draft values.
- `POST /suggestions` also accepts clinician decisions and entries. It returns section results bound to a reviewed record revision.
- `POST /exports` accepts the same review and optional proposal decisions. The response adds `form.outpatient` with reviewed values, evidence, derived-value provenance and proposal decisions. Legacy `form.fields` may still carry undecided entries marked `unverified`.

The UI holds the active visit and review in memory. The JSON export contains the evidence and reviewer label. The label comes from the current prototype's clinician input.
