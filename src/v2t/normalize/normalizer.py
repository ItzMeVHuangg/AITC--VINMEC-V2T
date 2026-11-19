"""Rule-based ``TranscriptNormalizer`` (port in src/v2t/ports.py). Deterministic; keeps the original text."""

from __future__ import annotations

import re
from pathlib import Path

from src.v2t.contract.draft import Transcript, TranscriptSegment
from src.v2t.normalize.lexicon import DEFAULT_LEXICON, Lexicon, fuzzy_correct, load_lexicon, replace_aliases
from src.v2t.normalize.spoken import convert_digit_fractions, convert_number_words, normalize_spine_levels
from src.v2t.text import nfc

_SPACES = re.compile(r"[ \t ]+")


class RuleNormalizer:
    def __init__(self, lexicon: Lexicon | None = None, lexicon_path: Path = DEFAULT_LEXICON, fuzzy: bool = True):
        self.lexicon = lexicon or load_lexicon(lexicon_path)
        self.fuzzy = fuzzy
        self.last_changes = 0  # count only (PHI-free), read by the pipeline trace

    def normalize_text(self, text: str) -> tuple[str, int]:
        t = _SPACES.sub(" ", nfc(text)).strip()
        total = 0
        for step in (
            lambda s: replace_aliases(s, self.lexicon),
            normalize_spine_levels,
            convert_number_words,
            convert_digit_fractions,
            normalize_spine_levels,
        ):
            t, n = step(t)
            total += n
        if self.fuzzy:
            t, n = fuzzy_correct(t, self.lexicon)
            total += n
        return t, total

    def normalize(self, transcript: Transcript) -> Transcript:
        segments: list[TranscriptSegment] = []
        changes = 0
        for seg in transcript.segments:
            new, n = self.normalize_text(seg.text)
            changes += n
            raw = seg.raw_text if seg.raw_text is not None else (seg.text if new != seg.text else None)
            segments.append(seg.model_copy(update={"text": new, "raw_text": raw}))
        self.last_changes = changes
        return transcript.model_copy(update={"segments": segments})
