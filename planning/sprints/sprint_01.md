# Sprint 01 — End-to-end pipeline on synthetic data

- Dates: 2026-11-19 → 2026-11-26
- Status: active

## Goal

Speak (or paste) a synthetic visit → grounded draft form → clinician review → JSON export;
with measurements.

## Tasks

Done: T-002, T-005, T-006, T-008, T-010, T-011, T-012, T-013 · code done, awaiting measurement: T-004, T-007, T-009 ·
needs speakers: T-003.

## Results

- 185 pytest + 11 Vitest tests passing, ruff clean, `tsc` clean.
- Rules only on dictation: F1 0.954 (A 0.996 · B 0.912); on conversations the default gpt-4.1 + `extract.v3` reaches
  F1 0.945 with 0 dangerous negatives (`specs/metrics.md`).
- Live-writing visit view in Vite + React (ADR 08/09; OpenAI provider, `MOCK_` only); repo standalone (ADR 09).

## Retro

| Went well | Not yet | Action |
|---|---|---|
| Deterministic validators block negatives without a negation cue / off topic / vague | Eval numbers optimistic (gold by the same author) | Mentor reviews gold; recordings (T-003) |
| Runs without a GPU or local LLM | ASR and local LLM not measured | Install Ollama + the CUDA wheels on the RTX 4050 machine |
