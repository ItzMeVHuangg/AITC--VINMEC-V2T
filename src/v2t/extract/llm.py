"""LLM extractor over an OpenAI-compatible endpoint (Ollama / vLLM / llama.cpp) — implements ``FormExtractor``.

- Invariant 3: the endpoint MUST be local/on-prem. ``assert_local_endpoint`` refuses public hosts — unless the
  composition root passes ``allow_cloud=True``, which it only does for synthetic-only mode (ADR 05).
- Fields are requested per group batch (smaller prompt → fewer inventions on 3–7B models).
- Output schema = list of objects; every item is re-validated with ``FieldDraft``; bad items are dropped.
- Grounding / negation checks run afterwards in ``validate.checks`` (never trusted from the model).
"""

from __future__ import annotations

import ipaddress
import json
import re
import socket
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

from pydantic import ValidationError

from src.v2t.contract.catalog import FieldKind, ValueStatus, field_specs
from src.v2t.contract.draft import FieldDraft, Transcript
from src.v2t.contract.result import PipelineWarning, WarningCode
from src.v2t.ports import Extraction

PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"
DEFAULT_PROMPT = "extract.v3"  # doctor-patient conversations (ADR 06)
DEFAULT_BATCHES: tuple[tuple[str, ...], ...] = (
    ("symptoms", "neuro_exam"),
    ("history", "paraclinical", "assessment"),
    ("red_flags",),
    ("medication_safety",),
)
SINGLE_BATCH: tuple[tuple[str, ...], ...] = (
    ("symptoms", "neuro_exam", "history", "paraclinical", "assessment", "red_flags", "medication_safety"),
)


# ---------------------------------------------------------------- endpoint guard


def assert_local_endpoint(base_url: str, extra_allowed_hosts: tuple[str, ...] = ()) -> None:
    """Raise unless ``base_url`` points to loopback / private network (or an explicitly allowed on-prem host)."""
    host = urlparse(base_url).hostname
    if not host:
        raise ValueError("LLM_BASE_URL has no host")
    if host in extra_allowed_hosts or host == "localhost":
        return
    try:
        addrs = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            addrs = {ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(host, None)}
        except OSError as exc:
            raise ValueError(f"cannot resolve LLM host {host!r}") from exc
    if not all(a.is_loopback or a.is_private or a.is_link_local for a in addrs):
        raise ValueError(
            f"LLM host {host!r} is not local/private: transcripts are PHI and must stay on-prem (AGENT.md invariant 3)"
        )


# ---------------------------------------------------------------- chat client


class ChatClient(Protocol):
    model: str

    def complete_json(self, system: str, user: str, schema: dict) -> str: ...


class OpenAICompatibleChat:
    """Minimal ``/chat/completions`` client with JSON-schema structured output (Ollama ≥ 0.5, vLLM)."""

    def __init__(self, base_url: str, model: str, api_key: str = "local", timeout_s: float = 60.0,
                 allowed_hosts: tuple[str, ...] = (), allow_cloud: bool = False,
                 temperature: float | None = 0.0, transport=None):
        if not allow_cloud:
            assert_local_endpoint(base_url, allowed_hosts)
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s
        self.temperature = temperature
        self.transport = transport  # httpx transport override (tests)

    def complete_json(self, system: str, user: str, schema: dict) -> str:
        import httpx  # noqa: PLC0415

        body: dict = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "form_fields", "strict": True, "schema": schema}},
        }
        if self.temperature is not None:
            body["temperature"] = self.temperature
        if self.model == "gpt-6.1-terra":
            body["reasoning_effort"] = "low"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        with httpx.Client(transport=self.transport, timeout=self.timeout_s) as client:
            r = client.post(f"{self.base_url}/chat/completions", json=body, headers=headers)
            if r.status_code == 400 and "temperature" in body and "temperature" in r.text:
                # reasoning models (gpt-5.x, o-series) only accept the default temperature
                body.pop("temperature")
                self.temperature = None
                r = client.post(f"{self.base_url}/chat/completions", json=body, headers=headers)
        r.raise_for_status()
        message = r.json()["choices"][0]["message"]
        if message.get("refusal"):
            raise RuntimeError("model refusal")
        return message["content"]


# ---------------------------------------------------------------- prompt


def load_prompt(version: str = DEFAULT_PROMPT) -> tuple[str, str]:
    text = (PROMPTS_DIR / f"{version}.md").read_text(encoding="utf-8")
    m = re.search(r"^## SYSTEM\s*$(.*?)^## USER\s*$(.*)", text, re.S | re.M)
    if not m:
        raise ValueError(f"prompt {version} must have '## SYSTEM' and '## USER' sections")
    return m.group(1).strip(), m.group(2).strip()


