# Sprint 01 — Pipeline đầu-cuối trên dữ liệu giả lập

- Thời gian: 2026-11-19 → 2026-11-26
- Trạng thái: active

## Mục tiêu
Đọc (hoặc dán) một bệnh án giả lập → form nháp grounded → bác sĩ duyệt → JSON được AITC `normalize_case` nhận; có số đo.

## Task
T-010, T-002, T-005, T-006, T-008 xong · T-004, T-007, T-009 code xong, chờ đo · T-003 cần người ghi âm.

## Kết quả
- 141 test pass, ruff sạch. Rules-only F1 0,954 (A 0,996 · B 0,912), 0 hallucination, 0 negative nguy hiểm (gold giả lập).
- API + UI Gradio chạy được; export sau duyệt round-trip với AITC.

## Retro
| Tốt | Chưa tốt | Hành động |
|---|---|---|
| Validator tất định chặn negative không có phủ định | Số eval lạc quan (gold cùng tác giả) | Mentor duyệt gold; ghi âm T-003 |
| Chạy được không cần GPU/LLM | Chưa đo ASR, LLM | Cài Ollama + requirements-asr trên máy RTX 4050 |
