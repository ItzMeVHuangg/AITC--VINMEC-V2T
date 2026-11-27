# V2T — Voice-to-Form

Outpatient neurosurgery visit (doctor–patient conversation or dictation) → Vietnamese ASR → deterministic normalization
→ grounded draft of the **outpatient neurosurgery / spine form** (53 fields), **written live on screen while the visit
goes on** → the doctor accepts, edits or rejects every field → JSON export with provenance.

Synthetic data only. Never commit audio, `data/`, `models/` or `.env`.

**AI hỗ trợ ghi chép và gợi ý điều trị** extends the live VM21 workflow to three outpatient forms and treatment suggestions based on clinician-reviewed data. [Field inventory and VM20 mapping (Vietnamese)](docs/product_brief_vi.md) · [Combined workflow](specs/outpatient_workflow.md)

- Agents and new contributors: read [`AGENT.md`](AGENT.md) first.
- Pipeline: [`specs/pipeline.md`](specs/pipeline.md) · Form and export: [`specs/form_contract.md`](specs/form_contract.md)
  · Decisions: [`adrs/`](adrs/) · History: [`CHANGELOG.md`](CHANGELOG.md)

## Requirements

Python 3.12, Node 20+ (for the web UI).

## Setup

```bash
bash scripts/setup.sh     # .venv + requirements.txt, .env from .env.example, frontend install + build
```

Or by hand:

```bash
py -3.12 -m venv .venv && .venv/Scripts/python.exe -m pip install -r requirements.txt
cp .env.example .env                              # set OPENAI_API_KEY (synthetic MOCK_ cases only, ADR 05)
cd frontend && npm install && npm run build
```

Local ASR on an NVIDIA GPU also needs the CUDA wheels noted at the end of [`requirements.txt`](requirements.txt).

## Run

```bash
.venv/Scripts/python.exe -m uvicorn src.v2t.api.app:create_default_app --factory --host 127.0.0.1 --port 8090
```

Open <http://127.0.0.1:8090/> → record, run a sample visit, paste a conversation or upload audio → watch the form being
written → review each field → export. Without an API key the app still works on samples and pasted text (rule extractor).

To try the combined flow, paste `BN: VAS 5.` in a synthetic case and run the visit. Confirm the pain score, then open **Hồ sơ và điều trị → Kế hoạch điều trị và chăm sóc → Tạo gợi ý**. Review the simulated follow-up suggestion and choose **Xuất hồ sơ**.

UI development with hot reload (proxies `/v2t` and `/health` to the backend on :8090):

```bash
cd frontend && npm run dev        # http://127.0.0.1:5173
```

Try the UI without OpenAI calls: start the backend with `V2T_PROVIDER=local EXTRACTOR_MODE=rules ASR_MODEL=`.

## Test

```bash
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/ruff.exe check src/ tests/
cd frontend && npm test && npm run typecheck
```

## Evaluation

```bash
.venv/Scripts/python.exe eval/run_extraction_eval.py --no-llm          # rule extractor on the 20 synthetic scenarios
.venv/Scripts/python.exe eval/run_asr_benchmark.py --models <m1> <m2>   # needs recordings in data/audio/
```

Metrics and latest results: [`specs/metrics.md`](specs/metrics.md).

## Layout

| Path | Contents |
|---|---|
| `src/v2t/` | `asr/`, `normalize/`, `extract/`, `validate/`, `contract/`, `eval/`, `api/`, `pipeline.py`, `container.py` |
| `frontend/` | Vite + React + TypeScript live visit view |
| `tests/` | pytest suite (synthetic fixtures) |
| `eval/` | Eval scripts, lexicon, scenarios + gold forms, results |
| `prompts/` | Versioned LLM prompts |
| `specs/`, `adrs/` | Specifications and architecture decisions |
| `planning/`, `tasks/` | Backlog, sprints, open tasks |
