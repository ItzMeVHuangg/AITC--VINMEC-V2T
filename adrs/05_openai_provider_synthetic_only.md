# 05. Dùng OpenAI API (ASR + LLM) cho giai đoạn dữ liệu giả lập

- Ngày: 2026-11-19
- Trạng thái: Accepted (quyết định Owner 2026-11-19: "chưa cần pretrained model local và đảm bảo chất lượng, dùng hoàn toàn OpenAI API, cần web đảm bảo luồng đúng")

## Bối cảnh

Máy dev không đủ GPU (MX550 2 GB), chưa có Ollama; ưu tiên hiện tại là **luồng sản phẩm chạy đúng đầu-cuối trên web**,
chưa phải chất lượng/chi phí model. Invariant 3 cấm gửi audio/transcript lên cloud **trừ dữ liệu 100% giả lập và Owner duyệt**.

## Quyết định

1. `V2T_PROVIDER=openai` (mặc định): ASR = OpenAI `whisper-1` (`verbose_json`, segment + timestamp + avg_logprob),
   trích xuất = OpenAI chat (`gpt-4o-mini`, JSON schema strict, 1 lần gọi). `EXTRACTOR_MODE=llm` mặc định.
2. **Khóa cứng**: `provider=openai` bị từ chối khi khởi động nếu `V2T_SYNTHETIC_ONLY` không bật; API/web chỉ nhận `case_id`
   bắt đầu bằng `MOCK_`; web hiện banner "chế độ cloud — chỉ dữ liệu giả lập".
3. Không lưu audio phía server (file tạm xóa ngay); audio để nghe lại chỉ nằm trong trình duyệt (object URL).
4. Validator tất định (ADR 04) **vẫn chạy** sau LLM; chuẩn hóa transcript (code, không phải model) vẫn chạy trước LLM.
5. Web app (`src/v2t/web/static`) phục vụ bởi FastAPI tại `/` — luồng: ca khám → ghi âm/tải file/dán văn bản →
   điền form → duyệt từng trường (Đồng ý/Sửa/Bỏ, không có "đồng ý tất cả") → xuất JSON AITC + so thời gian với 8,5 phút.
6. `V2T_PROVIDER=local` (faster-whisper + Ollama) giữ nguyên để quay lại khi có dữ liệu thật / GPU.

## Phương án đã cân nhắc

- Giữ local: đúng invariant cho dữ liệu thật nhưng không chạy được trên máy hiện tại.
- OpenAI SDK chính thức: thêm phụ thuộc; dùng `httpx` trực tiếp đủ cho 2 endpoint và dễ mock trong test.

## Hệ quả

- **Không bao giờ** dùng chế độ này với dữ liệu/giọng nói bệnh nhân thật. Trước pilot phải quay về `local` (hoặc
  hạ tầng được Vinmec phê duyệt) — ghi ADR mới khi đó.
- Chi phí API theo lượt dùng; key để trong `.env` (git-ignored).
- Chưa đo chất lượng (đúng yêu cầu Owner); eval (`eval/run_extraction_eval.py`) chạy được với provider này khi có key.
