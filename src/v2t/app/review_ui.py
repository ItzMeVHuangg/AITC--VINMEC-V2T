"""Gradio review UI (T-009, ADR 02) — dev/eval prototype; the clinician-facing UI is planned inside AITC.

Doctor flow: "Bắt đầu ca" → dictate (mic) or paste text → "Điền form" → review EACH row (ok / x / edit cells)
→ "Xác nhận & xuất JSON". Rows left without a decision stay ``unverified`` (invariant 1). Session timing is
logged to data/review_sessions.csv (counts only, no PHI) to compare with the 8.5-minute EForm baseline.

    .venv/Scripts/python.exe -m src.v2t.app.review_ui        # http://127.0.0.1:7860
"""

from __future__ import annotations

import csv
import json
import os
import time
from datetime import datetime
from pathlib import Path

from src.v2t.container import Settings, service_from_env
from src.v2t.contract.catalog import ValueStatus, field_specs
from src.v2t.contract.result import DictationResult, FieldDecision, Review, ReviewAction, apply_review
from src.v2t.pipeline import DictationService

BASELINE_MINUTES = 8.5  # EForm entry time per visit, weekly report BN02 (specs/product_vision.md)
SESSIONS_CSV = Path(os.environ.get("DATA_DIR", "data")) / "review_sessions.csv"
COLUMNS = ["#", "Nhóm", "Trường", "Trạng thái", "Giá trị", "Trích dẫn", "Đoạn", "Cảnh báo", "Duyệt (ok / x)"]
STATUS_VI = {"positive": "có", "negative": "không", "present": "có giá trị", "not_assessed": "chưa khám"}
VI_STATUS = {v: k for k, v in STATUS_VI.items()} | {s.value: s.value for s in ValueStatus}
GROUP_VI = {"symptoms": "Triệu chứng", "neuro_exam": "Khám TK", "history": "Tiền sử", "paraclinical": "CLS",
            "assessment": "Đánh giá", "red_flags": "Cảnh báo đỏ", "medication_safety": "An toàn thuốc"}
WARNING_VI = {
    "LOW_ASR_CONFIDENCE": "nghe lại", "MIXED_MENTIONS": "nói nhiều lần, khác nhau",
}


def _fmt_time(s: float) -> str:
    return f"{int(s // 60):02d}:{s % 60:04.1f}"


def result_rows(result: DictationResult) -> list[list]:
    specs = field_specs()
    seg_by_id = {s.segment_id: s for s in result.transcript.segments}
    warn_by_field: dict[str, list[str]] = {}
    for w in result.warnings:
        if w.field and w.code.value in WARNING_VI:
            warn_by_field.setdefault(w.field, []).append(WARNING_VI[w.code.value])
    rows = []
    for i, f in enumerate(result.draft.fields):
        spec = specs[f.name]
        ev = f.evidence[0] if f.evidence else None
        seg = seg_by_id.get(ev.segment_id) if ev else None
        where = f"{ev.segment_id} · {_fmt_time(seg.start_s)}" if ev and seg else ""
        value = "" if f.value is None else (f"{f.value:g}" if isinstance(f.value, float) else str(f.value))
        rows.append([i, GROUP_VI.get(spec.group, spec.group), spec.label_vi, STATUS_VI.get(f.status.value, f.status.value),
                     value, " … ".join(e.quote for e in f.evidence), where, ", ".join(warn_by_field.get(f.name, [])), ""])
    return rows


def transcript_markdown(result: DictationResult) -> str:
    low = {w.segment_id for w in result.warnings if w.code.value == "LOW_ASR_CONFIDENCE"}
    lines = [f"**ASR:** `{result.asr_model}` · **Trích xuất:** `{result.trace.extractor}` · "
             f"⏱ {sum(result.trace.durations_ms.values())} ms", ""]
    for s in result.transcript.segments:
        flag = " ⚠️ *nghe lại*" if s.segment_id in low else ""
        lines.append(f"- `{s.segment_id}` **{_fmt_time(s.start_s)}** {s.text}{flag}")
        if s.raw_text:
            lines.append(f"  - <sub>gốc ASR: {s.raw_text}</sub>")
    return "\n".join(lines)


def decisions_from_rows(result: DictationResult, rows: list[list]) -> list[FieldDecision]:
    """ok → accept; x → reject; changed status/value → edit; anything else → no decision (stays unverified)."""
    original = {r[0]: r for r in result_rows(result)}
    out: list[FieldDecision] = []
    for r in rows:
        try:
            idx = int(r[0])
        except (TypeError, ValueError):
            continue
        if idx not in original:
            continue
        mark = str(r[8] or "").strip().lower()
        if mark in ("x", "bỏ", "reject"):
            out.append(FieldDecision(index=idx, action=ReviewAction.REJECT))
            continue
        changed = (str(r[3]).strip(), str(r[4]).strip()) != (str(original[idx][3]), str(original[idx][4]))
        if changed:
            status = VI_STATUS.get(str(r[3]).strip().lower())
            f = result.draft.fields[idx]
            value: str | float | None = str(r[4]).strip() or None
            if value is not None and field_specs()[f.name].kind.value == "number":
                value = float(value.replace(",", "."))
            out.append(FieldDecision(index=idx, action=ReviewAction.EDIT, status=status, value=value))
        elif mark in ("ok", "v", "đồng ý", "accept"):
            out.append(FieldDecision(index=idx, action=ReviewAction.ACCEPT))
    return out


