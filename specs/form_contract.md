# Form contract (code: `src/v2t/contract/`)

## Nguồn

`form_catalog.json` = snapshot `FIELD_CATALOG` của AITC (`src/domain/clinical_case.py`, commit + sha256 ghi trong file).
**53 trường** (AITC `ccde95c`, sync 2026-11-19), 7 nhóm: `symptoms`, `neuro_exam`, `history`, `paraclinical`, `assessment`,
`red_flags` (22), `medication_safety` (7). Đồng bộ: `scripts/sync_form_catalog.py --aitc ../AITC--VINMEC`.

## Status

| kind | status hợp lệ | Ví dụ lời đọc |
|---|---|---|
| finding | `positive` / `negative` / `not_assessed` / `unknown` | "có tê" / "không rối loạn cơ tròn" / "chưa khám phản xạ" / (không nhắc) |
| text, number | `present` / `not_assessed` / `unknown` | "VAS 6" → 6 |

`unknown` **không bao giờ** được đọc là `negative`.

## Model

- `Transcript{dictation_id, asr_model, segments[{segment_id, start_s, end_s, text, confidence, raw_text}]}`
  (`raw_text` = output ASR trước chuẩn hóa, chỉ có khi normalizer đã đổi segment)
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
Nguồn `voice_dictation` riêng = OQ-04.

## DictationResult (output pipeline / API, `contract/result.py`)

`{dictation_id, case_id, asr_model, transcript, draft, warnings[{code, field, segment_id, detail}], trace{durations_ms,
extractor, prompt_version, normalizer_changes, audio_duration_s}}` — warnings/trace **không chứa PHI**.
Mã cảnh báo: `UNGROUNDED_FIELD_DROPPED`, `VALUE_NOT_IN_EVIDENCE`, `NEGATION_NOT_IN_EVIDENCE`, `NOT_ASSESSED_NOT_IN_EVIDENCE`,
`LOW_ASR_CONFIDENCE`, `MIXED_MENTIONS`, `INVALID_EXTRACTION`, `LLM_UNAVAILABLE`, `EMPTY_TRANSCRIPT`.

## Sau khi bác sĩ duyệt (`apply_review(draft, Review{verified_by, decisions[{index, action, status?, value?}]})`)

| Quyết định | Export |
|---|---|
| accept | `source_type=ai_inferred`, `verification_status=clinician_verified`, `verified_by` |
| edit | giá trị/status bác sĩ sửa, `source_type=clinician_entry`, `clinician_verified`, `verified_by` |
| reject | bỏ khỏi export |
| (không quyết) | `unverified` — không bao giờ tự xác nhận (invariant 1) |

Test `test_reviewed_export_accepted_by_aitc`: `normalize_case` thật nhận, 0 issue, đúng các trường `clinician_verified`.
