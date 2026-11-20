# Product vision — V2T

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

Speech from the visit → the system writes a draft of the outpatient neurosurgery form live, while the visit goes on →
the doctor reviews every field. No EMR write, no signing.

## KPIs (proposed — Owner/mentor decide)

- Time to complete the history/exam part of the form: lower than a baseline measured under the same conditions
  (proposed target ≥ 40% reduction).
- Field F1 ≥ 0.85; `negative`↔`unknown` confusions = 0 on the eval set; ungrounded fields passing the validators = 0.

## Scope

- P0: Vietnamese speech, the 53 form fields, per-field review + JSON export, eval on synthetic data.
- P1: replay of the source audio segment; extended lexicon; speaker diarization for conversations.
- P2: prescriptions, EForm / EMR integration, nurses.
- Out of scope: digital signing, writing to a real EMR, diagnosis or treatment suggestions, real patient
  data before approval.
