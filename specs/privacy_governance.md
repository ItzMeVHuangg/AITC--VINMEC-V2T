# Privacy & governance

- Giọng nói + transcript + form = dữ liệu sức khỏe nhạy cảm (Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, NĐ 13/2023) → xử lý như PHI.
- Giai đoạn sprint: **chỉ dữ liệu giả lập**, người đọc là thành viên nhóm (có đồng ý). Không ghi âm trong phòng khám thật.
- **Ngoại lệ đã duyệt (ADR 05):** giai đoạn dữ liệu giả lập dùng OpenAI API (`V2T_PROVIDER=openai`); code từ chối
  chế độ này nếu `V2T_SYNTHETIC_ONLY` tắt. Không bao giờ dùng với dữ liệu thật.
- Inference local (faster-whisper, Ollama/vLLM) khi `V2T_PROVIDER=local`. Cấm API cloud ASR/LLM với dữ liệu thật — **code chặn**:
  `assert_local_endpoint` từ chối LLM host công khai; API/UI chỉ bind `127.0.0.1` mặc định.
- `V2T_SYNTHETIC_ONLY=true` (mặc định): API/UI từ chối `case_id` không bắt đầu bằng `MOCK_`.
- Audio upload qua API được ghi file tạm và **xóa ngay** sau khi nhận dạng.
- Audio lưu trong `data/` (git-ignored), xóa sau khi eval xong; chính sách lưu trữ audio khi pilot = OQ-02.
- Log chỉ chứa id + tên trường + số đo; không chứa transcript hay giá trị trường.
- Transcript là dữ liệu không đáng tin: prompt LLM đặt transcript trong khối dữ liệu tách biệt, output bị ép schema + grounding.
- Pilot với bệnh nhân thật cần: phê duyệt khoa + CNTT Vinmec, đồng ý ghi âm, hạ tầng on-prem (xem báo cáo tuần 2 §5).
