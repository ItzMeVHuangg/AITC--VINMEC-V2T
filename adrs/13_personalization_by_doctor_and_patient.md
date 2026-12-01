# 13. Personalization by doctor and patient

- Date: 2026-12-01
- Status: Accepted

## Context

After ADR 12 every visit starts from a registered patient, but the record still ignored what the clinic already
knows: who is examining, what the patient's previous visit recorded, which form items cannot apply to this patient,
and the sentences each doctor writes again and again.

## Decision

Owner, 2026-12-01, all four directions:

1. **Form adapts to the patient.** For a male patient *Có thai* and *Cho con bú* are hidden and the record derives
   "Không áp dụng" (`not-applicable-male.v1`). The screening note shows only the rule for the patient's age. An
   age threshold for children is a clinical decision and stays open (OQ-11); no age-based hiding is applied.
2. **Previous visit.** `Patient.last_visit` (date, diagnosis, medical history, allergies, home medications) comes
   from the patient directory. The record header summarizes it; each empty carryable field offers it, and one button
   takes all of them (allergens and the medication list only when the status is "Có"). `ReviewedVisit.carried` sends
   field names only; the server reads the values from the directory and records them with
   `source_type: prior_visit` and `source_id: visit:<date>`. Typing over a carried value makes it a clinician entry.
3. **Doctor profile.** A `DoctorDirectory` port with a JSON adapter (`eval/doctors/synthetic_doctors.json`,
   `V2T_DOCTORS_PATH`) lists doctors with title, specialty and clinic; `GET /v2t/v2/doctors`. The top bar selects the
   doctor and the workstation remembers the choice. `ReviewedVisit.doctor_id` makes the examining doctor a directory
   value in the record.
4. **Phrase book.** Each text field has a phrase menu: insert a saved sentence (on a new line), save the field's text
   as a phrase, or remove one. Books are per doctor, seeded from the directory defaults and stored in the
   workstation's localStorage (`v2t.phrases.<doctor_id>`). Inserted text is a clinician entry.

## Alternatives considered

- Pre-fill the previous visit silently: faster, but stale history would enter the record without a decision.
- Store phrase books on the server: shared across workstations, but adds a write API and storage for little gain now.

## Consequences

- Connecting the hospital's visit history and staff directory is an adapter change plus approval (invariant 5).
- Phrase books are templates; clinicians should not save patient-specific details as phrases. They stay on one
  workstation until a server-side store is decided.
