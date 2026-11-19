"""Written → spoken form, to stress-test normalizer + extractor without audio (eval --spoken).

Mimics an ASR that writes what it hears: "L4-L5" → "lờ bốn lờ năm", "VAS 6" → "VAS sáu", "4/5" → "bốn trên năm",
"45 tuổi" → "bốn mươi lăm tuổi", "6.5" → "sáu phẩy năm". Years (≥ 1900) stay digits, as ASR engines print them.
"""

from __future__ import annotations

import re

_U = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
_LETTER = {"L": "lờ", "C": "xê", "S": "ét", "T": "tê"}


def number_words(n: int) -> str:
    if n < 10:
        return _U[n]
    if n < 20:
        u = n - 10
        return "mười" + ("" if u == 0 else " " + ("lăm" if u == 5 else _U[u]))
    if n < 100:
        t, u = divmod(n, 10)
        tail = "" if u == 0 else " " + {1: "mốt", 4: "tư", 5: "lăm"}.get(u, _U[u])
        return f"{_U[t]} mươi{tail}"
    h, r = divmod(n, 100)
    if r == 0:
        return f"{_U[h]} trăm"
    if r < 10:
        return f"{_U[h]} trăm linh {_U[r]}"
    return f"{_U[h]} trăm {number_words(r)}"


def _num(token: str) -> str:
    if "." in token or "," in token:
        a, b = re.split(r"[.,]", token, maxsplit=1)
        return f"{number_words(int(a))} phẩy {' '.join(_U[int(d)] for d in b)}"
    return number_words(int(token))


_LEVEL_PAIR = re.compile(r"(?<![\w])([LCST])(\d{1,2})-([LCST])(\d{1,2})(?![\w])")
_LEVEL = re.compile(r"(?<![\w-])([LCS])(\d)(?![\w-])")
_FRACTION = re.compile(r"(?<![\w./])(\d{1,2})/(5|10)(?![\w./])")
_NUMBER = re.compile(r"(?<![\w./-])(\d{1,3}(?:[.,]\d)?)(?![\w/-]|[.,]\d)")


def spokenize(text: str) -> str:
    text = _LEVEL_PAIR.sub(lambda m: f"{_LETTER[m[1]]} {number_words(int(m[2]))} {_LETTER[m[3]]} {number_words(int(m[4]))}", text)
    text = _LEVEL.sub(lambda m: f"{_LETTER[m[1]]} {number_words(int(m[2]))}", text)
    text = _FRACTION.sub(lambda m: f"{number_words(int(m[1]))} trên {number_words(int(m[2]))}", text)
    return _NUMBER.sub(lambda m: _num(m[1]) if float(m[1].replace(",", ".")) <= 130 else m[1], text)
