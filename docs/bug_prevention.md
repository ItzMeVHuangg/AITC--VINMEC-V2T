# Bug prevention

## Checklist trước khi code
- Đọc task detail + spec liên quan; adapter mới implement đúng port.
- Không log transcript/giá trị trường.

## Checklist sau khi code
- `pytest -q` + `ruff check src/ tests/` pass; specs khớp code.

## Sổ bug
| ID | Ngày | Mô tả | Nguyên nhân | Phòng tránh |
|---|---|---|---|---|
| B-001 | 2026-11-19 | Giá trị finding bị cắt ở trigger kế tiếp ("tê bì hai chân" → value rỗng) | value tính tới trigger sau thay vì hết mệnh đề | value = hết mệnh đề; phạm vi cue tách riêng |
| B-002 | 2026-11-19 | "50 year old" bị nhận là thời gian triệu chứng | regex thời lượng không loại "old" | lookahead `(?![ -]old)` + test |
| B-003 | 2026-11-19 | Hotwords ASR chỉ gồm 80 mục giải phẫu đầu file | lấy theo thứ tự file | ưu tiên viết tắt/tên riêng (dễ nghe sai) + test |
| B-004 | 2026-11-19 | So khớp value lệch vì dấu câu ("5/5," ≠ "5/5") | token_set_ratio trên text thô | chuẩn hóa bỏ dấu câu trước khi so |
| B-005 | 2026-11-19 | Web: dấu đóng ngoặc trích dẫn hiện sau mốc thời gian | `::after` gắn lên div chứa cả mốc thời gian | trích dẫn trong span riêng |
