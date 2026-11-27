# Product vision — AI hỗ trợ ghi chép và gợi ý điều trị

## Problem (field reports, weeks 1–2, CP-02)

- Outpatient neurosurgery / spine doctors take the history and type into the EForm at the same time (initial assessment,
  history, prescription, three digital signatures).
- Data entry takes **8.5 min (7–10)** of a 30-min visit; **2 of 7** observed visits ran 5–15 min over; 18–25 visits per
  doctor per session.
- Much of what is typed has already been said aloud during the visit (BN02). Doctors build their own text shortcuts to cope.
- Quote: *"Entering data while taking the history … creates a lot of pressure and makes it easy to lose focus."*
- The week-2 report calls this **Problem 2**; the week-3 plan compares "standard phrase templates / free text → EForm fields /
  conversation summarizer". V2T combines options 2 and 3.

## Users

Outpatient doctors (primary). Later: inpatient doctors and nurses (BN01 — remember now, enter later).

## Solution

VM21 hosts the outpatient visit. The target workflow summarizes the conversation with transcript evidence, fills the outpatient examination and initial assessment, and lets the clinician review individual fields. A second step uses the reviewed record and approved clinical references to propose entries for treatment and care planning. The clinician reviews each proposal before including it in the exported record.

The prototype supports live extraction on the 53 specialty fields, a grounded summary, review on three outpatient forms, and field-specific treatment suggestions from a local reference registry. [Vietnamese field inventory and VM20 mapping](../docs/product_brief_vi.md) · [Combined workflow](outpatient_workflow.md)

## KPIs (proposed — Owner/mentor decide)

- Time to complete the history/exam part of the form: lower than a baseline measured under the same conditions
  (proposed target ≥ 40% reduction).
- Field F1 ≥ 0.85; `negative`↔`unknown` confusions = 0 on the eval set; ungrounded fields passing the validators = 0.

## Scope

- Current delivery covers Vietnamese speech and text, grounded summary, the specialty fields, three outpatient forms, scoped treatment suggestions and JSON export for synthetic visits.
- Next delivery requires the official forms, clinical reference content, medication policy and evaluation with clinicians. Evaluate documentation accuracy and suggestion quality separately.
- Later work includes EForm integration, broader clinical roles and diarization. Signing, issuing prescriptions and writing orders to a live EMR are outside the current design. Real patient use requires clinical and data approval.
