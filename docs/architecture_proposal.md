# Đề xuất kiến trúc V2T ↔ AITC--VINMEC

> **Trạng thái:** Đề xuất (chưa phải ADR). Ngày 2026-11-18.
> **Mục tiêu:** bác sĩ đọc thông tin khám → hệ thống lọc thông tin → điền nháp form bệnh án AITC → bác sĩ duyệt.
> **Ngôn ngữ:** tiếng Việt là chính, tiếng Anh là phụ (thuật ngữ chen trong câu, tùy chọn đọc hoàn toàn bằng tiếng Anh).
> Khi chốt, các mục ở [§8](#8-cần-owner-quyết-định) sẽ được ghi thành ADR 04–06.

## Mục lục

1. [Hiện trạng hai repo](#1-hiện-trạng-hai-repo)
2. [Kiến trúc tổng thể](#2-kiến-trúc-tổng-thể)
3. [Bên trong V2T](#3-bên-trong-v2t)
4. [Tiếng Việt và tiếng Anh](#4-tiếng-việt-và-tiếng-anh)
5. [Contract giữa hai repo](#5-contract-giữa-hai-repo)
6. [Triển khai và quyền riêng tư](#6-triển-khai-và-quyền-riêng-tư)
7. [Lộ trình](#7-lộ-trình)
8. [Cần Owner quyết định](#8-cần-owner-quyết-định)

---

## 1. Hiện trạng hai repo

| | AITC--VINMEC (nhánh `dev`) | AITC--VINMEC-V2T |
|---|---|---|
| **Đã có** | Backend FastAPI theo ports & adapters, `POST /api/v1/copilot/runs` (rules → RAG → LLM → guardrail 10 lớp). Frontend React có luồng **dán bệnh án → tách dữ kiện → "chờ xác nhận" → bác sĩ xác nhận từng trường**. Chỉ dữ kiện đã xác nhận mới được gửi đi phân tích. | Mới có khung: contract form (`src/v2t/contract/`), 3 port (`SpeechToText`, `TranscriptNormalizer`, `FormExtractor`), 10 test pass. |
| **Chưa có** | Nhập liệu bằng giọng nói | ASR, chuẩn hóa, trích xuất, API, UI, eval |
| **Form** | **53 trường**, 7 nhóm, đã thêm `red_flags` (22 trường) và `medication_safety` (7 trường) | Snapshot cũ, **24 trường** (commit `3185bfc`) |
| **Môi trường** | Deploy trên Render, chỉ dữ liệu `MOCK_*` | Laptop RTX 4050 6 GB. **Ollama chưa cài.** |

### Hai điểm cần xử lý trước

> ⚠️ **Snapshot form đã cũ.** `clinical_case.py` bên AITC đã đổi (commit `00c6e25`). Test V2T vẫn pass vì 24 trường cũ
> vẫn hợp lệ, nhưng V2T hiện **không điền được 29 trường** red flag và an toàn thuốc.
> Cần chạy lại: `.venv/Scripts/python.exe scripts/sync_form_catalog.py --aitc ../AITC--VINMEC`

> ✅ **AITC đã có sẵn chỗ cắm.** Luồng "dữ kiện chờ xác nhận" (`frontend/src/lib/record.ts` → `extractFromText`) là nơi
> đúng để đưa kết quả giọng nói vào. Không cần làm thêm một màn duyệt riêng.

---

## 2. Kiến trúc tổng thể

**Ý chính:** V2T là một **service nhận giọng nói**, không phải một app riêng. Bác sĩ vẫn làm việc trong màn
"Bàn khám" của AITC, chỉ có thêm nút micro.

```
┌─ AITC Frontend (Bàn khám) ──────────────────────────────────────────┐
│  [🎙 Giữ để đọc]  MediaRecorder → mỗi lần bấm-giữ = 1 đoạn audio     │
│        │ port DictationApi (mock | http)                             │
└────────┼─────────────────────────────────────────────────────────────┘
         │ POST /v2t/v1/dictations   (chỉ trong LAN / localhost)
         ▼
┌─ V2T service (FastAPI, máy có GPU) ─────────────────────────────────┐
│ [1] VAD + chia đoạn ─► [2] ASR ─► [3] Chuẩn hóa ─► [3b] Tách mục     │
│   ─► [4a] Rule extractor ─► [4b] LLM extractor (phần còn lại)        │
│   ─► [5] Validator: schema + grounding + kiểm phủ định ─► trace      │
└────────┬─────────────────────────────────────────────────────────────┘
         │ DictationResult { transcript (segments + timestamp), fields[], warnings }
         ▼
AITC FE: fromDictation() → RecordFields { source: voice, verification: pending }
         → bác sĩ Xác nhận / Sửa / Bỏ từng trường   (UI có sẵn)
         → chỉ dữ kiện confirmed → /api/v1/copilot/runs   (guardrail có sẵn)
```

### Vì sao chọn cách này

- **Dùng lại toàn bộ cơ chế duyệt của AITC:** nhãn nguồn, xác nhận từng trường, "chỉ gửi dữ kiện đã xác nhận",
  guardrail. Lớp an toàn không bị làm hai lần.
- **V2T vẫn độc lập** (đúng ADR 03): không import code AITC, chỉ nói chung một contract qua HTTP.
- **Gradio chỉ dùng cho dev và eval**, không làm UI cho bác sĩ. Điểm này khác ADR 02 hiện tại.

---

## 3. Bên trong V2T

Code mới được sắp quanh 3 port đã có, theo cùng phong cách ports & adapters với AITC.

```
src/v2t/
  contract/      (đã có) catalog, FormDraft, to_aitc_raw  + thêm DictationResult
  ports.py       (đã có) SpeechToText, TranscriptNormalizer, FormExtractor
  asr/           faster_whisper.py (PhoWhisper / Whisper turbo), router.py, fake.py
  normalize/     spoken_forms.py (số, VAS, "lờ bốn lờ năm" → L4-L5), lexicon.py (rapidfuzz)
  segment/       sections.py — tách transcript theo từ khóa mục → nhóm trường
  extract/       rules.py, llm.py (OpenAI-compatible → Ollama), merge.py (rule thắng LLM)
  validate/      grounding.py, negation.py
  pipeline.py    DictationService.run() — hàm tuần tự, đo thời gian từng tầng, trace không chứa PHI
  container.py   service_from_env()  ← composition root duy nhất
  api/app.py     POST /v2t/v1/dictations, GET /health/ready
```

### Các quyết định chính

#### 3.1. Tách mục trước, trích xuất theo nhóm sau

Đưa cả 53 trường vào một prompt cho model 7B thì dễ bịa và chậm. Thay vào đó:

1. Tách transcript theo mục: "Lý do khám…", "Khám thần kinh…", "Tiền sử…".
2. Mỗi mục chỉ gửi kèm danh sách trường của **nhóm tương ứng**.
3. Bác sĩ đọc tự do (kiểu B) → để LLM phân mục trước, rồi mới trích xuất.

#### 3.2. Red flag là chỗ rủi ro nhất, cần thêm một chốt cứng

| Lời đọc | Status | Điều kiện |
|---|---|---|
| "không sốt", "không có tê vùng yên ngựa", "âm tính" | `negative` | Câu trích dẫn **phải có từ phủ định** |
| "chưa khám phản xạ", "chưa hỏi" | `not_assessed` | Có cụm "chưa khám / chưa hỏi" |
| (không nhắc tới) | `unknown` | Mặc định |

- Trường red flag mà LLM trả `negative` nhưng câu trích **không có từ phủ định** → hạ về `unknown`.
- Kiểm này viết bằng **code tất định** (`validate/negation.py`), không giao cho LLM.
- Khớp invariant "`unknown` ≠ `negative`" của cả hai repo.

#### 3.3. Evidence gắn với audio

Mỗi trường có `segment_id` + câu trích nguyên văn + mốc thời gian. Bác sĩ bấm vào một trường → UI tô sáng câu
nguồn và **phát lại đúng đoạn audio** đó.

#### 3.4. Không ghi đè dữ liệu của bác sĩ

Giọng nói **không bao giờ** ghi đè trường bác sĩ đã xác nhận. Nếu khác nhau → hiện xung đột
"Giọng đọc: X / Hiện tại: Y". AITC đã có `differingFields` để làm việc này.

#### 3.5. Xử lý theo từng lần bấm-giữ, chưa cần streaming

- Mỗi đoạn 10–20 giây được nhận dạng ngay (khoảng 1–3 giây trên RTX 4050).
- Trích xuất chạy khi bác sĩ bấm **"Điền form"**.
- Streaming theo thời gian thực → giai đoạn sau.

#### 3.6. Giới hạn VRAM 6 GB

| Model | VRAM ước tính |
|---|---|
| PhoWhisper-medium int8 | ~1,5 GB |
| Qwen2.5-7B Q4 | ~4,5 GB |
| **Cộng** | **~6 GB → rất sát** |

Có 2 cách: dùng LLM 3B–4B, hoặc **chạy tuần tự** (dỡ ASR rồi mới nạp LLM). Phải đo ở T-007 rồi mới chốt.

---

## 4. Tiếng Việt và tiếng Anh

Ưu tiên tiếng Việt. Tiếng Anh chủ yếu xuất hiện dưới dạng **thuật ngữ chen trong câu tiếng Việt**.

| Tầng | Cách làm |
|---|---|
| **ASR** | Mặc định `language="vi"`, ép cố định. Để Whisper tự nhận ngôn ngữ thì câu trộn hay bị nhảy sang tiếng Anh. PhoWhisper chỉ nhận tiếng Việt → khi bác sĩ chọn đọc tiếng Anh, `asr/router.py` chuyển sang Whisper large-v3-turbo. |
| **Từ chuyên môn chen tiếng Anh** | Đưa vào `hotwords` / `initial_prompt` cả hai dạng: MRI, SLR, Lasègue, Babinski, Hoffmann, eGFR, L4-L5, "thoát vị đĩa đệm"… |
| **Lexicon** | Mỗi thuật ngữ có một dạng chuẩn và các bí danh Việt, Anh, cách đọc. Ví dụ: `"ét en a"`, `"S L R"`, `"nâng chân thẳng"` → `straight_leg_raise` |
| **Trích xuất** | Prompt viết bằng tiếng Việt, danh mục trường gồm `label_vi` kèm bí danh tiếng Anh. Giá trị giữ nguyên lời bác sĩ đọc. |
| **Hiển thị** | Nhãn và cảnh báo bằng tiếng Việt. Code, log, commit bằng tiếng Anh (đúng AGENT.md). |
| **Eval** | Bộ kịch bản có 3 nhóm: thuần Việt · Việt chen thuật ngữ Anh (nhiều nhất) · một ít thuần Anh. Đo WER và tỉ lệ lỗi thuật ngữ y khoa riêng cho từng nhóm. |

---

## 5. Contract giữa hai repo

### 5.1. Endpoint mới `POST /v2t/v1/dictations`

`to_aitc_raw()` làm mất timestamp và trạng thái chờ duyệt, nên V2T trả một kiểu mới:

```json
{
  "dictation_id": "dict_001",
  "asr_model": "PhoWhisper-medium-ct2",
  "transcript": {
    "segments": [
      {"segment_id": "s3", "start_s": 12.4, "end_s": 18.9, "text": "Không sốt, không sụt cân.", "confidence": 0.91}
    ]
  },
  "fields": [
    {"name": "fever", "status": "negative", "value": null,
     "evidence": [{"segment_id": "s3", "quote": "Không sốt"}], "confidence": 0.9}
  ],
  "warnings": [{"code": "LOW_ASR_CONFIDENCE", "segment_id": "s5"}],
  "trace": {"durations_ms": {"asr": 1800, "extract": 2400}, "prompt_version": "extract.v1"}
}
```

- Frontend AITC thêm hàm `fromDictation()` để chuyển sang `RecordFields`
  (`source: voice`, `verification: pending`, `sourceRef: "Giọng đọc · đoạn s3 · 00:12"`).
- `to_aitc_raw()` vẫn giữ cho đường gọi giữa hai backend sau này.

### 5.2. Nhãn nguồn (OQ-04)

Nên thêm `voice_dictation` vào `SourceType` của AITC, và nhãn hiển thị **"Từ giọng đọc — chờ xác nhận"**.
Gộp chung vào `ai_inferred` thì sau này không đo được độ chính xác riêng của luồng giọng nói.

### 5.3. Đồng bộ form

Thêm một test **báo lỗi khi sha256** trong `form_catalog.json` khác file `clinical_case.py` hiện tại của AITC.
Lần sau snapshot cũ sẽ bị phát hiện ngay, thay vì test vẫn pass như hiện nay.

---

## 6. Triển khai và quyền riêng tư

| | Prototype | Pilot |
|---|---|---|
| **Kết nối** | Frontend AITC gọi thẳng V2T | Đi qua backend AITC (auth, audit, kill-switch nằm ở một chỗ) |
| **Hạ tầng** | `docker-compose` chạy AITC + V2T trên máy có GPU | On-prem Vinmec (OQ-05) |
| **Dữ liệu** | Chỉ giả lập | Cần phê duyệt khoa, đồng ý ghi âm |

> 🔒 **Không gửi audio lên Render.** Bản AITC trên Render giữ nguyên, không có nút micro. Demo giọng nói chạy local.
> Audio và transcript là PHI → ASR + LLM chạy local (invariant 3 của V2T).

---

## 7. Lộ trình

### P0 — nền móng (V2T)

- [ ] Đồng bộ lại form 53 trường + test kiểm sha256
- [ ] T-002 Lexicon và kịch bản dictation hai ngôn ngữ + gold form
- [ ] T-004 Benchmark PhoWhisper với Whisper large-v3-turbo (WER / CER / lỗi thuật ngữ / RTF)
- [ ] T-005 Normalizer (số, tầng cột sống, thuật ngữ)
- [ ] T-006 Tách mục + rule extractor
- [ ] T-008 Eval harness (field F1, nhầm status, hallucination)

### P1 — chạy được đầu-cuối

| Việc | Repo |
|---|---|
| Cài Ollama · T-007 LLM extractor + validator phủ định | V2T |
| `api/app.py` + `DictationResult` · trang Gradio để eval | V2T |
| Port `DictationApi` (mock + http), nút micro, `fromDictation()`, phát lại đoạn audio | AITC *(cần Owner duyệt — V2T không được sửa AITC)* |

### P2 — hướng tới pilot (cả hai repo)

- `voice_dictation` SourceType
- Proxy qua backend AITC kèm auth / audit
- Streaming theo thời gian thực
- Chế độ nghe hội thoại (ambient)

---

## 8. Cần Owner quyết định

| # | Câu hỏi | Đề xuất |
|---|---|---|
| 1 | Bác sĩ duyệt ở đâu? | Trong AITC; Gradio chỉ để dev/eval *(khác ADR 02)* |
| 2 | Thêm `voice_dictation` vào AITC không? (OQ-04) | Có |
| 3 | Phạm vi tiếng Anh? | Thuật ngữ chen trong câu tiếng Việt là chính; đọc hoàn toàn tiếng Anh là tùy chọn |
| 4 | Frontend gọi thẳng V2T hay qua backend AITC? | Gọi thẳng cho prototype, qua backend khi pilot |
