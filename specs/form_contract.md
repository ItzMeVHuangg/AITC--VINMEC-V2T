# Form contract (code: `src/v2t/contract/`)

## Nguồn

`form_catalog.json` = snapshot `FIELD_CATALOG` của AITC (`src/domain/clinical_case.py`, commit + sha256 ghi trong file).
24 trường, 5 nhóm: `symptoms`, `neuro_exam`, `history`, `paraclinical`, `assessment`. Đồng bộ: `scripts/sync_form_catalog.py --aitc ../AITC--VINMEC`.

## Status

| kind | status hợp lệ | Ví dụ lời đọc |
|---|---|---|
| finding | `positive` / `negative` / `not_assessed` / `unknown` | "có tê" / "không rối loạn cơ tròn" / "chưa khám phản xạ" / (không nhắc) |
| text, number | `present` / `not_assessed` / `unknown` | "VAS 6" → 6 |

`unknown` **không bao giờ** được đọc là `negative`.

## Model

- `Transcript{dictation_id, asr_model, segments[{segment_id, start_s, end_s, text, confidence}]}`
- `FieldDraft{name, status, value, evidence[{segment_id, quote}], confidence}` — trường đã ghi phải có evidence.
- `FormDraft{case_id, dictation_id, fields[]}`; `ungrounded_fields(draft, transcript)` → tên trường có quote không khớp.

## Export → AITC (`to_aitc_raw`)

```json
{"case_id": "...", "source": {"source_type": "ai_inferred", "source_id": "<dictation_id>"},
 "fields": {"numbness": {"status": "positive", "value": "...", "source_type": "ai_inferred",
            "source_id": "<dictation_id>", "source_location": "transcript s3", "verification_status": "unverified"},
            "mri_report_text": [{...}]}}
```

Trường `unknown` bị bỏ (AITC tự điền `unknown`). Test `test_export_accepted_by_aitc_normalize` chạy `normalize_case` thật: 0 issue.
Sau khi bác sĩ duyệt: `verification_status=clinician_verified` + `verified_by` (T-009). Nguồn `voice_dictation` riêng = OQ-04.
