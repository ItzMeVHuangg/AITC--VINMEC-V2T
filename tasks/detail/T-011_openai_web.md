# T-011 — OpenAI provider + web app

- Sprint: 01 · Trạng thái: [x] (chờ `OPENAI_API_KEY` để chạy với OpenAI thật)
- Đọc trước: `adrs/05_openai_provider_synthetic_only.md`, `specs/form_contract.md`
- Clinical review: không (luồng), cần bác sĩ thử khi có key

## Mục tiêu
Web chạy đúng luồng: ghi âm/tải file/văn bản → OpenAI ASR + LLM → validator → duyệt từng trường → xuất JSON AITC.

## Kết quả (2026-11-19)
- `src/v2t/asr/openai_stt.py`, `extract/llm.py` (cloud opt-in, schema strict, lỗi HTTP vào cảnh báo), `container.py` (provider + khóa synthetic),
  `api/app.py` (web tại `/`, `/v2t/v1/samples`, lỗi ASR → 502, log thời gian duyệt), `web/static/{index.html,app.css,app.js}`.
- Test `tests/test_openai_flow.py` (OpenAI giả qua `httpx.MockTransport`): audio → ASR → chuẩn hóa → LLM → validator loại
  "negative" bịa → duyệt → export; lỗi 401/429; input sai.
- Đã chạy web thật trên Chrome với server OpenAI giả: upload audio, chọn kịch bản mẫu, tô sáng câu nguồn, sửa VAS (chặn 11 ngoài thang),
  bỏ/đồng ý, export đúng `clinician_verified`/`clinician_entry`/`unverified`, chặn mã ca không `MOCK_`, 0 lỗi console.
- Chưa thử: ghi âm micro thật (cần người), gọi OpenAI thật (chưa có key).
