# 14. Complete natural samples and values read from natural sentences

- Date: 2026-12-01
- Status: Accepted

## Context

The Owner asked that every synthetic sample carry what the three outpatient forms and a treatment plan need, written
as a natural doctor–patient conversation. Three gaps blocked this:

- The L4-L5 demos filled vital signs and tick fields with dictation lines ("Mạch: 74", "Dị ứng: Không"). The
  supplemental pass read only text fields, so natural sentences left numbers and ticks empty.
- The deterministic L4-L5 plan matched diagnosis, MRI and medical history character for character.
- With natural closings, the rule extractor read return precautions ("nếu chân yếu đi hoặc bí tiểu thì vào viện
  ngay") as positive findings.

## Decision

Owner, 2026-12-01: keep all 22 samples, complete them and rewrite them naturally.

1. **Samples.** `eval/author_samples.py` rebuilds the 20 numbered cases from their originals (git `6d47310`): the
   original turns and gold stay; natural turns add medical history, allergies, home medications and pain details,
   infection screening, the nurse's vital signs, general examination, the working diagnosis, management, advice and
   follow-up. Gold gains every specialty field the new turns state; each quote is checked against its turn, and turns
   are normalized as the gold transcripts require. The two L4-L5 demos are rewritten whole.
2. **Spoken values.** The supplemental pass also returns number, blood-pressure and tick fields (vital signs,
   allergy and home-medication status, pain frequency, analgesic use and effect, the three screening questions) with
   a `value`. A value is kept only if it parses for the field and, for numbers and blood pressure, appears in the
   quote. A quote is a whole line or a whole sentence; questions are never evidence.
3. **Requirements.** A reference requirement has `equals` or `includes`. `includes` matches a phrase inside a spoken
   statement, case- and punctuation-insensitive; the phrase must carry its own negation. The demo uses it for the
   diagnosis, MRI finding and the medical history statement.
4. **Rules.** Conditional advice (a condition plus an action such as "vào viện", "khám ngay", "báo", "come back",
   or "unless") is skipped like a question. "chủ yếu" and "thận yếu" no longer trigger weakness.

## Alternatives considered

- Keep dictation lines for vitals and ticks: works in rules mode but is not how a visit sounds.
- Delete the 18 cases that cannot produce a plan offline: loses the extraction benchmark.

## Consequences

- Plans for topics other than L4-L5 need the knowledge store: Supabase (`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`)
  holds the sources loaded for the 20 cases; the bundled local corpus covers L4-L5 only.
- In rules-only mode, tick and number fields from natural speech stay for the clinician to fill.
- LLM extraction metrics in `specs/metrics.md` predate these samples and must be re-measured (OpenAI calls).
