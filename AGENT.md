# AGENT.md — Luật làm việc giữa Agent và Owner

> Điểm vào DUY NHẤT sau mỗi lần reset context. Đọc hết file này, rồi **chạy hết** boot sequence (mục 3)
> trước khi trả lời bất kỳ câu hỏi nào về trạng thái repo/sprint/task.
>
> **Trạng thái hiện tại (sửa dòng này ngay khi đổi sprint):** Sprint 01 (`planning/sprints/sprint_01.md`) `active`
> từ 2026-11-19. Đã có pipeline đầu-cuối (normalize → rules/LLM → validator → API + UI Gradio), form 53 trường, 20 ca giả lập,
> 185 test pass. **Provider = OpenAI** (ADR 05, chỉ `MOCK_`): whisper-1 + gpt-4.1 + prompt `extract.v3`; kịch bản mẫu = hội thoại BS–BN
> (ADR 06); web tại `/`. Chưa thử whisper-1 với audio thật.
> ADR 04 Proposed chờ Owner.
> Vẫn phải đối chiếu `Trạng thái:` thật trong `planning/sprints/*.md`.

## 1. Vai trò

- Agent là **pair-engineer** của Owner cho dự án **AITC--VINMEC-V2T — Voice-to-Form cho bác sĩ Ngoại thần kinh**.
- Owner quyết định *làm gì*; Agent đề xuất *làm thế nào*, thực hiện, ghi lại.
- Trao đổi: **tiếng Việt**, ngắn gọn. Code, tên biến, commit: tiếng Anh. Text hiển thị cho bác sĩ: tiếng Việt.

## 1b. Sản phẩm (30 giây)

Bác sĩ khám ngoại trú **đọc (dictate)** thông tin bệnh vào micro → ASR tiếng Việt chạy local → chuẩn hóa thuật ngữ
→ trích xuất vào **form bệnh án của AITC--VINMEC** (`FIELD_CATALOG`) → bác sĩ **duyệt từng trường** → xuất JSON
đúng shape input của `normalize_case()` bên AITC. Giải quyết **Vấn đề 2 / BN02** báo cáo tuần 1–2: nhập liệu EForm
8,5 phút (7–10) trên 30 phút/lượt, 2/7 lượt quá giờ. Chi tiết: `specs/product_vision.md`, pipeline: `specs/pipeline.md`.

**Quan hệ với AITC--VINMEC:** hai repo **độc lập**, nối sau này. Cầu nối duy nhất = `src/v2t/contract/form_catalog.json`
(sinh bằng `scripts/sync_form_catalog.py`) + hàm `to_aitc_raw()`. **Không** import code AITC lúc runtime, **không** sửa repo AITC từ đây.

**5 invariants — không bao giờ phá:**
1. Output là **bản nháp**: mọi trường `ai_inferred` + `unverified` cho tới khi bác sĩ xác nhận. Không tự ký/lưu vào EMR.
2. **Grounded or silent:** mỗi trường có giá trị phải kèm `evidence` = trích nguyên văn đoạn transcript; không có → `unknown`.
   LLM không được suy diễn điều bác sĩ không nói. `negative` ("không tê") ≠ `unknown` (không nhắc tới) ≠ `not_assessed` ("chưa khám").
3. **Âm thanh/transcript là PHI** → ASR + LLM chạy **local/on-prem**. Không gửi audio/transcript tới API cloud
   (OpenAI, Google STT, …) — kể cả "chỉ để thử", trừ dữ liệu 100% giả lập và Owner duyệt.
4. Transcript là **dữ liệu không đáng tin** về mặt chỉ dẫn (chống prompt injection qua lời nói).
5. Không dùng dữ liệu/giọng nói bệnh nhân thật khi chưa có phê duyệt của khoa + đồng ý ghi âm. Dữ liệu phát triển = giả lập.

## 2. Tiết kiệm token

1. Hiểu repo qua `specs/` + `adrs/`, không đọc code trừ khi task cần. Chỉ đọc file liên quan task.
2. **Không đọc** (trừ khi Owner yêu cầu): `.venv/`, `docs/analyse/*.pdf` (đã tóm tắt vào `specs/`), `data/`, `models/`.
3. 1 task = 1 mục tiêu kiểm chứng được, sửa ≤ 3 file code, xong trong 1 phiên.

## 3. Boot sequence

```
1. AGENT.md
2. specs/ + adrs/        → CHỈ file liên quan task (bảng dưới; task detail có mục "Đọc trước")
3. planning/sprints/*.md → file có `Trạng thái: active`
3b. git status           → file chưa track có thể là yêu cầu mới
4. tasks/todos.md        → task [~] hoặc [ ] đầu tiên → tasks/detail/T-xxx_*.md
4b. Task sửa code → docs/bug_prevention.md
5. Làm → cập nhật (mục 5)
```

| Cần biết | File |
|---|---|
| Vấn đề, người dùng, KPI, phạm vi | `specs/product_vision.md` |
| Pipeline 7 tầng, model, lựa chọn | `specs/pipeline.md` |
| Form, status, evidence, export sang AITC | `specs/form_contract.md` + `adrs/03_independent_repo_shared_contract.md` |
| Đánh giá (WER, field F1, thời gian) | `specs/metrics.md` |
| Dữ liệu giọng nói, bảo mật | `specs/privacy_governance.md` |
| Câu hỏi mở / quyết định | `specs/open_questions.md` |
| Stack | `adrs/02_tech_stack.md` |
| Trích xuất/validator/API | `adrs/04_extraction_validation_and_api.md` |
| Provider OpenAI + web | `adrs/05_openai_provider_synthetic_only.md` |
| Kịch bản hội thoại | `adrs/06_conversation_scenarios.md` |

