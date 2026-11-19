# T-004 — ASR adapter + benchmark

- Sprint: 01 · Trạng thái: [~]
- Đọc trước: `specs/pipeline.md` §2, `specs/metrics.md`
- Clinical review: không

## Mục tiêu
Chọn model ASR theo WER/CER/MTER/RTF trên audio giả lập.

## Kết quả (2026-11-19)
- `src/v2t/asr/faster_whisper.py`: nạp lười, `language=vi`, hotwords (viết tắt/tên riêng trước) + initial_prompt từ lexicon, confidence, `close()` giải phóng VRAM. Test bằng engine giả.
- `eval/run_asr_benchmark.py`: WER/CER, MTER, recall tầng cột sống + số, RTF; lưu transcript `data/asr/` cho eval trích xuất.
- **Chưa đo**: chưa có audio (T-003); máy dev hiện tại MX550 2 GB, chưa cài `requirements-asr.txt`.
- Việc tiếp: cài `requirements-asr.txt`, convert PhoWhisper sang CT2 (lệnh trong docstring), chạy `--models large-v3-turbo models/phowhisper-medium-ct2`, ghi kết quả + ADR chốt model.
