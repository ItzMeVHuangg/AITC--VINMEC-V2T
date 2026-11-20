# 04. Two-layer extraction, deterministic validators, DictationResult + API

- Date: 2026-11-19
- Status: Proposed (awaiting the Owner; items marked ⚠ need clinical mentor review — OQ-07). Item 10 superseded by ADR 07.

## Context

Sprint 01 needs an end-to-end pipeline on the dev machine (no strong GPU, no Ollama yet, no audio). The AITC form grew to
53 fields (`ccde95c`, with `red_flags`, `medication_safety`). Invariant 2 ("grounded or silent", `unknown` ≠ `negative`)
must be guaranteed **by code**, not by trusting the LLM.

## Decision

1. **Rules first, LLM for the rest** (`extract/composite.py`): deterministic rules (section headers, numbers, triggers +
   negation cues) win over the LLM on the same field; the LLM is asked only for fields the rules left empty, in
   **group batches** (4 batches).
2. **Deterministic validators after every extractor** (`validate/checks.py`) — they never repair values, they **drop** +
   warn: quotes must be verbatim; numbers must appear in the quote; `negative` needs a negation cue in the quote;
   `not_assessed` needs "chưa khám / chưa làm…"; low-confidence ASR segments are flagged "listen again".
3. ⚠ **A finding mentioned several times with different statuses → `positive` wins** (e.g. "Hoffmann dương tính, Babinski
   âm tính" → UMN positive) + `MIXED_MENTIONS` warning. Rationale: never hide a warning sign; the clinician still reviews.
4. ⚠ **`LOW_CONFIDENCE_THRESHOLD=0.6`** is a technical UI cue (exp(avg_logprob)), not a clinical threshold.
5. Triggers map only **spoken words** → fields (no inferring "warfarin" → `anticoagulant_use`, "bệnh thận mạn" →
   `renal_impairment`).
6. **The LLM endpoint must be local/private** (`assert_local_endpoint`) — public hosts are refused at construction time.
7. **`V2T_SYNTHETIC_ONLY=true` by default**: the API/UI refuse any `case_id` not starting with `MOCK_` (invariant 5).
8. **`DictationResult`** (normalized transcript + `raw_text`, draft, warnings, PHI-free trace) is the pipeline output;
   API `POST /v2t/v1/dictations` (audio), `/dictations/text`, `/exports`, `GET /v2t/v1/catalog`, `/health/ready`.
   Temporary audio is deleted right after processing (OQ-02 default).
9. **Reviewed export** (`apply_review`): accept → `ai_inferred` + `clinician_verified`; edit → `clinician_entry` +
   `clinician_verified`; reject → removed; undecided → `unverified`. Round-trip tested with the real `normalize_case`.
10. Gradio remains the dev/eval UI (ADR 02). Whether clinicians review inside AITC is **undecided** (OQ-08) — the API is
    ready for AITC to call once the Owner decides.

## Alternatives considered

- LLM only — simple, but negation cannot be measured or guaranteed on 3–7B models; slow on CPU.
- Rules only — deterministic, but free-form dictation (style B) misses ~16% of text fields (T-008 eval).
- Validators that "repair" status (e.g. downgrade `negative` → `unknown` but keep the field) — dropping the field is
  simpler and safer.

## Consequences

- Eval on 20 synthetic dictations (gold transcripts): rules-only F1 0.954 (A 0.996 · B 0.912), 0 hallucinations,
  0 dangerous negatives. **Optimistic**: gold and rules share an author → real recordings (T-003) + mentor-reviewed gold needed.
- The LLM extractor has code + tests (fake client) but is **not measured** locally (no Ollama; dev machine MX550 2 GB).
- The Owner/mentor must decide items 3 and 4, and where review happens, before an ADR on UI / AITC integration.