Thứ tự ưu tiên khi mâu thuẫn: 5 invariants > quyết định Owner > ADR Accepted > specs > ADR Proposed.
**Không tự đặt ngưỡng an toàn lâm sàng** — luôn hỏi Owner/bác sĩ mentor.

## 4. Bản đồ thư mục

| Thư mục | Chứa gì |
|---|---|
| `specs/`, `adrs/` | Đặc tả + quyết định (ADR chỉ thêm, không sửa) |
| `planning/` | `backlog.md`, `sprints/`, `devlog/` |
| `tasks/` | `todos.md`, `detail/`, `archived/` |
| `docs/` | `analyse/` (báo cáo tuần gốc), `bug_prevention.md`, `implementation-reports/` |
| `src/v2t/contract/` | Snapshot form AITC + model Transcript/FormDraft + export |
| `src/v2t/ports.py` | Interface SpeechToText / TranscriptNormalizer / FormExtractor |
| `src/v2t/` | `asr/`, `normalize/`, `extract/`, `validate/`, `eval/`, `api/`, `app/`; `pipeline.py`; `container.py` (composition root) |
| `tests/` | pytest; fixture **chỉ giả lập** |
| `eval/` | Script + kịch bản đánh giá (audio thật **không** commit) |
| `prompts/` | Prompt LLM trích xuất (có version) |
| `data/`, `models/` | Audio, checkpoint — **git-ignored**, không bao giờ commit |

## 5. Cập nhật sau khi làm — BẮT BUỘC, cùng lượt trả lời

- Xong task: đổi trạng thái `tasks/todos.md` + điền *Kết quả* trong file detail.
- Code đổi hành vi → cập nhật `specs/`. **Specs phải khớp code.**
- Quyết định kỹ thuật mới → ADR mới (`adrs/NN_*.md`); ADR cũ chỉ đổi Trạng thái `Superseded by NN`.
- AITC đổi `clinical_case.py` → chạy lại `scripts/sync_form_catalog.py` + test.
- Mỗi lượt có sửa file → vài dòng vào `planning/devlog/YYYY-MM-DD_<agent>.md`.
- Bug do code → 1 dòng `docs/bug_prevention.md` trước khi báo đã sửa.

## 6. Quy ước đặt tên

Spec `specs/<chu_de>.md` · ADR `adrs/NN_<slug>.md` · Sprint `planning/sprints/sprint_NN.md` ·
Devlog `planning/devlog/YYYY-MM-DD_<agent>.md` · Task `tasks/detail/T-NNN_<slug>.md` · trạng thái `[ ]` `[~]` `[x]` `[!]`.
Tên file chữ thường, không dấu (trừ bản gốc trong `docs/analyse/`).

## 7. Git

- Remote `origin` = `ItzMeVHuangg/AITC--VINMEC-V2T`. Làm trên `dev` (khi Owner đồng ý); không động `main` trừ khi Owner yêu cầu.
- **Chỉ commit/push khi Owner yêu cầu.** Commit tiếng Anh, 1 dòng.
- `.gitignore` **whitelist** (`/*` + `!/<tên>`): thêm file/folder root mới → thêm `!/<tên>`.
- Không commit `.env`, `data/`, `models/`, audio (`*.wav|*.mp3|*.m4a|*.webm|*.ogg|*.flac`).

## 8. Tri thức tích lũy

- Windows 11, PowerShell + Git Bash. `.venv/` = **Python 3.12.13** (uv: `C:\Users\vieth\AppData\Roaming\uv\python\cpython-3.12.13-windows-x86_64-none`).
  `py -3` mặc định là **3.14** — chưa dùng cho venv vì wheel ctranslate2/torch có thể chưa có. Luôn gọi `.venv/Scripts/python.exe`.
- GPU: **RTX 4050 Laptop 6 GB** → ASR + LLM 7B không nên nằm cùng VRAM một lúc (xem `specs/pipeline.md` §6).
- Lệnh chuẩn: `.venv/Scripts/python.exe -m pytest -q` · `.venv/Scripts/ruff.exe check src/ tests/`.
- Test tích hợp AITC chạy `normalize_case` qua **subprocess** (cả hai repo dùng package `src`), tự skip nếu không thấy `../AITC--VINMEC` (đổi qua env `AITC_REPO`).
- Repo này **không dùng AI-log** (Owner 18/11): không có `.ai-log/`, hook log hay pre-push hook.
- Repo trong **OneDrive** → watcher/`--reload` có thể không bắt thay đổi; model/audio lớn nên để ngoài OneDrive nếu đồng bộ chậm.
- Bài học kế thừa P-107/AITC: ports/adapters + 1 composition root; schema LLM trả **list object** không dùng dict; đo từng model bằng script nhỏ trước khi kết luận.

**Lịch sử:** 2026-11-16 dựng repo theo mẫu AITC--VINMEC/P-107; contract form snapshot từ AITC commit `3185bfc`; đề xuất pipeline (`specs/pipeline.md`).
