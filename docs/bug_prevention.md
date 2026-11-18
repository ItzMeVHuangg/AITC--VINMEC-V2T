# Bug prevention

## Checklist trước khi code
- Đọc task detail + spec liên quan; adapter mới implement đúng port.
- Không log transcript/giá trị trường.

## Checklist sau khi code
- `pytest -q` + `ruff check src/ tests/` pass; specs khớp code.

## Sổ bug
| ID | Ngày | Mô tả | Nguyên nhân | Phòng tránh |
|---|---|---|---|---|
