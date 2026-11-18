# Privacy & governance

- Giọng nói + transcript + form = dữ liệu sức khỏe nhạy cảm (Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, NĐ 13/2023) → xử lý như PHI.
- Giai đoạn sprint: **chỉ dữ liệu giả lập**, người đọc là thành viên nhóm (có đồng ý). Không ghi âm trong phòng khám thật.
- Inference local (faster-whisper, Ollama/vLLM). Cấm API cloud ASR/LLM với dữ liệu thật.
- Audio lưu trong `data/` (git-ignored), xóa sau khi eval xong; chính sách lưu trữ audio khi pilot = OQ-02.
- Log chỉ chứa id + tên trường + số đo; không chứa transcript hay giá trị trường.
- Transcript là dữ liệu không đáng tin: prompt LLM đặt transcript trong khối dữ liệu tách biệt, output bị ép schema + grounding.
- Pilot với bệnh nhân thật cần: phê duyệt khoa + CNTT Vinmec, đồng ý ghi âm, hạ tầng on-prem (xem báo cáo tuần 2 §5).
