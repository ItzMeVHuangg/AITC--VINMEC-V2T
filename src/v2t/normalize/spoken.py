"""Spoken → written forms for Vietnamese dictation (specs/pipeline.md §3). Deterministic, context-gated.

- Number words are converted only where they are unambiguous: before a unit ("ba tuần" → "3 tuần"), after an
  anchor ("VAS sáu" → "VAS 6"), or in a score "bốn trên năm" → "4/5". "không" (also "no") is never read as 0
  except after "phẩy".
- Spine levels: "lờ bốn lờ năm" / "L bốn L năm" / "L4 L5" → "L4-L5"; pairs are joined only when the two levels
  are adjacent vertebrae (L4→L5, L5→S1, C7→T1, T12→L1).
"""

from __future__ import annotations

import re

_UNITS = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9}
_AFTER_TENS = {**_UNITS, "mốt": 1, "tư": 4, "lăm": 5}
_AFTER_TENS.pop("năm")  # "hai mươi năm" = 20 years; 25 is "hai mươi lăm"
_DECIMAL_DIGITS = {**_UNITS, "không": 0, "lăm": 5}

UNIT_WORDS = (
    "ngày", "tuần", "tháng", "năm", "giờ", "phút", "tuổi", "kg", "ký", "kí", "cân", "độ", "lần", "mm", "cm",
    "mg", "viên", "điểm", "tiếng", "đốt", "tầng", "week", "weeks", "month", "months", "day", "days", "year", "years",
)
ANCHOR_WORDS = ("vas", "egfr", "cân nặng", "độ lọc cầu thận", "glasgow", "mức độ đau")

_WORD = re.compile(r"[^\W\d_]+|\d+(?:[.,]\d+)?|\S", re.UNICODE)


def _parse_number(words: list[str], i: int) -> tuple[float, int] | None:
    """Parse a Vietnamese number starting at words[i] (folded). Returns (value, next_index) or None."""
    n = len(words)

    def unit(j: int, table: dict[str, int]) -> tuple[int, int] | None:
        return (table[words[j]], j + 1) if j < n and words[j] in table else None

    def below_hundred(j: int) -> tuple[int, int] | None:
        if j < n and words[j] == "mười":
            u = unit(j + 1, {**_AFTER_TENS, "một": 1})
            return (10 + u[0], u[1]) if u else (10, j + 1)
        u = unit(j, _UNITS)
        if u is None:
            return None
        if u[1] < n and words[u[1]] == "mươi":
            t = u[0] * 10
            v = unit(u[1] + 1, {**_AFTER_TENS, "một": 1})
            return (t + v[0], v[1]) if v else (t, u[1] + 1)
        return u

    first = below_hundred(i)
    if first is None:
        return None
    value, j = float(first[0]), first[1]
    if j < n and words[j] == "trăm" and value < 10:
        value *= 100
        j += 1
        if j + 1 < n and words[j] in ("linh", "lẻ"):
            u = unit(j + 1, _UNITS)
            if u:
                value += u[0]
                j = u[1]
        else:
            rest = below_hundred(j)
            if rest:
                value += rest[0]
                j = rest[1]
    if j + 1 < n and words[j] == "phẩy":
        digits = []
        k = j + 1
        while k < n and words[k] in _DECIMAL_DIGITS and len(digits) < 3:
            digits.append(str(_DECIMAL_DIGITS[words[k]]))
            k += 1
        if digits:
            value = float(f"{int(value)}.{''.join(digits)}")
            j = k
    return value, j


def numbers_in_text(text: str) -> list[float]:
    """Every number in ``text``, digits or Vietnamese words (no context gating) — used to check evidence."""
    toks = [t.group(0) for t in _WORD.finditer(text)]
    words = [t.casefold() for t in toks]
    out: list[float] = []
    i = 0
    while i < len(words):
        w = words[i]
        if w[0].isdigit():
            out.append(float(w.replace(",", ".")))
            i += 1
            continue
        parsed = _parse_number(words, i) if w != "không" else None
        if parsed:
            out.append(parsed[0])
            i = parsed[1]
        else:
            i += 1
    return out


def _fmt(v: float) -> str:
    return str(int(v)) if v == int(v) else f"{v:g}"


def convert_number_words(text: str) -> tuple[str, int]:
    """Replace context-gated number-word runs by digits. Returns (text, n_changes)."""
    toks = list(_WORD.finditer(text))
    words = [t.group(0).casefold() for t in toks]
    out: list[str] = []
    cursor, i, changes = 0, 0, 0
    while i < len(toks):
        parsed = _parse_number(words, i) if words[i] not in ("không",) else None
        if parsed is None:
            i += 1
            continue
        value, j = parsed
        before = " ".join(words[max(0, i - 3):i])
        after = words[j] if j < len(words) else ""
        anchored = any(before.endswith(a) for a in ANCHOR_WORDS)
        # score "X trên Y" (Y = 5 or 10)
        frac = None
        if j + 1 < len(words) and words[j] == "trên":
            if words[j + 1].isdigit():
                frac = (float(words[j + 1]), j + 2)
            else:
                frac = _parse_number(words, j + 1)
        if frac and frac[0] in (5, 10) and value <= frac[0]:
            start, end = toks[i].start(), toks[frac[1] - 1].end()
            out += [text[cursor:start], f"{_fmt(value)}/{_fmt(frac[0])}"]
            cursor, i, changes = end, frac[1], changes + 1
            continue
        if after in UNIT_WORDS or anchored:
            start, end = toks[i].start(), toks[j - 1].end()
            out += [text[cursor:start], _fmt(value)]
            cursor, i, changes = end, j, changes + 1
            continue
        i = j
    out.append(text[cursor:])
    return "".join(out), changes


