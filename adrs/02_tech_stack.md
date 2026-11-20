# 02. Tech stack

- Date: 2026-11-16
- Status: Proposed (to be confirmed after benchmarks T-004, T-007). UI row superseded by ADR 05 / ADR 07.

| Layer | Proposed choice | Alternatives |
|---|---|---|
| Language | Python 3.12 (.venv) | — |
| ASR runtime | faster-whisper (CTranslate2, GPU int8_float16) | transformers pipeline |
| ASR model | PhoWhisper-medium/large (CT2) | Whisper large-v3(-turbo), wav2vec2-vi |
| VAD | Silero (built into faster-whisper) | webrtcvad |
| Normalization | rules + rapidfuzz + lexicon | — |
| Extraction LLM | Qwen2.5-7B-Instruct Q4 via Ollama (JSON schema output), OpenAI-compatible adapter | Qwen2.5-3B, vLLM |
| Contract | pydantic v2 | — |
| UI prototype | Gradio (microphone + form) | FastAPI + React (when integrating with AITC) |
| Eval | jiwer + custom scripts | — |

Constraints: all inference local (invariant 3); 6 GB VRAM → run sequentially or use small models.
