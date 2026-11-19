"""Small Vietnamese-text helpers shared by normalizer, rule extractor and validators.

Diacritics are meaningful in Vietnamese ("tê" numb ≠ "tế"), so matching is case-insensitive but never
accent-insensitive. All text is NFC-normalized first (ASR engines and browsers may emit NFD).
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def fold(text: str) -> str:
    """Comparison form: NFC + casefold (accents kept)."""
    return nfc(text).casefold()


@lru_cache(maxsize=4096)
def phrase_pattern(phrase: str) -> re.Pattern[str]:
    """Whole-word, case-insensitive pattern for a (multi-word) phrase. Whitespace inside matches any run."""
    parts = [re.escape(p) for p in phrase.split()]
    body = r"\s+".join(parts)
    return re.compile(rf"(?<![\w]){body}(?![\w])", re.IGNORECASE)


def find_phrase(text: str, phrase: str, start: int = 0) -> re.Match[str] | None:
    return phrase_pattern(phrase).search(text, start)


def contains_phrase(text: str, phrase: str) -> bool:
    return find_phrase(text, phrase) is not None


def strip_span(text: str, start: int, end: int, chars: str = " \t,;:.-–") -> tuple[int, int]:
    """Shrink [start, end) so it does not begin/end with whitespace or punctuation."""
    while start < end and text[start] in chars:
        start += 1
    while end > start and text[end - 1] in chars:
        end -= 1
    return start, end
