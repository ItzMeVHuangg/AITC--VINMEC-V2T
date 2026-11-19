# Todos

| Task | Mô tả | Sprint | TT |
|---|---|---|---|
| T-001 | Dựng môi trường + contract form | 00 | [x] |
| T-010 | Sync form 53 trường (AITC `ccde95c`) + test phát hiện snapshot cũ (sha256) | 01 | [x] |
| T-002 | Lexicon Ngoại thần kinh + 20 kịch bản dictation giả lập + gold form | 01 | [x] (chờ mentor duyệt) |
| T-003 | Ghi âm kịch bản (kiểu A + B, ≥ 3 giọng) vào `data/audio/` | 01 | [ ] (cần người đọc) |
| T-004 | Adapter faster-whisper + script benchmark Whisper vs PhoWhisper (WER/CER/MTER/RTF) | 01 | [~] code xong, chưa đo (chờ T-003 + GPU) |
| T-005 | TranscriptNormalizer: số, tầng cột sống, sửa thuật ngữ | 01 | [x] |
| T-006 | Rule extractor (từ khóa mục, VAS, phủ định/chưa khám) | 01 | [x] |
| T-007 | LLM extractor qua Ollama + prompt + grounding filter | 01 | [~] code + test giả lập xong, chưa đo với Ollama |
| T-008 | Eval harness: field F1, status confusion, hallucination | 01 | [x] |
| T-011 | Provider OpenAI (ASR + LLM) + web app luồng đầu-cuối (ADR 05) | 01 | [x] (chờ key để chạy thật) |
| T-012 | Kịch bản hội thoại BS–BN + prompt v3 + validator phủ định đúng chủ đề / mơ hồ (ADR 06) | 01 | [x] |
| T-009 | UI duyệt Gradio + bấm giờ so với 8,5 phút + API cho AITC | 01 | [~] chạy được, chưa đo với bác sĩ |
