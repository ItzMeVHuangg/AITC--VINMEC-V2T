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

## Cách chạy (code: `src/v2t/eval/metrics.py`)

- Trích xuất: `eval/run_extraction_eval.py [--no-llm] [--spoken] [--asr-dir data/asr --asr-model <tag>] --out eval/results/x.json`
  - khớp trường = (name, status); trường multiple khớp lần lượt; value: số khớp tuyệt đối, text token-set ≥ 0,8.
  - `dangerous_negatives` = gold không phải `negative` mà dự đoán `negative` (lỗi invariant 2 cấm) — mục tiêu 0.
  - `--spoken`: đổi transcript gold về dạng lời nói ("lờ bốn lờ năm", "VAS sáu") để thử normalizer khi chưa có audio.
- ASR: `eval/run_asr_benchmark.py --models <m1> <m2>` trên `data/audio/case_XXX__<speaker>__<A|B>.wav`
  → WER/CER, MTER (thuật ngữ lexicon), recall tầng cột sống & số, RTF; lưu transcript vào `data/asr/` cho eval trích xuất.

## Kết quả trên 20 hội thoại giả lập (2026-11-19, transcript gold, ADR 06)

| Trích xuất | Prompt | P | R | F1 | Hallucination | Negative nguy hiểm | Trễ TB |
|---|---|---|---|---|---|---|---|
| rules-only | — | 0,971 | 0,368 | 0,533 | 1 | 0 | 0,01 s |
| gpt-4o-mini | v2 | 0,974 | 0,408 | 0,575 | 3 | 0 | 5,7 s |
| gpt-5.4-mini | v2 | 0,946 | 0,835 | 0,887 | 13 | 1 | 2,8 s |
| gpt-4.1-mini | v3 | 0,960 | 0,801 | 0,874 | 9 | 1 | 7,1 s |
| **gpt-4.1 (mặc định)** | **v3** | **0,976** | **0,915** | **0,945** | **6** | **0** | **4,1 s** |

Sau các lượt này đã thêm validator `NEGATION_OFF_TOPIC` và `NEGATION_VAGUE` (chặn đúng loại "negative nguy hiểm" quan sát được).
Hạn chế: gold do agent viết, chưa có audio thật (ASR chưa đo), LLM không tất định giữa các lần chạy.

## Kết quả cũ — dictation (trước ADR 06, 20 ca đọc bệnh án, rules-only)

| Đầu vào | Kiểu | P | R | F1 | Value acc | Hallucination | Negative nguy hiểm |
|---|---|---|---|---|---|---|---|
| gold transcript | A | 1,00 | 0,993 | 0,996 | 1,00 | 0 | 0 |
| gold transcript | B | 1,00 | 0,839 | 0,912 | 0,974 | 0 | 0 |
| dạng lời nói (`--spoken`) | tất cả | 1,00 | 0,912 | 0,954 | 0,988 | 0 | 0 |

**Hạn chế:** gold và rule do cùng agent viết → lạc quan, chưa có ASR thật, chưa có LLM. 25 trường thiếu đều là
`present → unknown` (trường văn bản tự do ở kiểu B: lý do khám, ghi chú, tiền sử) — phần việc của LLM (T-007).
