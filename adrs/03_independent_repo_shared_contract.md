# 03. Repo độc lập, chia sẻ contract qua snapshot

- Ngày: 2026-11-16
- Trạng thái: Accepted

## Bối cảnh
V2T và AITC sẽ nối sau này nhưng hiện là 2 project riêng; cả hai dùng package `src` → không import chéo được.

## Quyết định
- Form = snapshot JSON `src/v2t/contract/form_catalog.json`, sinh bởi `scripts/sync_form_catalog.py` từ `FIELD_CATALOG` của AITC (ghi commit + sha256).
- V2T xuất đúng raw input của `normalize_case()` AITC (`to_aitc_raw`). Test round-trip chạy AITC qua subprocess.
- Cấu trúc thư mục theo mẫu AITC/P-107 (agent workspace + whitelist `.gitignore`).

## Hệ quả
AITC đổi catalog → chạy lại sync; test round-trip phát hiện lệch. Không sửa repo AITC từ V2T.
