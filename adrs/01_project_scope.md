# 01. V2T project scope

- Date: 2026-11-16
- Status: Accepted

## Context

Week 1–2 field reports: EForm data entry takes 8.5 min per visit (BN02, Problem 2). The Owner proposed: the doctor speaks
the information and the system fills the AITC case form.

## Decision

A separate project `AITC--VINMEC-V2T`: Vietnamese dictation → draft form (the 24 AITC fields at the time) → clinician
review → JSON for AITC. Dictation first, ambient later. Synthetic data only during the sprints.

## Consequences

No CDSS / diagnosis (AITC's job). A self-made voice eval set is required.