def log_session(row: dict) -> None:
    SESSIONS_CSV.parent.mkdir(parents=True, exist_ok=True)
    new = not SESSIONS_CSV.exists()
    with SESSIONS_CSV.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def build_ui(service: DictationService, settings: Settings):
    import gradio as gr  # noqa: PLC0415 — optional dependency (requirements-ui.txt)

    def start_case(case_id: str):
        return time.time(), f"⏱ Bắt đầu ca `{case_id}` lúc {datetime.now():%H:%M:%S}"

    def fill(case_id: str, audio_path: str | None, text: str, started: float | None):
        if settings.synthetic_only and not case_id.startswith("MOCK_"):
            raise gr.Error("Chỉ dữ liệu giả lập: mã ca phải bắt đầu bằng MOCK_ (invariant 5).")
        if audio_path:
            if not service.asr_ready:
                raise gr.Error("Chưa cấu hình ASR (ASR_MODEL + requirements-asr.txt). Dùng ô văn bản để thử.")
            result = service.run_audio(Path(audio_path), case_id)
        elif text and text.strip():
            result = service.run_text(text, case_id)
        else:
            raise gr.Error("Hãy đọc vào micro hoặc dán văn bản.")
        seg_ids = [s.segment_id for s in result.transcript.segments]
        return (result.model_dump_json(), result_rows(result), transcript_markdown(result),
                gr.update(choices=seg_ids, value=None), started or time.time(), audio_path)

    def play(seg_id: str | None, result_json: str, audio_path: str | None):
        if not (seg_id and result_json and audio_path):
            return None
        try:
            import soundfile as sf  # noqa: PLC0415
        except ImportError:
            return None
        seg = DictationResult.model_validate_json(result_json).transcript.segment(seg_id)
        data, sr = sf.read(audio_path)
        a, b = int(max(0, seg.start_s - 0.3) * sr), int((seg.end_s + 0.3) * sr)
        return sr, data[a:b]

    def export(rows, result_json: str, verified_by: str, started: float | None):
        if not result_json:
            raise gr.Error("Chưa có form để xuất.")
        result = DictationResult.model_validate_json(result_json)
        values = rows.values.tolist() if hasattr(rows, "values") else rows
        try:
            review = Review(verified_by=verified_by.strip() or "unknown", decisions=decisions_from_rows(result, values))
            raw, stats = apply_review(result.draft, review)
        except ValueError as exc:
            raise gr.Error(f"Giá trị sửa không hợp lệ: {exc}") from exc
        elapsed = time.time() - started if started else None
        log_session({
            "finished_at": datetime.now().isoformat(timespec="seconds"), "case_id": result.case_id,
            "elapsed_s": round(elapsed, 1) if elapsed else "", "fields": len(result.draft.fields),
            "accepted": stats.accepted, "edited": stats.edited, "rejected": stats.rejected,
            "undecided": stats.undecided, "asr_model": result.asr_model, "extractor": result.trace.extractor,
        })
        timing = ""
        if elapsed:
            timing = (f"⏱ **{elapsed / 60:.1f} phút** (baseline EForm {BASELINE_MINUTES} phút → "
                      f"{'nhanh hơn' if elapsed / 60 < BASELINE_MINUTES else 'chậm hơn'} "
                      f"{abs(BASELINE_MINUTES - elapsed / 60):.1f} phút). ")
        summary = (f"{timing}Đồng ý {stats.accepted} · Sửa {stats.edited} · Bỏ {stats.rejected} · "
                   f"**Chưa duyệt {stats.undecided}** (giữ trạng thái chưa xác nhận).")
        return json.dumps(raw, ensure_ascii=False, indent=2), summary

    with gr.Blocks(title="V2T — Duyệt form từ giọng đọc") as ui:
        gr.Markdown("## 🎙 Voice-to-Form · Ngoại thần kinh\n"
                    "Bản nháp do AI điền — **bác sĩ duyệt từng trường**. Chỉ dữ liệu giả lập (`MOCK_…`).")
        result_state, started_state, audio_state = gr.State(""), gr.State(None), gr.State(None)
        with gr.Row():
            case_id = gr.Textbox(value="MOCK_V2T_DEMO", label="Mã ca")
            verified_by = gr.Textbox(value="dr_mock", label="Bác sĩ duyệt (verified_by)")
            start_btn = gr.Button("Bắt đầu ca")
        clock = gr.Markdown()
        with gr.Row():
            audio = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Đọc bệnh án (bấm ghi)")
            text = gr.Textbox(lines=6, label="… hoặc dán văn bản (dev/eval)",
                              placeholder="Lý do khám: đau thắt lưng lan xuống chân trái. VAS 6. Không sốt.")
        fill_btn = gr.Button("Điền form", variant="primary")
        with gr.Row():
            with gr.Column(scale=3):
                table = gr.Dataframe(headers=COLUMNS, interactive=True, wrap=True, label="Form nháp — gõ ok / x ở cột Duyệt, sửa trực tiếp Trạng thái/Giá trị")
            with gr.Column(scale=2):
                transcript = gr.Markdown(label="Transcript")
                seg_pick = gr.Dropdown(choices=[], label="Nghe lại đoạn")
                seg_audio = gr.Audio(label="Đoạn audio", interactive=False)
        export_btn = gr.Button("Xác nhận & xuất JSON (AITC)", variant="primary")
        summary = gr.Markdown()
        out_json = gr.Code(language="json", label="aitc_raw → normalize_case()")

        start_btn.click(start_case, [case_id], [started_state, clock])
        fill_btn.click(fill, [case_id, audio, text, started_state],
                       [result_state, table, transcript, seg_pick, started_state, audio_state])
        seg_pick.change(play, [seg_pick, result_state, audio_state], [seg_audio])
        export_btn.click(export, [table, result_state, verified_by, started_state], [out_json, summary])
    return ui


def main() -> None:
    service, settings = service_from_env()
    build_ui(service, settings).launch(server_name="127.0.0.1", server_port=int(os.environ.get("UI_PORT", "7860")))


if __name__ == "__main__":
    main()
