"""Rules first, LLM for the rest (specs/pipeline.md §4): a field found by rules is never overridden by the LLM."""

from __future__ import annotations

from src.v2t.contract.catalog import field_specs
from src.v2t.contract.draft import Transcript
from src.v2t.ports import Extraction, FormExtractor


class RulesThenLlmExtractor:
    def __init__(self, rules: FormExtractor, llm: FormExtractor | None = None):
        self.rules = rules
        self.llm = llm
        self.name = rules.name + (f"+{llm.name}" if llm else "")

    def extract(self, transcript: Transcript, only: frozenset[str] | None = None) -> Extraction:
        base = self.rules.extract(transcript, only)
        if self.llm is None:
            return base
        filled = {f.name for f in base.fields}
        remaining = frozenset(n for n in field_specs() if n not in filled and (only is None or n in only))
        if not remaining:
            return base
        extra = self.llm.extract(transcript, remaining)
        return Extraction(
            fields=base.fields + [f for f in extra.fields if f.name in remaining],
            warnings=base.warnings + extra.warnings,
            prompt_version=extra.prompt_version,
        )
