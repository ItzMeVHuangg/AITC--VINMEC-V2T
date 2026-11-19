# 04. Trích xuất 2 lớp, validator tất định, DictationResult + API

- Ngày: 2026-11-19
- Trạng thái: Proposed (chờ Owner; các điểm đánh dấu ⚠ cần bác sĩ mentor duyệt)

## Bối cảnh

Sprint 01 cần pipeline chạy đầu-cuối trên máy dev (không GPU mạnh, chưa có Ollama, chưa có audio). Form AITC đã lên
53 trường (`ccde95c`, có `red_flags`, `medication_safety`). Invariant 2 ("grounded or silent", `unknown` ≠ `negative`)
phải được đảm bảo **bằng code**, không trông vào LLM.

## Quyết định

1. **Rules trước, LLM cho phần còn lại** (`extract/composite.py`): rule tất định (header mục, số, trigger + cue phủ định)
   thắng LLM khi cùng trường; LLM chỉ được hỏi các trường rules chưa điền, theo **lô nhóm** (4 lô).
2. **Validator tất định sau mọi extractor** (`validate/checks.py`) — không sửa giá trị, chỉ **bỏ** + cảnh báo:
   quote phải nguyên văn; số phải xuất hiện trong quote; `negative` phải có từ phủ định trong quote; `not_assessed`
   phải có "chưa khám/chưa làm…"; segment ASR có confidence thấp → cờ "nghe lại".
3. ⚠ **Một finding được nhắc nhiều lần với status khác nhau → `positive` thắng** (vd. "Hoffmann dương tính, Babinski âm
   tính" → UMN positive) + cảnh báo `MIXED_MENTIONS`. Lý do: không che một dấu hiệu cảnh báo; bác sĩ vẫn duyệt.
4. ⚠ **Ngưỡng `LOW_CONFIDENCE_THRESHOLD=0.6`** = gợi ý giao diện kỹ thuật (exp(avg_logprob)), không phải ngưỡng lâm sàng.
5. Trigger chỉ map **chữ được nói** → trường (không suy "warfarin" → `anticoagulant_use`, "bệnh thận mạn" → `renal_impairment`).
6. **Endpoint LLM bắt buộc local/private** (`assert_local_endpoint`) — host công khai bị từ chối ngay khi khởi tạo.
7. **`V2T_SYNTHETIC_ONLY=true` mặc định**: API/UI từ chối `case_id` không bắt đầu bằng `MOCK_` (invariant 5).
8. **`DictationResult`** (transcript chuẩn hóa + `raw_text`, draft, warnings, trace không PHI) là output của pipeline;
   API `POST /v2t/v1/dictations` (audio), `/dictations/text`, `/exports`, `GET /v2t/v1/catalog`, `/health/ready`.
   Audio tạm bị xóa ngay sau xử lý (mặc định OQ-02).
9. **Export sau duyệt** (`apply_review`): đồng ý → `ai_inferred` + `clinician_verified`; sửa → `clinician_entry` +
   `clinician_verified`; bỏ → loại; chưa quyết → `unverified`. Đã test round-trip với `normalize_case` thật.
10. Gradio giữ vai trò UI dev/eval (ADR 02). Việc bác sĩ duyệt trong AITC (proposal §8 câu 1) **chưa quyết** — API
    đã sẵn để AITC gọi khi Owner chốt.

## Phương án đã cân nhắc

- Chỉ LLM — đơn giản, nhưng không đo được/không đảm bảo được phủ định trên model 3–7B; chậm trên CPU.
- Chỉ rules — tất định, nhưng kiểu B (đọc tự do) thiếu ~16% trường văn bản (eval T-008).
- Validator "sửa" status (vd. hạ `negative` → `unknown` nhưng giữ trường) — bỏ hẳn trường đơn giản và an toàn hơn.

## Hệ quả

- Eval trên 20 ca giả lập (gold transcript): rules-only F1 0,954 (A 0,996 · B 0,912), 0 hallucination,
  0 "negative nguy hiểm". **Lạc quan**: gold và rules cùng một tác giả → cần ghi âm thật (T-003) + mentor duyệt gold.
- LLM extractor đã có code + test (fake client) nhưng **chưa đo** (chưa cài Ollama; máy dev hiện tại MX550 2 GB).
- Cần Owner/mentor chốt điểm 3 và 4; Owner chốt proposal §8 trước khi ghi ADR UI/tích hợp AITC.
