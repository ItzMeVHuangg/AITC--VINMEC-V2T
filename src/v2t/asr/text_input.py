"""Typed/pasted text → ``Transcript`` (dev, eval and the text endpoint). One sentence = one segment."""

from __future__ import annotations

import re

from src.v2t.contract.draft import Transcript, TranscriptSegment
from src.v2t.text import nfc

TEXT_INPUT_MODEL = "text-input"
_SENTENCE_END = re.compile(r"(?<=[.!?;])(?<!\.\.\.)\s+|\n+")  # "…cái chỗ... chỗ mông" stays one segment
_SECONDS_PER_CHAR = 0.065  # rough reading speed, only to give segments plausible timestamps


def transcript_from_text(text: str, dictation_id: str) -> Transcript:
    parts = [p.strip() for p in _SENTENCE_END.split(nfc(text)) if p and p.strip()]
    t, segs = 0.0, []
    for i, p in enumerate(parts, 1):
        dur = max(1.0, len(p) * _SECONDS_PER_CHAR)
        segs.append(TranscriptSegment(segment_id=f"s{i}", start_s=round(t, 2), end_s=round(t + dur, 2), text=p))
        t += dur
    return Transcript(dictation_id=dictation_id, asr_model=TEXT_INPUT_MODEL, segments=segs)
