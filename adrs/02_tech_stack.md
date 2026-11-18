# 02. Tech stack

- Ngày: 2026-11-16
- Trạng thái: Proposed (chốt sau benchmark T-004, T-007)

| Tầng | Lựa chọn đề xuất | Phương án khác |
|---|---|---|
| Ngôn ngữ | Python 3.12 (.venv) | — |
| ASR runtime | faster-whisper (CTranslate2, GPU int8_float16) | transformers pipeline |
| ASR model | PhoWhisper-medium/large (CT2) | Whisper large-v3(-turbo), wav2vec2-vi |
| VAD | Silero (tích hợp faster-whisper) | webrtcvad |
| Chuẩn hóa | rules + rapidfuzz + lexicon | — |
| LLM trích xuất | Qwen2.5-7B-Instruct Q4 qua Ollama (JSON schema output), adapter OpenAI-compatible | Qwen2.5-3B, vLLM |
| Contract | pydantic v2 | — |
| UI prototype | Gradio (micro + form) | FastAPI + React (khi tích hợp AITC) |
| Eval | jiwer + script riêng | — |

Ràng buộc: mọi inference local (invariant 3); 6 GB VRAM → chạy tuần tự hoặc model nhỏ.
