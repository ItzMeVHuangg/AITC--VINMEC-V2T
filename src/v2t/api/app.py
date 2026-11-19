"""HTTP API + web app (docs/architecture_proposal.md §5.1, ADR 05). Bind to localhost.

Run:  .venv/Scripts/python.exe -m uvicorn src.v2t.api.app:create_default_app --factory --host 127.0.0.1 --port 8090
Web:  http://127.0.0.1:8090/
"""

from __future__ import annotations

import csv
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.v2t.container import Settings, service_from_env
from src.v2t.contract.catalog import field_specs, load_snapshot
from src.v2t.contract.draft import FormDraft, to_aitc_raw
from src.v2t.contract.result import DictationResult, Review, ReviewStats, apply_review
from src.v2t.extract.llm import error_detail
from src.v2t.pipeline import DictationService

SYNTHETIC_PREFIX = "MOCK_"  # same convention as AITC (is_synthetic)
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # also the OpenAI audio upload limit
AUDIO_SUFFIXES = {".wav", ".webm", ".ogg", ".mp3", ".m4a", ".mp4", ".flac"}
WEB_DIR = Path(__file__).resolve().parents[1] / "web" / "static"
SAMPLES_DIR = Path(__file__).resolve().parents[3] / "eval" / "scripts"
BASELINE_MINUTES = 8.5


class TextDictation(BaseModel):
    case_id: str = Field(min_length=1)
    text: str = Field(min_length=1, max_length=20_000)
    dictation_id: str | None = None


class ExportRequest(BaseModel):
    draft: FormDraft
    review: Review | None = None  # None → plain draft export (every field unverified)
    elapsed_s: float | None = Field(default=None, ge=0)  # review session duration, for the 8.5-min comparison


class ExportResponse(BaseModel):
    aitc_raw: dict
    stats: ReviewStats | None = None


def _sessions_csv() -> Path:
    return Path(os.environ.get("DATA_DIR", "data")) / "review_sessions.csv"


def log_session(row: dict) -> None:
    """Counts + timing only (no transcript, no values)."""
    path = _sessions_csv()
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def create_app(service: DictationService, settings: Settings) -> FastAPI:
    app = FastAPI(title="AITC--VINMEC V2T", version="0.2.0",
                  description="Voice-to-Form: dictation → grounded draft of the AITC neurosurgery form.")
    origins = [o.strip() for o in os.environ.get(
        "V2T_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])

    def guard(case_id: str) -> None:
        if settings.synthetic_only and not case_id.startswith(SYNTHETIC_PREFIX):
            raise HTTPException(403, f"Chỉ dữ liệu giả lập: mã ca phải bắt đầu bằng {SYNTHETIC_PREFIX} "
                                     "(V2T_SYNTHETIC_ONLY, AGENT.md invariant 5)")

    @app.get("/health/ready")
    def ready() -> dict:
        src = load_snapshot()["source"]
        return {
            "status": "ok",
            "asr": service.asr_ready,
            "extractor": getattr(service.extractor, "name", ""),
            "catalog": {"commit": src["commit"], "fields": len(field_specs())},
            "baseline_minutes": BASELINE_MINUTES,
            **settings.describe(),
        }

    @app.get("/v2t/v1/catalog")
    def catalog() -> list[dict]:
        return [s.model_dump(mode="json") for s in field_specs().values()]

    @app.get("/v2t/v1/samples")
    def samples() -> list[dict]:
        """Synthetic reading scripts (eval/scripts) for demo / testing the flow."""
        out = []
        for p in sorted(SAMPLES_DIR.glob("case_*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            out.append({"id": p.stem, "case_id": d["case_id"], "style": d["style"], "topic": d["topic"],
                        "text": "\n".join(s["text"] for s in d["transcript"]["segments"])})
        return out

    @app.post("/v2t/v1/dictations", response_model=DictationResult)
    def dictate(audio: UploadFile = File(...), case_id: str = Form(...), dictation_id: str | None = Form(None)):
        guard(case_id)
        if not service.asr_ready:
            raise HTTPException(503, "Chưa cấu hình ASR (OPENAI_API_KEY, hoặc ASR_MODEL khi V2T_PROVIDER=local)")
        suffix = Path(audio.filename or "").suffix.lower() or ".webm"
        if suffix not in AUDIO_SUFFIXES:
            raise HTTPException(415, f"Định dạng audio không hỗ trợ: {suffix}")
        data = audio.file.read(MAX_AUDIO_BYTES + 1)
        if not data:
            raise HTTPException(400, "File audio rỗng")
        if len(data) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Audio quá lớn (tối đa 25 MB)")
        fd, tmp = tempfile.mkstemp(suffix=suffix, prefix="v2t_")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            try:
                return service.run_audio(Path(tmp), case_id, dictation_id)
            except HTTPException:
                raise
            except Exception as exc:  # ASR provider error → 502, PHI-free message
                raise HTTPException(502, f"Lỗi nhận dạng giọng nói ({error_detail(exc)})") from exc
        finally:
            Path(tmp).unlink(missing_ok=True)  # audio is never kept server-side (OQ-02 default)

    @app.post("/v2t/v1/dictations/text", response_model=DictationResult)
    def dictate_text(body: TextDictation) -> DictationResult:
        guard(body.case_id)
        return service.run_text(body.text, body.case_id, body.dictation_id)

    @app.post("/v2t/v1/exports", response_model=ExportResponse)
    def export(body: ExportRequest) -> ExportResponse:
        guard(body.draft.case_id)
        if body.review is None:
            return ExportResponse(aitc_raw=to_aitc_raw(body.draft))
        try:
            raw, stats = apply_review(body.draft, body.review)
        except ValueError as exc:
            raise HTTPException(422, f"Quyết định duyệt không hợp lệ: {exc}") from exc
        log_session({
            "finished_at": datetime.now().isoformat(timespec="seconds"), "case_id": body.draft.case_id,
            "elapsed_s": round(body.elapsed_s, 1) if body.elapsed_s is not None else "",
            "fields": len(body.draft.fields), "accepted": stats.accepted, "edited": stats.edited,
            "rejected": stats.rejected, "undecided": stats.undecided,
            "provider": settings.provider, "extractor": getattr(service.extractor, "name", ""),
        })
        return ExportResponse(aitc_raw=raw, stats=stats)

    @app.middleware("http")
    async def no_stale_web(request, call_next):
        response = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-cache"  # always revalidate: clients get web updates immediately
        return response

    if WEB_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

        @app.get("/", include_in_schema=False)
        def index() -> FileResponse:
            return FileResponse(WEB_DIR / "index.html")

    return app


def create_default_app() -> FastAPI:
    service, settings = service_from_env()
    return create_app(service, settings)
