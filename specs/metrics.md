# Metrics & evaluation

## Evaluation data (synthetic only)

1. **Scenarios**: `eval/scripts/case_001..020.{json,txt}` — doctor–patient conversations (ADR 06) with a **gold form**
   (`FormDraft` JSON). To grow toward the 60–80 synthetic cases of the week-3 plan.
2. **Recordings**: team members / volunteers perform the scripts (several voices, clinic noise). Audio lives in `data/`
   (git-ignored); only scripts + gold are committed.
3. ASR supplement: part of VietMed (if the license allows).

## Metrics

| Stage | Metric |
|---|---|
| ASR | WER, CER (`jiwer`); **MTER** = error rate on lexicon terms; spine-level & number accuracy; RTF (processing time / audio length) |
| Extraction | Field precision / recall / F1; status accuracy; `negative` / `unknown` / `not_assessed` confusion; hallucination = predicted field absent from gold |
| Grounding | % of fields dropped by `ungrounded_fields` / validators (target: 0 slipping through) |
| End-to-end | Talk + review time vs manual typing of the same scenario (baseline 8.5 min); edit rate during review; latency from end of speech → form shown |

Thresholds are **technical proposals**; clinical safety thresholds are set by the Owner/mentor.

## How to run (code: `src/v2t/eval/metrics.py`)

- Extraction: `eval/run_extraction_eval.py [--no-llm] [--spoken] [--asr-dir data/asr --asr-model <tag>] [--out eval/results/x.json] [-v]`
  - field match = (name, status); multi-value fields match in order; value: numbers exact, text token-set ≥ 0.8.
  - `dangerous_negatives` = gold is not `negative` but the prediction is `negative` (forbidden by invariant 2) — target 0.
  - `--spoken`: rewrites gold transcripts into spoken form ("lờ bốn lờ năm", "VAS sáu") to exercise the normalizer
    without audio.
- ASR: `eval/run_asr_benchmark.py --models <m1> <m2>` on `data/audio/case_XXX__<speaker>__<style>.wav`
  → WER/CER, MTER, spine-level + number recall, RTF; transcripts saved to `data/asr/` for the extraction eval.

## Rules baseline on the completed conversations (2026-12-01, ADR 14)

The samples were completed and rewritten naturally (T-045): longer visits, more gold fields. Rules only, gold transcripts, 20 cases: P 0.983, R 0.322, F1 0.485, value accuracy 0.843, 1 hallucination, 0 dangerous negatives (`eval/results/conversation_rules_t045.json`). The LLM rows below were measured on the earlier, shorter samples and must be re-run with `eval/run_extraction_eval.py` (OpenAI calls).

## Results on 20 synthetic conversations (2026-11-19, gold transcripts, ADR 06)

| Extractor | Prompt | P | R | F1 | Hallucinations | Dangerous negatives | Mean latency |
|---|---|---|---|---|---|---|---|
| rules only | — | 0.971 | 0.368 | 0.533 | 1 | 0 | 0.01 s |
| gpt-4o-mini | v2 | 0.974 | 0.408 | 0.575 | 3 | 0 | 5.7 s |
| gpt-5.4-mini | v2 | 0.946 | 0.835 | 0.887 | 13 | 1 | 2.8 s |
| gpt-4.1-mini | v3 | 0.960 | 0.801 | 0.874 | 9 | 1 | 7.1 s |
| **gpt-4.1 (default)** | **v3** | **0.976** | **0.915** | **0.945** | **6** | **0** | **4.1 s** |

Result files kept: `eval/results/conversation_rules.json`, `eval/results/conversation_openai_gpt-4.1_v3.json`
(the others are in git history). After these runs the `NEGATION_OFF_TOPIC` and `NEGATION_VAGUE` validators were added
(they block exactly the dangerous-negative errors observed). Limitations: gold written by the agent, no real audio
(ASR not measured), LLM output is not deterministic across runs.

## Earlier results — dictation (before ADR 06, 20 read-aloud cases, rules only)

| Input | Style | P | R | F1 | Value acc | Hallucinations | Dangerous negatives |
|---|---|---|---|---|---|---|---|
| gold transcript | A (section keywords) | 1.00 | 0.993 | 0.996 | 1.00 | 0 | 0 |
| gold transcript | B (free) | 1.00 | 0.839 | 0.912 | 0.974 | 0 | 0 |
| spoken form (`--spoken`) | all | 1.00 | 0.912 | 0.954 | 0.988 | 0 | 0 |

Optimistic: gold and rules were written by the same agent. The 25 missed fields were all `present → unknown`
free-text fields in style B (reason for visit, notes, history) — the LLM's job.
