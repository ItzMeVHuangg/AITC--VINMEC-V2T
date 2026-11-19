# AITC--VINMEC-V2T — Voice-to-Form

Bác sĩ Ngoại thần kinh đọc thông tin khám → ASR tiếng Việt chạy local → bản nháp **form bệnh án AITC--VINMEC** → bác sĩ duyệt từng trường.

- Agent/người mới: đọc `AGENT.md` trước. Pipeline: `specs/pipeline.md`. Contract với AITC: `specs/form_contract.md`.

## Setup

```bash
bash scripts/setup.sh                      # .venv (Python 3.12) + requirements.txt + .env
.venv/Scripts/python.exe -m pytest -q      # 185 tests (round-trip với ../AITC--VINMEC nếu có)
.venv/Scripts/python.exe -m pip install -r requirements-asr.txt   # khi làm ASR (T-004)
```

## Chạy web (OpenAI, chỉ dữ liệu giả lập — ADR 05)

```bash
cp .env.example .env        # điền OPENAI_API_KEY
.venv/Scripts/python.exe -m uvicorn src.v2t.api.app:create_default_app --factory --host 127.0.0.1 --port 8090
# mở http://127.0.0.1:8090/  → Ghi âm / tải file / chọn kịch bản mẫu → Điền form → duyệt từng trường → Xuất JSON
```

Không có key: web vẫn chạy với văn bản (trích bằng rule), ghi âm bị tắt.

## Khác

```bash
.venv/Scripts/python.exe eval/run_extraction_eval.py --no-llm          # eval trên 20 ca giả lập
.venv/Scripts/python.exe -m uvicorn src.v2t.api.app:create_default_app --factory --host 127.0.0.1 --port 8090
.venv/Scripts/python.exe -m pip install -r requirements-ui.txt && .venv/Scripts/python.exe -m src.v2t.app.review_ui
```

ASR: đặt `ASR_MODEL` trong `.env` (để trống = chỉ nhập văn bản). LLM: `LLM_BASE_URL` + `LLM_MODEL_EXTRACT` (chỉ host local).

Đồng bộ form khi AITC đổi: `.venv/Scripts/python.exe scripts/sync_form_catalog.py --aitc ../AITC--VINMEC`

Chỉ dữ liệu giả lập. Không commit audio, `data/`, `models/`, `.env`.
