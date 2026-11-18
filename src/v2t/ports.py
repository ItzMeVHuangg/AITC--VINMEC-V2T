"""Ports (interfaces) for every swappable stage of the pipeline (specs/pipeline.md).

Adapters (faster-whisper, PhoWhisper, Ollama/vLLM, rule-based extractor...) implement these; business code
depends on the Protocols only. The composition root wires them (created with the first adapter task).
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from src.v2t.contract.draft import FormDraft, Transcript


class SpeechToText(Protocol):
    """Stage 2–3: audio file (16 kHz mono WAV) -> segmented transcript. Must run on-prem."""

    def transcribe(self, audio_path: Path, dictation_id: str) -> Transcript: ...


class TranscriptNormalizer(Protocol):
    """Stage 4: spoken-form -> written-form (numbers, spine levels, medical term correction)."""

    def normalize(self, transcript: Transcript) -> Transcript: ...


class FormExtractor(Protocol):
    """Stage 5: transcript -> grounded form draft. LLM or rules; never invents un-dictated values."""

    def extract(self, transcript: Transcript, case_id: str) -> FormDraft: ...
