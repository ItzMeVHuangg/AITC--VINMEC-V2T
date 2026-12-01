# 12. A visit starts from a registered patient

- Date: 2026-12-01
- Status: Accepted

## Context

Administrative data (name, birth date, sex, address, payer, insurance number) already exists in the clinic's patient
database. Asking the clinician to type it again, or extracting it from speech, adds work and a source of error. The
Owner specified the flow: the clinician chooses the patient, then examines, then completes the forms.

## Decision

Owner, 2026-12-01:

1. A new port, `ports.PatientDirectory` (`list`, `get`), supplies patients. `container.build_patient_directory` wires
   `patients.JsonPatientDirectory`, which reads `V2T_PATIENTS_PATH` or the bundled synthetic file
   `eval/patients/synthetic_patients.json`. In synthetic-only mode every patient id must start with `MOCK_`.
2. `GET /v2t/v2/patients` lists the patients. `ReviewedVisit` carries `patient_id` and `visit_time` (the browser's
   start of visit, to the minute, so the record revision is stable between suggestion and export).
3. Administrative fields are no longer a form section. The reviewed record adds them from the directory with
   `source_type: patient_registry`; age is derived from the birth date and visit time; visit time and examining doctor
   are `system` entries. Submitted values, accepts or rejects for these fields are refused, and a speech-extracted age is
   replaced by the derived one.
4. The UI opens on a patient search. The record header shows the patient read-only; the forms start at *Lý do vào
   viện*. Redundant display was removed: the case-id field, group tallies, per-field status captions, repeated quotes
   (now a small "Nguồn" link with the quote on hover), the idle footer, and conditional fields whose condition is not
   ticked.

## Alternatives considered

- Keep administrative fields on the form, prefilled: still shows ten rows the clinician should not edit.
- Fetch from the hospital information system now: no access or approval; a later adapter behind the same port.

## Consequences

- Connecting the real patient database is an adapter change plus department approval (invariant 5, OQ-08).
- Visits without a patient (older API clients) still work; the record then has no administrative data.
