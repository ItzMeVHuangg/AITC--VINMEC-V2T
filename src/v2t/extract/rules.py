"""Deterministic rule extractor (specs/pipeline.md §4.1) — implements ``FormExtractor``.

Three passes over each normalized segment; every value/quote is a slice of the segment text (grounded by
construction):

1. **Section headers** (kiểu A): "Lý do khám: …", "sức cơ …", "chưa khám phản xạ" → text fields.
2. **Numbers**: VAS / "x/10", age, weight, eGFR, free-text symptom duration.
3. **Findings**: literal trigger phrases + clause-level status cues
   (``không …`` → negative, ``chưa khám …`` → not_assessed, uncertainty → left unknown).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pydantic import ValidationError

from src.v2t.contract.catalog import FieldKind, ValueStatus, field_specs
from src.v2t.contract.draft import Evidence, FieldDraft, Transcript, TranscriptSegment
from src.v2t.contract.result import PipelineWarning, WarningCode
from src.v2t.extract.vocab import (
    DURATION_CUES,
    DURATION_EXCLUDES,
    FINDING_TRIGGERS,
    HEADER_PREFIXES,
    HEADERS,
    NA_HEADER_PREFIXES,
    NEGATION_POST,
    NEGATION_PRE,
    NOT_ASSESSED,
    POSITIVE_POST,
    UNCERTAIN_PRE,
    Header,
    Trigger,
)
from src.v2t.ports import Extraction
from src.v2t.text import contains_phrase, phrase_pattern, strip_span

MAX_VALUE_CHARS = 240

# sentence = run of text up to ". " / ";" / "!" / "?" (a dot inside "6.5" or "M51.1" does not split)
_SENTENCE = re.compile(r"(?:[^.;!?]|\.(?=\S))+")
_CLAUSE_SPLIT = re.compile(r"(?:[,;:!?]|\.(?=\s|$))|(?<!\w)(?:nhưng|tuy nhiên|còn|but|however)(?!\w)", re.IGNORECASE)

_NUM = r"(\d{1,3}(?:[.,]\d+)?)"
_NUMBER_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    "pain_vas": (
        re.compile(rf"(?<!\w)VAS\s*:?\s*(?:là\s*)?{_NUM}(?:\s*/\s*10)?", re.IGNORECASE),
        re.compile(rf"(?<![\w./]){_NUM}\s*/\s*10(?![\d/])"),
        re.compile(rf"(?<!\w)mức độ đau\s*:?\s*{_NUM}", re.IGNORECASE),
    ),
    "age_years": (
        re.compile(rf"(?<![\w./]){_NUM}\s*tuổi(?!\w)", re.IGNORECASE),
        re.compile(rf"(?<![\w./]){_NUM}[ -]years?[ -]old", re.IGNORECASE),
        re.compile(rf"(?<!\w)tuổi\s*:\s*{_NUM}", re.IGNORECASE),
    ),
    "weight_kg": (
        re.compile(rf"(?<!\w)cân nặng\s*:?\s*(?:là\s*)?{_NUM}\s*(?:kg|ký|kí|cân)?(?!\w)", re.IGNORECASE),
        re.compile(rf"(?<!\w)weight\s*:?\s*(?:is\s*)?{_NUM}\s*(?:kg)?(?!\w)", re.IGNORECASE),
    ),
    "egfr": (
        re.compile(rf"(?<!\w)eGFR\s*:?\s*(?:là\s*)?{_NUM}", re.IGNORECASE),
        re.compile(rf"(?<!\w)độ lọc cầu thận\s*:?\s*{_NUM}", re.IGNORECASE),
    ),
}
_DURATION = re.compile(
    r"(?:(?:khoảng|gần|hơn|trên|chừng|cách đây|đã|được|for|about|over)\s+)*"
    r"(?<![\w./-])\d{1,3}(?:[.,]\d+)?\s*(?:ngày|tuần|tháng|năm|giờ|days?|weeks?|months?|years?|hours?)(?!\w)(?![ -]old)"
    r"(?:\s+nay)?",
    re.IGNORECASE,
)

_HEADERS_BY_LEN = sorted(HEADERS, key=lambda h: len(h.phrase), reverse=True)
_TRIGGERS_BY_LEN = sorted(FINDING_TRIGGERS, key=lambda t: len(t.phrase), reverse=True)
_CLAUSE_STARTERS = tuple(t.phrase for t in FINDING_TRIGGERS) + NEGATION_PRE + NOT_ASSESSED


@dataclass
class _Mention:
    status: ValueStatus
    value: str | None
    seg: TranscriptSegment
    quote: tuple[int, int]


# Unpunctuated yes/no question: "có … không/chưa" at the end of the sentence. An answer "Có, …" / "thì có, …" /
# "… thì không" is not a question.
_YES_NO_QUESTION = re.compile(r"(?<!\w)có(?!\w)(?!\s*,).*(?<!\w)(?:không|chưa)\s*$", re.IGNORECASE)
_ANSWER_MARK = re.compile(r"(?<!\w)thì\s+(?:không|chưa)(?!\w)", re.IGNORECASE)


# Conditional advice (return precautions): "nếu chân yếu đi thì vào viện ngay", "có yếu tay thì khám ngay",
# "If your arm gets weak, come back". It names findings the patient does not have. A patient's own conditional
# ("đi bộ lâu thì đau tăng") has no action to take, so it still counts.
_ACTION = (r"(?:vào viện|đến viện|nhập viện|đi khám|đến khám|khám ngay|khám lại|tái khám|báo|gọi|quay lại|đưa|"
           r"liên hệ|cấp cứu|come back|call|seek|go to|return)")
_CONDITIONAL_ADVICE = re.compile(
    rf"(?<!\w)thì\s+(?:\S+\s+){{0,3}}?{_ACTION}(?!\w)"
    rf"|(?<!\w)(?:nếu|hễ|if)(?!\w).*(?<!\w){_ACTION}(?!\w)"
    r"|(?<!\w)unless(?!\w)",
    re.IGNORECASE,
)


def _question_spans(text: str) -> list[tuple[int, int]]:
    """Questions ("Có sốt không?") and conditional advice: never evidence of a finding or a value by themselves."""
    spans = []
    for m in _SENTENCE.finditer(text):
        a, b = m.start(), m.end()
        nxt = text[b:b + 1]
        sentence = text[a:b]
        if (nxt == "?" or (_YES_NO_QUESTION.search(sentence) and not _ANSWER_MARK.search(sentence))
                or _CONDITIONAL_ADVICE.search(sentence)):
            spans.append((a, b))
    return spans


def _in_spans(pos: int, spans: list[tuple[int, int]]) -> bool:
    return any(a <= pos < b for a, b in spans)


def _clauses(text: str, start: int, end: int) -> list[tuple[int, int]]:
    out, cur = [], start
    for m in _CLAUSE_SPLIT.finditer(text, start, end):
        out.append((cur, m.start()))
        cur = m.end()
    out.append((cur, end))
    return [strip_span(text, a, b) for a, b in out if text[a:b].strip()]


def _last_cue(text: str, start: int, end: int, cues: tuple[str, ...]) -> re.Match[str] | None:
    best = None
    for cue in cues:
        for m in phrase_pattern(cue).finditer(text, start, end):
            if best is None or m.start() > best.start() or (m.start() == best.start() and m.end() > best.end()):
                best = m
    return best


def _first_cue(text: str, start: int, end: int, cues: tuple[str, ...]) -> re.Match[str] | None:
    best = None
    for cue in cues:
        m = phrase_pattern(cue).search(text, start, end)
        if m and (best is None or m.start() < best.start()):
            best = m
    return best


def _value(text: str, a: int, b: int) -> str | None:
    a, b = strip_span(text, a, b, " \t,;:.-–")
    if text[a:b].casefold().startswith("ở "):
        a += 2
    v = text[a:b].strip()
    return v[:MAX_VALUE_CHARS] if v else None


class RuleExtractor:
    name = "rules.v1"

    # ------------------------------------------------------------ public

    def extract(self, transcript: Transcript, only: frozenset[str] | None = None) -> Extraction:
        warnings: list[PipelineWarning] = []
        mentions: dict[str, list[_Mention]] = {}
        text_entries: list[tuple[str, _Mention]] = []  # ordered, for multiple-value fields
        durations: list[_Mention] = []

        for seg in transcript.segments:
            self._headers(seg, text_entries)
            self._numbers(seg, mentions, durations)
            self._findings(seg, mentions)

        fields: list[FieldDraft] = []
        seen_single: set[str] = set()
        for name, m in text_entries:
            spec = field_specs()[name]
            if not spec.multiple:
                if name in seen_single:
                    continue
                seen_single.add(name)
            fields += self._to_field(name, [m], warnings)
        if "symptom_duration" not in seen_single and durations:
            fields += self._to_field("symptom_duration", durations[:1], warnings)
        for name, ms in mentions.items():
            if name in seen_single:
                continue
            fields += self._to_field(name, ms, warnings)

        if only is not None:
            fields = [f for f in fields if f.name in only]
        return Extraction(fields=fields, warnings=warnings)

    # ------------------------------------------------------------ pass 1: headers

    def _match_header(self, text: str, pos: int, end: int) -> tuple[Header, int, int, bool] | None:
        """Header starting at ``pos``: (header, header_start, header_end, not_assessed_prefix)."""
        na = False
        start = pos
        for pre in NA_HEADER_PREFIXES:
            m = phrase_pattern(pre).match(text, pos, end)
            if m:
                na, pos = True, m.end()
                while pos < end and text[pos] == " ":
                    pos += 1
                break
        if not na:
            for pre in HEADER_PREFIXES:
                m = phrase_pattern(pre).match(text, pos, end)
                if m and m.end() < end and text[m.end()] == " ":
                    hit = self._match_header(text, m.end() + 1, end)
                    if hit and hit[0].field and not hit[3]:
                        return hit
        for h in _HEADERS_BY_LEN:
            m = phrase_pattern(h.phrase).match(text, pos, end)
            if not m:
                continue
            rest = text[m.end():end].lstrip(" :").casefold()
            if any(rest.startswith(x) for x in h.not_followed_by):
                continue
            if na and h.field is None:
                return None
            return h, start, m.end(), na
        return None

    def _clause_starts(self, text: str, s: int, e: int) -> list[int]:
        starts = [s]
        for m in re.finditer(r",\s*", text[s:e]):
            starts.append(s + m.end())
        return starts

    def _headers(self, seg: TranscriptSegment, out: list[tuple[str, _Mention]]) -> None:
        text = seg.text
        questions = _question_spans(text)
        for sm in _SENTENCE.finditer(text):
            if _in_spans(sm.start(), questions):
                continue
            s, e = strip_span(text, sm.start(), sm.end(), " ")
            hits: list[tuple[Header, int, int, bool]] = []
            starts = self._clause_starts(text, s, e)
            for p in starts:
                hit = self._match_header(text, p, e)
                while hit and hit[0].field is None:  # group header: "Khám thần kinh: sức cơ …"
                    q = hit[2]
                    while q < e and text[q] in " :":
                        q += 1
                    hit = self._match_header(text, q, e)
                if hit:
                    hits.append(hit)
            for k, (h, hs, he, na) in enumerate(hits):
                span_end = hits[k + 1][1] if k + 1 < len(hits) else e
                if h.stop_at_findings:
                    for p in starts:
                        if he < p < span_end and _first_cue(text, p, min(span_end, p + 60), _CLAUSE_STARTERS):
                            cue = _first_cue(text, p, min(span_end, p + 60), _CLAUSE_STARTERS)
                            if cue and cue.start() == p:
                                span_end = p
                                break
                qa, qb = strip_span(text, hs, span_end)
                if na:
                    out.append((h.field, _Mention(ValueStatus.NOT_ASSESSED, None, seg, (qa, he))))
                    continue
                value = _value(text, he, span_end)
                if value is None:
                    continue
                if any(value.casefold().startswith(c) for c in NOT_ASSESSED):
                    out.append((h.field, _Mention(ValueStatus.NOT_ASSESSED, None, seg, (qa, qb))))
                    continue
                out.append((h.field, _Mention(ValueStatus.PRESENT, value, seg, (qa, qb))))

    # ------------------------------------------------------------ pass 2: numbers

    def _numbers(self, seg: TranscriptSegment, mentions: dict[str, list[_Mention]], durations: list[_Mention]) -> None:
        text = seg.text
        questions = _question_spans(text)
        for name, patterns in _NUMBER_PATTERNS.items():
            if name in mentions:
                continue
            for pat in patterns:
                m = next((x for x in pat.finditer(text) if not _in_spans(x.start(), questions)), None)
                if m:
                    value = m.group(1).replace(",", ".")
                    mentions[name] = [_Mention(ValueStatus.PRESENT, value, seg, (m.start(), m.end()))]
                    break
        for a, b in _clauses(text, 0, len(text)):
            clause = text[a:b]
            if _in_spans(a, questions):
                continue
            if not any(contains_phrase(clause, c) for c in DURATION_CUES):
                continue
            if any(contains_phrase(clause, x) for x in DURATION_EXCLUDES):
                continue
            m = _DURATION.search(text, a, b)
            if m:
                qa, qb = strip_span(text, m.start(), m.end())
                durations.append(_Mention(ValueStatus.PRESENT, text[qa:qb], seg, (qa, qb)))

    # ------------------------------------------------------------ pass 3: findings

    def _triggers_in(self, text: str, a: int, b: int) -> list[tuple[Trigger, int, int]]:
        taken: list[tuple[int, int]] = []
        found: list[tuple[Trigger, int, int]] = []
        clause = text[a:b]
        for trig in _TRIGGERS_BY_LEN:
            if trig.requires and not any(contains_phrase(clause, w) for w in trig.requires):
                continue
            for m in phrase_pattern(trig.phrase).finditer(text, a, b):
                s, e = m.start(), m.end()
                if any(s < te and ts < e for ts, te in taken):
                    continue
                if any(
                    em.start() <= s and e <= em.end()
                    for x in trig.excludes
                    for em in phrase_pattern(x).finditer(text, a, b)
                ):
                    continue
                taken.append((s, e))
                found.append((trig, s, e))
        return sorted(found, key=lambda t: t[1])

    def _findings(self, seg: TranscriptSegment, mentions: dict[str, list[_Mention]]) -> None:
        text = seg.text
        questions = _question_spans(text)
        for a, b in _clauses(text, 0, len(text)):
            if _in_spans(a, questions):
                continue
            hits = self._triggers_in(text, a, b)
            for k, (trig, s, e) in enumerate(hits):
                nxt = hits[k + 1][1] if k + 1 < len(hits) else b
                mention = self._classify(seg, a, s, e, nxt, b)
                if mention is None:
                    continue
                for name in trig.fields:
                    mentions.setdefault(name, []).append(mention)

    def _classify(self, seg: TranscriptSegment, a: int, s: int, e: int, nxt: int, b: int) -> _Mention | None:
        """Status of the trigger at [s, e) in clause [a, b); ``nxt`` = start of the next trigger (cue scope)."""
        text = seg.text
        # 1) not assessed: "Lasègue chưa làm" / "chưa hỏi về cảm giác vùng yên ngựa"
        post_na = _first_cue(text, e, nxt, NOT_ASSESSED)
        if post_na:
            return _Mention(ValueStatus.NOT_ASSESSED, None, seg, (s, post_na.end()))
        pre_na = _last_cue(text, a, s, NOT_ASSESSED)
        if pre_na:
            return _Mention(ValueStatus.NOT_ASSESSED, None, seg, (pre_na.start(), e))
        # 2) uncertainty before the trigger → stay silent (unknown)
        if _last_cue(text, a, s, UNCERTAIN_PRE):
            return None
        # 3) explicit post result: "Lasègue âm tính" / "Hoffmann dương tính …"
        post_neg = _first_cue(text, e, nxt, NEGATION_POST)
        post_pos = _first_cue(text, e, nxt, POSITIVE_POST)
        if post_neg and (post_pos is None or post_neg.start() < post_pos.start()):
            return _Mention(ValueStatus.NEGATIVE, None, seg, (s, post_neg.end()))
        if post_pos:
            qa, qb = strip_span(text, s, b)
            return _Mention(ValueStatus.POSITIVE, _value(text, e, b), seg, (qa, qb))
        # 4) negation before the trigger (same clause): "không sốt", "không có tiền sử ung thư"
        neg = _last_cue(text, a, s, NEGATION_PRE)
        if neg:
            return _Mention(ValueStatus.NEGATIVE, None, seg, (neg.start(), e))
        qa, qb = strip_span(text, s, b)
        return _Mention(ValueStatus.POSITIVE, _value(text, e, b), seg, (qa, qb))

    # ------------------------------------------------------------ assembly

    def _to_field(self, name: str, ms: list[_Mention], warnings: list[PipelineWarning]) -> list[FieldDraft]:
        spec = field_specs()[name]
        if spec.kind is FieldKind.FINDING:
            statuses = {m.status for m in ms}
            if len(statuses) > 1:
                warnings.append(PipelineWarning(code=WarningCode.MIXED_MENTIONS, field=name))
            # Conservative merge: any positive mention wins (never hides a possible red flag), then negative.
            for pick in (ValueStatus.POSITIVE, ValueStatus.NEGATIVE, ValueStatus.NOT_ASSESSED):
                chosen = [m for m in ms if m.status is pick]
                if chosen:
                    break
            ms = chosen[:1]
        m = ms[0]
        value: str | float | None = m.value
        if spec.kind is FieldKind.NUMBER and value is not None:
            value = float(value)
        if spec.kind is FieldKind.FINDING and m.status is not ValueStatus.POSITIVE:
            value = None
        qa, qb = m.quote
        try:
            return [
                FieldDraft(
                    name=name, status=m.status, value=value,
                    evidence=[Evidence(segment_id=m.seg.segment_id, quote=m.seg.text[qa:qb])],
                    confidence=m.seg.confidence,
                )
            ]
        except ValidationError:
            warnings.append(PipelineWarning(code=WarningCode.INVALID_EXTRACTION, field=name,
                                            segment_id=m.seg.segment_id))
            return []
