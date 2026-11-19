"""Medical lexicon (eval/lexicon/*.txt): ASR hotwords, exact alias replacement, conservative fuzzy correction."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz

from src.v2t.text import fold, nfc, phrase_pattern

DEFAULT_LEXICON = Path(__file__).resolve().parents[3] / "eval" / "lexicon" / "neurosurgery_vi.txt"

# Fuzzy correction is a technical knob (not a clinical threshold): high enough that only near-identical
# misspellings of multi-syllable terms are rewritten, e.g. "thoát vị đĩa đện" → "thoát vị đĩa đệm".
FUZZY_MIN_SCORE = 92.0
FUZZY_MIN_CHARS = 8


@dataclass(frozen=True)
class Lexicon:
    terms: tuple[str, ...]  # canonical forms
    aliases: dict[str, str] = field(default_factory=dict)  # folded alias -> canonical

    @property
    def hotwords(self) -> list[str]:
        """Decoder-bias terms, most error-prone first: abbreviations/eponyms (MRI, Lasègue, L4-L5) then the rest."""
        return [t for t in self.terms if not t.islower()] + [t for t in self.terms if t.islower() and len(t) >= 3]

    def initial_prompt(self, max_chars: int = 600) -> str:
        """Whisper ``initial_prompt``: a plausible clinical sentence prefix + terms (decoder context ≈ 224 tokens)."""
        head = "Bệnh án ngoại thần kinh, cột sống. "
        out, size = [], len(head)
        for t in self.hotwords:
            if size + len(t) + 2 > max_chars:
                break
            out.append(t)
            size += len(t) + 2
        return head + ", ".join(out) + "."


def parse_lexicon(text: str) -> Lexicon:
    terms: list[str] = []
    aliases: dict[str, str] = {}
    for raw in text.splitlines():
        line = nfc(raw).strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|") if p.strip()]
        canonical, rest = parts[0], parts[1:]
        if canonical not in terms:
            terms.append(canonical)
        for a in rest:
            aliases[fold(a)] = canonical
    return Lexicon(terms=tuple(terms), aliases=aliases)


@lru_cache(maxsize=4)
def load_lexicon(path: Path = DEFAULT_LEXICON) -> Lexicon:
    return parse_lexicon(Path(path).read_text(encoding="utf-8"))


def replace_aliases(text: str, lexicon: Lexicon) -> tuple[str, int]:
    """Exact (case-insensitive, whole-word) alias → canonical. Longest alias first. Returns (text, n_changes)."""
    n = 0
    for alias in sorted(lexicon.aliases, key=len, reverse=True):
        canonical = lexicon.aliases[alias]
        pat = phrase_pattern(alias)

        def _sub(m: re.Match[str], canonical: str = canonical) -> str:
            nonlocal n
            if m.group(0) != canonical:
                n += 1
            return canonical

        text = pat.sub(_sub, text)
    return text, n


_TOKEN = re.compile(r"[\w-]+", re.UNICODE)


def fuzzy_correct(text: str, lexicon: Lexicon) -> tuple[str, int]:
    """Rewrite a window of words into a lexicon term when it is a near-identical misspelling.

    Conservative by construction: same word count as the term, term ≥ FUZZY_MIN_CHARS, score ≥ FUZZY_MIN_SCORE,
    and the window is not itself a known term/alias.
    """
    known = {fold(t) for t in lexicon.terms} | set(lexicon.aliases)
    by_len: dict[int, list[str]] = {}
    for t in lexicon.terms:
        if len(t) >= FUZZY_MIN_CHARS and " " in t:
            by_len.setdefault(len(t.split()), []).append(t)
    if not by_len:
        return text, 0

    tokens = list(_TOKEN.finditer(text))
    out: list[str] = []
    cursor, i, n = 0, 0, 0
    while i < len(tokens):
        best: tuple[float, int, str] | None = None
        for k, candidates in by_len.items():
            if i + k > len(tokens):
                continue
            start, end = tokens[i].start(), tokens[i + k - 1].end()
            window = text[start:end]
            wf = fold(window)
            if wf in known:
                continue
            for term in candidates:
                score = fuzz.ratio(wf, fold(term))
                if score >= FUZZY_MIN_SCORE and (best is None or score > best[0]):
                    best = (score, k, term)
        if best is None:
            i += 1
            continue
        _, k, term = best
        start, end = tokens[i].start(), tokens[i + k - 1].end()
        out.append(text[cursor:start])
        out.append(term)
        cursor = end
        i += k
        n += 1
    out.append(text[cursor:])
    return "".join(out), n
