# AITC--VINMEC-V2T — Voice-to-Form

Bác sĩ Ngoại thần kinh đọc thông tin khám → ASR tiếng Việt chạy local → bản nháp **form bệnh án AITC--VINMEC** → bác sĩ duyệt từng trường.

- Agent/người mới: đọc `AGENT.md` trước. Pipeline: `specs/pipeline.md`. Contract với AITC: `specs/form_contract.md`.

## Setup

```bash
bash scripts/setup.sh                      # .venv (Python 3.12) + requirements.txt + .env
.venv/Scripts/python.exe -m pytest -q      # 10 tests (round-trip với ../AITC--VINMEC nếu có)
.venv/Scripts/python.exe -m pip install -r requirements-asr.txt   # khi làm ASR (T-004)
```

Đồng bộ form khi AITC đổi: `.venv/Scripts/python.exe scripts/sync_form_catalog.py --aitc ../AITC--VINMEC`

Chỉ dữ liệu giả lập. Không commit audio, `data/`, `models/`, `.env`.