def response_schema(names: list[str]) -> dict:
    """JSON schema valid for OpenAI strict structured outputs (every key required, no extra keys) and Ollama."""
    evidence = {
        "type": "object",
        "properties": {"segment_id": {"type": "string"}, "quote": {"type": "string"}},
        "required": ["segment_id", "quote"],
        "additionalProperties": False,
    }
    item = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "enum": names},
            "status": {"type": "string", "enum": ["positive", "negative", "present", "not_assessed"]},
            "value": {"anyOf": [{"type": "string"}, {"type": "number"}, {"type": "null"}]},
            "evidence": {"type": "array", "items": evidence},
        },
        "required": ["name", "status", "value", "evidence"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"fields": {"type": "array", "items": item}},
        "required": ["fields"],
        "additionalProperties": False,
    }


def error_detail(exc: Exception) -> str:
    """PHI-free error description (type + HTTP status), safe for warnings/UI."""
    status = getattr(getattr(exc, "response", None), "status_code", None)
    return f"{type(exc).__name__}" + (f" HTTP {status}" if status else "")


def _transcript_block(transcript: Transcript) -> str:
    # Strip our own delimiters from the (untrusted) text so it cannot close the data block.
    return "\n".join(
        f"[{s.segment_id}] {s.text.replace('<<<', '').replace('>>>', '')}" for s in transcript.segments
    )


def _parse_items(content: str) -> list[dict]:
    content = content.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", content, re.S)
    if fence:
        content = fence.group(1)
    data = json.loads(content)
    items = data.get("fields", []) if isinstance(data, dict) else data
    return [i for i in items if isinstance(i, dict)] if isinstance(items, list) else []


def _coerce(item: dict) -> dict:
    spec = field_specs()[item["name"]]
    status = str(item.get("status", "")).strip().lower()
    value = item.get("value")
    if isinstance(value, str) and not value.strip():
        value = None
    if spec.kind is FieldKind.NUMBER and isinstance(value, str):
        m = re.search(r"\d+(?:[.,]\d+)?", value)
        value = float(m.group(0).replace(",", ".")) if m else None
    if spec.kind is FieldKind.TEXT and isinstance(value, (int, float)):
        value = str(value)
    if status in (ValueStatus.NEGATIVE, ValueStatus.NOT_ASSESSED, "unknown"):
        value = None
    evidence = [
        {"segment_id": str(e.get("segment_id", "")), "quote": str(e.get("quote", ""))}
        for e in item.get("evidence") or []
        if isinstance(e, dict) and e.get("quote")
    ]
    return {"name": item["name"], "status": status, "value": value, "evidence": evidence}


class LlmExtractor:
    def __init__(self, client: ChatClient, prompt_version: str = DEFAULT_PROMPT,
                 batches: tuple[tuple[str, ...], ...] = DEFAULT_BATCHES):
        self.client = client
        self.prompt_version = prompt_version
        self.system, self.user_template = load_prompt(prompt_version)
        self.batches = batches
        self.name = f"llm:{client.model}"

    def _fields_table(self, names: list[str]) -> str:
        specs = field_specs()
        return "\n".join(f"- {n} | {specs[n].label_vi} | {specs[n].kind.value}" for n in names)

    def extract(self, transcript: Transcript, only: frozenset[str] | None = None) -> Extraction:
        out = Extraction(prompt_version=self.prompt_version)
        if not transcript.segments:
            return out
        specs = field_specs()
        block = _transcript_block(transcript)
        for groups in self.batches:
            names = [n for n, s in specs.items() if s.group in groups and (only is None or n in only)]
            if not names:
                continue
            user = self.user_template.format(fields_table=self._fields_table(names), transcript=block)
            try:
                items = _parse_items(self.client.complete_json(self.system, user, response_schema(names)))
            except Exception as exc:  # network, HTTP, JSON — never fatal; rules still stand
                out.warnings.append(PipelineWarning(code=WarningCode.LLM_UNAVAILABLE, detail=error_detail(exc)))
                continue
            allowed = set(names)
            for item in items:
                name = item.get("name")
                if name not in allowed:
                    out.warnings.append(PipelineWarning(code=WarningCode.INVALID_EXTRACTION, detail="name"))
                    continue
                try:
                    out.fields.append(FieldDraft(**_coerce(item)))
                except (ValidationError, ValueError, KeyError, TypeError):
                    out.warnings.append(PipelineWarning(code=WarningCode.INVALID_EXTRACTION, field=name))
        return out
