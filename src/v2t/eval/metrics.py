"""Evaluation metrics (specs/metrics.md). Pure functions; thresholds here are technical, not clinical."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from src.v2t.contract.catalog import ValueStatus, field_specs
from src.v2t.contract.draft import FieldDraft, FormDraft
from src.v2t.text import fold

TEXT_VALUE_MATCH = 0.8  # token-set similarity counted as "value correct" (technical knob)
STATUSES = [s.value for s in ValueStatus]


# ---------------------------------------------------------------- extraction


def _by_name(draft: FormDraft) -> dict[str, list[FieldDraft]]:
    out: dict[str, list[FieldDraft]] = {}
    for f in draft.fields:
        if f.status is not ValueStatus.UNKNOWN:
            out.setdefault(f.name, []).append(f)
    return out


def value_similarity(pred: str | float | None, gold: str | float | None) -> float | None:
    """None when the gold has no value to compare. Numbers: exact; text: token-set ratio on folded text."""
    if gold is None:
        return None
    if pred is None:
        return 0.0
    if isinstance(gold, (int, float)) and not isinstance(gold, bool):
        try:
            return 1.0 if abs(float(pred) - float(gold)) < 1e-6 else 0.0
        except (TypeError, ValueError):
            return 0.0
    return fuzz.token_set_ratio(asr_normalize(str(pred)), asr_normalize(str(gold))) / 100.0


@dataclass
class ExtractionScore:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    hallucinated: int = 0  # predicted fields the gold leaves unknown
    status_confusion: Counter = field(default_factory=Counter)  # (gold_status, pred_status) -> n
    value_scores: list[float] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)

    def add(self, other: ExtractionScore) -> None:
        self.tp += other.tp
        self.fp += other.fp
        self.fn += other.fn
        self.hallucinated += other.hallucinated
        self.status_confusion.update(other.status_confusion)
        self.value_scores += other.value_scores
        self.errors += other.errors

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0

    @property
    def value_accuracy(self) -> float:
        if not self.value_scores:
            return 0.0
        return sum(s >= TEXT_VALUE_MATCH for s in self.value_scores) / len(self.value_scores)

    @property
    def dangerous_negatives(self) -> int:
        """Gold unknown/not_assessed/positive predicted as negative — the error invariant 2 forbids."""
        return sum(n for (g, p), n in self.status_confusion.items() if p == "negative" and g != "negative")

    def summary(self) -> dict:
        return {
            "tp": self.tp, "fp": self.fp, "fn": self.fn,
            "precision": round(self.precision, 3), "recall": round(self.recall, 3), "f1": round(self.f1, 3),
            "value_accuracy": round(self.value_accuracy, 3), "hallucinated": self.hallucinated,
            "dangerous_negatives": self.dangerous_negatives,
        }


def score_extraction(pred: FormDraft, gold: FormDraft) -> ExtractionScore:
    """Field-level match on (name, status). Multiple-value fields are matched entry-by-entry in order."""
    sc = ExtractionScore()
    p, g = _by_name(pred), _by_name(gold)
    for name in sorted(set(p) | set(g) | set(field_specs())):
        ps, gs = p.get(name, []), g.get(name, [])
        if not ps and not gs:
            continue
        n = max(len(ps), len(gs))
        for i in range(n):
            pf = ps[i] if i < len(ps) else None
            gf = gs[i] if i < len(gs) else None
            gst = gf.status.value if gf else "unknown"
            pst = pf.status.value if pf else "unknown"
            sc.status_confusion[(gst, pst)] += 1
            if pf and gf and pst == gst:
                sc.tp += 1
                vs = value_similarity(pf.value, gf.value)
                if vs is not None:
                    sc.value_scores.append(vs)
                    if vs < TEXT_VALUE_MATCH:
                        sc.errors.append({"case": gold.case_id, "field": name, "kind": "value", "score": round(vs, 2)})
                continue
            if pf:
                sc.fp += 1
                if gf is None:
                    sc.hallucinated += 1
            if gf:
                sc.fn += 1
            sc.errors.append({"case": gold.case_id, "field": name, "kind": "status", "gold": gst, "pred": pst})
    return sc


# ---------------------------------------------------------------- ASR

_PUNCT = re.compile(r"[^\w\s/-]", re.UNICODE)


def asr_normalize(text: str) -> str:
    """Text form used for WER/CER: folded, punctuation removed, single spaces."""
    return " ".join(_PUNCT.sub(" ", fold(text)).split())


def wer_cer(reference: str, hypothesis: str) -> tuple[float, float]:
    import jiwer  # noqa: PLC0415 — dev/eval dependency

    ref, hyp = asr_normalize(reference), asr_normalize(hypothesis)
    if not ref:
        return (0.0 if not hyp else 1.0), (0.0 if not hyp else 1.0)
    return jiwer.wer(ref, hyp), jiwer.cer(ref, hyp)


def term_error_rate(reference: str, hypothesis: str, terms: list[str]) -> tuple[float, int]:
    """MTER: share of lexicon-term occurrences in the reference that are missing from the hypothesis."""
    ref, hyp = f" {asr_normalize(reference)} ", f" {asr_normalize(hypothesis)} "
    total = missed = 0
    for t in sorted({asr_normalize(x) for x in terms if x.strip()}, key=len, reverse=True):
        k = ref.count(f" {t} ")
        if not k:
            continue
        total += k
        missed += max(0, k - hyp.count(f" {t} "))
    return (missed / total if total else 0.0), total


_LEVEL = re.compile(r"\b[CTLS]\d{1,2}(?:-[CTLS]\d{1,2})?\b")
_NUMBER = re.compile(r"(?<![\w])\d+(?:[.,/]\d+)?")


def entity_accuracy(reference: str, hypothesis: str) -> dict[str, float | None]:
    """Recall of spine levels and numbers of the reference found in the hypothesis (after normalization)."""
    out: dict[str, float | None] = {}
    for key, pat in (("spine_levels", _LEVEL), ("numbers", _NUMBER)):
        ref = Counter(pat.findall(reference))
        hyp = Counter(pat.findall(hypothesis))
        total = sum(ref.values())
        out[key] = (sum(min(n, hyp[k]) for k, n in ref.items()) / total) if total else None
    return out
