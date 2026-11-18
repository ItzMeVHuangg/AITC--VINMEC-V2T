# Metrics & eval

## Dữ liệu đánh giá (chỉ giả lập)

1. **Kịch bản đọc**: từ 60–80 ca giả lập (kế hoạch tuần 3) → mỗi ca 1 kịch bản dictation + **gold form** (JSON `FormDraft`).
2. **Ghi âm**: các thành viên/tình nguyện viên đọc kịch bản (nhiều giọng, có nhiễu phòng khám, cả kiểu A và B).
   Audio để trong `data/` (git-ignored); chỉ commit kịch bản + gold.
3. Bổ sung ASR: một phần VietMed (nếu license cho phép).

## Chỉ số

| Tầng | Chỉ số |
|---|---|
| ASR | WER, CER (`jiwer`); **MTER** = tỉ lệ lỗi trên từ thuật ngữ trong lexicon; độ chính xác tầng cột sống & số; RTF (thời gian xử lý / độ dài audio) |
| Trích xuất | Field precision / recall / F1; status accuracy; ma trận nhầm `negative`/`unknown`/`not_assessed`; hallucination = trường không có trong gold |
| Grounding | % trường bị `ungrounded_fields` loại (mục tiêu lọt qua = 0) |
| End-to-end | Thời gian đọc + duyệt vs gõ tay cùng kịch bản (baseline 8,5 phút); edit rate khi duyệt; độ trễ từ hết câu → hiện form |

Ngưỡng là **đề xuất kỹ thuật**; ngưỡng an toàn lâm sàng do Owner/mentor chốt.