_DIGIT_FRACTION = re.compile(r"(?<![\w./-])(\d{1,2})\s+trên\s+(5|10)(?![\w./])")


def convert_digit_fractions(text: str) -> tuple[str, int]:
    """"4 trên 5" → "4/5", "7 trên 10" → "7/10" (only when numerator ≤ denominator)."""
    n = 0

    def sub(m: re.Match[str]) -> str:
        nonlocal n
        if int(m.group(1)) > int(m.group(2)):
            return m.group(0)
        n += 1
        return f"{m.group(1)}/{m.group(2)}"

    return _DIGIT_FRACTION.sub(sub, text), n


# ---------------------------------------------------------------- spine levels

_LEVEL_WORDS = {
    "mười hai": 12, "mười một": 11, "mười": 10, "một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6,
    "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9,
}
_LEVEL_WORD_RE = "|".join(sorted(_LEVEL_WORDS, key=len, reverse=True))
_SPOKEN_LETTER = {"lờ": "L", "l": "L", "xê": "C", "c": "C", "ét": "S", "s": "S", "tê": "T", "t": "T"}
_MAX_LEVEL = {"C": 7, "T": 12, "L": 5, "S": 5}

# "lờ bốn", "L bốn", "xê năm" (not "tê …" alone: "tê" also means numb — handled only inside a pair)
_SINGLE_SPOKEN = re.compile(rf"(?<!\w)((?i:lờ|xê|ét)|L|C|S)\s+((?i:{_LEVEL_WORD_RE}))(?!\w)")
_PAIR_TE = re.compile(
    rf"(?<!\w)((?i:tê)|T)\s+((?i:{_LEVEL_WORD_RE}))\s*(?:-|–|/)?\s*((?i:lờ|tê)|L|T)\s*((?i:{_LEVEL_WORD_RE})|\d{{1,2}})(?!\w)"
)
_SPACED_DIGIT = re.compile(r"(?<![\w])([LCST])\s+(\d{1,2})(?![\w.,/])")
_PAIR = re.compile(r"(?<![\w-])([LCST])(\d{1,2})\s*(?:-|–|/|\s)\s*([LCST])(\d{1,2})(?![\w])")


def _next_level(letter: str, num: int) -> tuple[str, int]:
    if num < _MAX_LEVEL[letter]:
        return letter, num + 1
    return {"C": ("T", 1), "T": ("L", 1), "L": ("S", 1), "S": ("S", num + 1)}[letter]


def _level_num(token: str) -> int:
    return int(token) if token.isdigit() else _LEVEL_WORDS[token.casefold()]


def _valid(letter: str, num: int) -> bool:
    return 1 <= num <= _MAX_LEVEL[letter]


def normalize_spine_levels(text: str) -> tuple[str, int]:
    n = 0

    def single(m: re.Match[str]) -> str:
        nonlocal n
        letter, num = _SPOKEN_LETTER[m.group(1).casefold()], _level_num(m.group(2))
        if not _valid(letter, num):
            return m.group(0)
        n += 1
        return f"{letter}{num}"

    def pair_te(m: re.Match[str]) -> str:
        nonlocal n
        a = ("T", _level_num(m.group(2)))
        b = (_SPOKEN_LETTER[m.group(3).casefold()], _level_num(m.group(4)))
        if not (_valid(*a) and _valid(*b)) or _next_level(*a) != b:
            return m.group(0)
        n += 1
        return f"T{a[1]}-{b[0]}{b[1]}"

    def spaced(m: re.Match[str]) -> str:
        nonlocal n
        letter, num = m.group(1), int(m.group(2))
        if not _valid(letter, num):
            return m.group(0)
        n += 1
        return f"{letter}{num}"

    def pair(m: re.Match[str]) -> str:
        nonlocal n
        a, b = (m.group(1), int(m.group(2))), (m.group(3), int(m.group(4)))
        if not (_valid(*a) and _valid(*b)) or _next_level(*a) != b:
            return m.group(0)
        joined = f"{a[0]}{a[1]}-{b[0]}{b[1]}"
        if joined != m.group(0):
            n += 1
        return joined

    text = _PAIR_TE.sub(pair_te, text)
    text = _SINGLE_SPOKEN.sub(single, text)
    text = _SPACED_DIGIT.sub(spaced, text)
    text = _PAIR.sub(pair, text)
    return text, n
