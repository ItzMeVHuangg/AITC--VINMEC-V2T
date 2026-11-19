# T-009 — UI duyệt + API

- Sprint: 01 · Trạng thái: [~]
- Đọc trước: `specs/pipeline.md` §6–7, `specs/form_contract.md`
- Clinical review: cần (bác sĩ thử luồng duyệt)

## Mục tiêu
Bác sĩ đọc → duyệt từng trường → xuất JSON AITC; đo thời gian so với 8,5 phút.

## Kết quả (2026-11-19)
- `src/v2t/app/review_ui.py` (Gradio, `requirements-ui.txt`), `src/v2t/api/app.py` (FastAPI), `contract/result.py::apply_review`.
- Đã chạy thật: API text endpoint, chặn non-`MOCK_`, UI fill → duyệt → export (gradio_client); export sau duyệt được `normalize_case` AITC nhận (test).
- **Chưa đo** thời gian với bác sĩ thật trên kịch bản giả lập; ASR qua micro cần T-004.
