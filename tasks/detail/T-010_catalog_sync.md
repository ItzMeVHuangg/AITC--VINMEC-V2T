# T-010 — Sync form 53 trường

- Sprint: 01 · Trạng thái: [x]
- Đọc trước: `adrs/03_independent_repo_shared_contract.md`
- Clinical review: không

## Mục tiêu
Snapshot form khớp AITC hiện tại và test báo lỗi khi cũ.

## Kết quả (2026-11-19)
- `form_catalog.json` sync từ AITC `ccde95c` (53 trường).
- `test_snapshot_matches_current_aitc_catalog`: so sha256 với `clinical_case.py` của AITC (skip nếu không có repo).
