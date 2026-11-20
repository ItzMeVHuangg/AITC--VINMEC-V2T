# 06. Sample scenarios as doctor–patient conversations

- Date: 2026-11-19
- Status: Accepted (Owner decision 2026-11-19: "turn the sample cases into conversations; speech structure may be unclear")

## Context

The original 20 scenarios had the doctor **read** a case record (dictation, styles A/B). The Owner wants more realistic
speech: a conversation during the visit, several speakers, questions and answers, hesitations, self-corrections, vague
answers. (Ambient capture used to be P2 — still synthetic data only; OQ-01 stays open with real doctors.)

## Decision

1. `eval/scripts/case_001..020` = conversations; `style` C1 (fairly clear, 8 cases) / C2 (messy, 12 cases); transcripts
   have **no speaker labels** (whisper does not diarize); roles exist only in `script` / `.txt` for recording.
2. Gold (and prompt) rules: a question is not a fact; the status comes from the answer and the evidence includes both
   question and answer; a vague answer that is never clarified → left empty (`unknown`); self-correction → the last
   statement wins.
3. Default prompt `extract.v2` (conversations); `extract.v1` kept for dictation. (Later: `extract.v3`, see `specs/metrics.md`;
   v1/v2 removed from the tree on 2026-11-20 and kept in git history.)
4. Additional deterministic code: the rule extractor **skips questions**; conversational negation ("thì không",
   "chưa nôn", "vẫn bình thường", "isn't"); validators accept spelled-out numbers in quotes ("tầm bảy" → 7) and
   **a `negative` must quote the field's own topic** (`NEGATION_OFF_TOPIC`) — blocking the error measured on gpt-4o-mini:
   "Sốt không? – Không" assigned as `pregnancy = negative`.

## Consequences

- Rules alone are no longer enough (low recall on conversations) → the LLM is the main path; validators are the safety net.
- Results per model: `specs/metrics.md`.
- Next: try `gpt-4o-transcribe-diarize` (speaker separation) once recordings exist (T-003).
