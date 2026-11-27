"""HTTP API + web app (ADR 04, ADR 05). Bind to localhost.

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
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from src.v2t.container import Settings, build_treatment_service, service_from_env
from src.v2t.contract.catalog import field_specs, load_catalog
from src.v2t.contract.draft import FormDraft, Transcript, to_export, ungrounded_fields
from src.v2t.contract.outpatient_catalog import catalog as outpatient_catalog
from src.v2t.contract.result import DictationResult, Review, ReviewStats, apply_review
from src.v2t.extract.llm import error_detail
from src.v2t.outpatient import OutpatientExport, ReviewedVisit, reviewed_record, summary
from src.v2t.pipeline import DictationService

SYNTHETIC_PREFIX = "MOCK_"  # synthetic case ids (invariant 5)
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # also the OpenAI audio upload limit
AUDIO_SUFFIXES = {".wav", ".webm", ".ogg", ".mp3", ".m4a", ".mp4", ".flac"}
WEB_DIR = Path(__file__).resolve().parents[3] / "frontend" / "dist"  # `npm run build` output (ADR 09)
SAMPLES_DIR = Path(__file__).resolve().parents[3] / "eval" / "scripts"
BASELINE_MINUTES = 8.5


MAX_TRANSCRIPT_CHARS = 40_000  # a long visit is ~10k characters
SPEAKERS = {"BS": "doctor", "BN": "patient"}  # anything else in a script (e.g. "Người nhà") → "relative"


class TextDictation(BaseModel):
    case_id: str = Field(min_length=1)
    text: str = Field(min_length=1, max_length=20_000)
    dictation_id: str | None = None


class TranscriptDictation(BaseModel):
    """The live web view re-sends the whole (growing) raw transcript after every turn."""

    case_id: str = Field(min_length=1)
    transcript: Transcript

    @field_validator("transcript")
    @classmethod
    def _bounded(cls, t: Transcript) -> Transcript:
        if not t.segments:
            raise ValueError("transcript has no segments")
        if sum(len(s.text) for s in t.segments) > MAX_TRANSCRIPT_CHARS:
            raise ValueError(f"transcript longer than {MAX_TRANSCRIPT_CHARS} characters")
        if len({s.segment_id for s in t.segments}) != len(t.segments):
            raise ValueError("duplicate segment_id")
        return t


class ExportRequest(BaseModel):
    draft: FormDraft
    review: Review | None = None  # None → plain draft export (every field unverified)
    elapsed_s: float | None = Field(default=None, ge=0)  # review session duration, for the 8.5-min comparison


class ExportResponse(BaseModel):
    form: dict
    stats: ReviewStats | None = None


class OutpatientDraftRequest(BaseModel):
    draft: FormDraft
    transcript: Transcript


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


def create_app(service: DictationService, settings: Settings, web_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="VoiceForm", version="0.3.0",
                  description="Outpatient visit speech → grounded draft of the neurosurgery form → clinician review.")
    treatment = build_treatment_service(settings)

    def guard(case_id: str) -> None:
        if settings.synthetic_only and not case_id.startswith(SYNTHETIC_PREFIX):
            raise HTTPException(403, f"Chỉ dữ liệu giả lập: mã ca phải bắt đầu bằng {SYNTHETIC_PREFIX} "
                                     "(V2T_SYNTHETIC_ONLY, AGENT.md invariant 5)")

    @app.get("/health/ready")
    def ready() -> dict:
        catalog = load_catalog()
        return {
            "status": "ok",
            "asr": service.asr_ready,
            "extractor": getattr(service.extractor, "name", ""),
            "catalog": {"version": catalog["version"], "fields": len(field_specs())},
            "baseline_minutes": BASELINE_MINUTES,
            **settings.describe(),
        }

    @app.get("/v2t/v1/catalog")
    def catalog() -> list[dict]:
        return [s.model_dump(mode="json") for s in field_specs().values()]

    @app.get("/v2t/v1/samples")
    def samples() -> list[dict]:
        """Synthetic visit scripts (eval/scripts) for demo / testing the flow. Speakers are for display only:
        the extractor never sees them (whisper does not diarize, ADR 06)."""
        out = []
        for p in [*sorted(SAMPLES_DIR.glob("demo_*.json")), *sorted(SAMPLES_DIR.glob("case_*.json"))]:
            d = json.loads(p.read_text(encoding="utf-8"))
            speaker = {s["segment_id"]: s.get("speaker", "") for s in d.get("script", [])}
            turns = [{"segment_id": s["segment_id"], "text": s["text"], "start_s": s["start_s"], "end_s": s["end_s"],
                      "speaker": SPEAKERS.get(speaker.get(s["segment_id"], ""),
                                              "relative" if speaker.get(s["segment_id"]) else "")}
                     for s in d["transcript"]["segments"]]
            out.append({"id": p.stem, "case_id": d["case_id"], "style": d["style"], "topic": d["topic"],
                        "text": "\n".join(t["text"] for t in turns), "turns": turns})
        return out

    def with_upload(audio: UploadFile, run):
        """Store the upload in a temp file only for the ASR call; audio is never kept server-side (OQ-02)."""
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
                return run(Path(tmp))
            except HTTPException:
                raise
            except Exception as exc:  # ASR provider error → 502, PHI-free message
                raise HTTPException(502, f"Lỗi nhận dạng giọng nói ({error_detail(exc)})") from exc
        finally:
            Path(tmp).unlink(missing_ok=True)

    @app.post("/v2t/v1/dictations", response_model=DictationResult)
    def dictate(audio: UploadFile = File(...), case_id: str = Form(...), dictation_id: str | None = Form(None)):
        guard(case_id)
        return with_upload(audio, lambda path: service.run_audio(path, case_id, dictation_id))

    @app.post("/v2t/v1/transcriptions", response_model=Transcript)
    def transcribe(audio: UploadFile = File(...), case_id: str = Form(...), dictation_id: str | None = Form(None)):
        """ASR only, for one chunk of a live visit (the client cuts the recording at pauses)."""
        guard(case_id)
        return with_upload(audio, lambda path: service.transcribe(path, dictation_id))

    @app.post("/v2t/v1/dictations/text", response_model=DictationResult)
    def dictate_text(body: TextDictation) -> DictationResult:
        guard(body.case_id)
        return service.run_text(body.text, body.case_id, body.dictation_id)

    @app.post("/v2t/v1/dictations/transcript", response_model=DictationResult)
    def dictate_transcript(body: TranscriptDictation) -> DictationResult:
        """Normalize → extract → validate on a client-assembled raw transcript (live view)."""
        guard(body.case_id)
        return service.run_transcript(body.transcript, body.case_id)

    @app.post("/v2t/v1/exports", response_model=ExportResponse)
    def export(body: ExportRequest) -> ExportResponse:
        guard(body.draft.case_id)
        if body.review is None:
            return ExportResponse(form=to_export(body.draft))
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
        return ExportResponse(form=raw, stats=stats)

    @app.get("/v2t/v2/outpatient/catalog")
    def form_layout():
        return outpatient_catalog()

    @app.post("/v2t/v2/outpatient/drafts")
    def outpatient_draft(body: OutpatientDraftRequest):
        guard(body.draft.case_id)
        try:
            TranscriptDictation.model_validate({"case_id": body.draft.case_id, "transcript": body.transcript})
        except ValueError as exc:
            raise HTTPException(422, "Bản nháp và hội thoại không khớp.") from exc
        if (body.transcript.dictation_id != body.draft.dictation_id
                or ungrounded_fields(body.draft, body.transcript)):
            raise HTTPException(422, "Bản nháp và hội thoại không khớp.")
        spoken = service.spoken_extractor.extract(body.transcript) if service.spoken_extractor else []
        try:
            return summary(body.draft, body.transcript, spoken)
        except ValueError as exc:
            raise HTTPException(422, "Bản nháp và hội thoại không khớp.") from exc

    @app.post("/v2t/v2/outpatient/suggestions")
    def suggestions(body: ReviewedVisit):
        guard(body.draft.case_id)
        try:
            reviewed = reviewed_record(body)
        except ValueError as exc:
            raise HTTPException(422, "Dữ liệu hoặc quyết định duyệt hồ sơ không hợp lệ.") from exc
        return treatment.suggest(reviewed)

    @app.post("/v2t/v2/outpatient/exports", response_model=ExportResponse)
    def export_outpatient(body: OutpatientExport):
        guard(body.draft.case_id)
        try:
            reviewed = reviewed_record(body)
            form = treatment.export(body, reviewed)
        except ValueError as exc:
            raise HTTPException(422, "Hồ sơ hoặc quyết định duyệt đã đổi hoặc không hợp lệ.") from exc
        return ExportResponse(form=form, stats=reviewed["stats"])

    @app.middleware("http")
    async def cache_policy(request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path.startswith("/assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"  # Vite names are content-hashed
        elif not path.startswith(("/v2t/", "/health")):
            response.headers["Cache-Control"] = "no-cache"  # index.html: clients always get the latest build
        return response

    web = web_dir or WEB_DIR
    if (web / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web, html=True), name="web")  # after the API routes, so they win
    else:
        @app.get("/", include_in_schema=False)
        def frontend_missing() -> PlainTextResponse:
            return PlainTextResponse("Frontend not built: cd frontend && npm install && npm run build", status_code=503)

    return app


def create_default_app() -> FastAPI:
    service, settings = service_from_env()
    return create_app(service, settings)
