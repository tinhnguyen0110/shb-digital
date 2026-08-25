# T29-4b — verify độc lập: khoá sync LAB↔roles mở rộng phủ SCHEMAS + SKILL.md (tester)

Claim (backend-2, báo DONE 10:04, route bởi team-lead sau khi phát hiện lỗi điều phối chưa
route): khoá sync mở rộng phủ SCHEMAS + SKILL.md, tiêu chí allowlist "lọt-context" ghi đầu
allowlist; quét ra 6 lệch → dọn 2 (SCHEMAS::credit sync LAB) + allowlist 4 (brand D-61) +
waiver 1 (`ops_my_applications`, T29-4c sẽ đóng); scanner chỉ in không fail; 2 test gieo-drift-
giả đòi đỏ được và KHÔNG đỏ với `readOnlyHint`; `test_schema_waiver_is_still_really_deviating`
tự đòi xoá waiver khi hết lệch.

## 0. Sự cố nền trong quá trình verify (khai trước khi trình kết quả)

Lần chạy full-suite+ruff đầu (task nền `bofjubx6w`) trả `exit_code=1`, output dừng ~47%. Soát
`ps aux` phát hiện **2 tiến trình `pytest -q` chạy CHỒNG LẤN** cùng nhắm `shb_test` (khởi động
~10:15 và ~10:16 — không phải do lần chạy nền này một mình gây ra, nhiều khả năng do phiên
trước đó restart mà tao chưa dọn). Không kill tuỳ tiện (chưa rõ chủ), đợi cả hai tự thoát bằng
`Monitor` (không polling tay), rồi chạy lại **một lần sạch, không chồng lấn** — kết quả khớp
NGUYÊN VĂN con số kỳ vọng (896/16/0, ruff sạch — xem §5). Kết luận: lần fail trước là **nhiễu
môi trường (DB contention)**, không phải regression thật — đúng thứ tự nghi CLAUDE.md §6b (môi
trường/check trước, code sau), đóng án bằng 1 lần chạy sạch, không dispatch fix nhầm chỗ.

## 1. Chạy scanner độc lập

```
uv run --project backend python scripts/scan_lab_context_drift.py
```
Kết quả: đúng **4 mục lệch**, tất cả đều là `SKILL.md::<role>` (credit/legal/operations/
products), mỗi mục là diff D-61 (brand "SHB"→"BANK Digital" + 2-3 dòng comment HTML). `SCHEMAS`
cho cả 4 role: KHỚP. `SCHEMAS_RETRIEVAL`: KHỚP. → khớp đúng mô tả "6 lệch gốc, đã dọn 2
(SCHEMAS::credit), còn lại 4 nằm trong allowlist đã duyệt". Không có lệch NGOÀI 4 mục này.

## 2. Đọc allowlist theo tiêu chí "lọt-context"

Đọc `_ALLOWED_SKILL_COMMENTS` (3 chuỗi comment HTML cố định, đích danh D-61/T12-4/D-65a),
`_BRAND_LAB`/`_BRAND_VO` (thay brand đích danh nguyên văn "ngân hàng SHB"→"ngân hàng BANK
Digital"), `_SCHEMA_WAIVER: set[str] = set()` (RỖNG — comment trong code nói rõ "Set rỗng ở
đây là CÓ Ý", waiver `ops_my_applications` đã đóng bằng cách SỬA drift chứ không mở rộng sổ
waiver). Đối chiếu với 4 mục scanner tìm thấy ở §1: cả 4 đều rơi đúng vào phạm vi brand-sweep +
comment đã duyệt, không có field nào khác (mô tả tool, tên/desc/default tham số) bị allowlist
ngầm. **Không tìm thấy mục nào lọt-context mà bị allowlist ngoài phạm vi đã duyệt → không FAIL
ở bước này.**

## 3. Xác nhận 2 test gieo-drift-giả đánh đúng hàm thật

Đọc `test_lock_actually_catches_a_seeded_skill_drift` và
`test_lock_actually_catches_a_seeded_schema_drift` trong
`backend/tests/test_lab_sync_lock_legal_retrieval.py` — cả hai gọi trực tiếp `_skill_drift()` /
`_schema_context_drift()`, ĐÚNG hàm mà các test khoá thật (`test_skill_md_identical_lab_
except_approved_brand_sweep`, `test_schemas_context_identical_lab`) cũng gọi — không phải một
bản test-riêng-của-nó tách biệt logic. Gieo giả (đổi mô tả / thêm tham số / tool-vắng-LAB /
comment lạ) → hàm trả drift đúng field bị đổi; gieo thay đổi CHỈ ở `readOnlyHint` → hàm KHÔNG
báo drift (đúng tiêu chí non-context). Khoá không phải placeholder.

## 4. Sabotage-and-restore trên bản roles (được team-lead cho phép riêng cho bài kiểm khoá này)

Target: `roles/credit/SKILL.md`.
- Backup: `cp roles/credit/SKILL.md /tmp/credit_skill_backup.md` — md5 gốc `d25310c7c234c8ce88
  e19e48bf1c3354`.
- Sabotage: append 1 dòng comment lạ vào cuối file.
- Chạy `test_skill_md_identical_lab_except_approved_brand_sweep` (parametrize ×4 role) → CHỈ
  case `credit` đỏ, đúng diff line = dòng vừa thêm; 3 role còn lại (legal/operations/products)
  vẫn xanh — chứng minh khoá phân biệt đúng file, không đỏ hàng loạt giả.
- Restore: `cp /tmp/credit_skill_backup.md roles/credit/SKILL.md` → md5 khớp lại
  `d25310c7c234c8ce88e19e48bf1c3354`; `git diff --stat roles/credit/SKILL.md` rỗng.
- Chạy lại `backend/tests/test_lab_sync_lock_legal_retrieval.py` toàn file → 14/14 xanh.

## 5. Full suite + ruff — lần chạy sạch, cuối cùng, không chồng lấn

```
TEST_DATABASE_URL="postgresql://shb:shb@localhost:5432/shb_test" uv run pytest -q
→ 896 passed, 16 skipped, 149 warnings in 89.49s

uv run ruff check .
→ All checks passed!
```
Khớp đúng con số kỳ vọng đã xác nhận độc lập một lần trước đó (T29-3c re-verify, cùng phiên
này) — không có regression giấu trong T29-4b.

## VERDICT: PASS

4/4 hạng mục checklist team-lead giao đều pass:
1. Scanner độc lập → đúng bản đồ 4 mục còn lại (6 gốc − 2 đã dọn).
2. Allowlist đọc theo tiêu chí lọt-context → không có mục lọt-context nào bị allowlist sai.
3. 2 test gieo-drift-giả đánh đúng hàm production thật (`_skill_drift`/`_schema_context_drift`),
   không tự-xác-nhận, phân biệt đúng non-context (`readOnlyHint`).
4. Sabotage-and-restore (được phép, khai đủ) trên `roles/credit/SKILL.md` → khoá đỏ ĐÚNG file
   bị sabotage, xanh lại byte-hệt sau restore (md5 + git diff xác nhận).

Không có UNVERIFIABLE. Không có deviation ngoài các mục đã ghi DECISIONS (D-61 brand sweep,
waiver rỗng `ops_my_applications` chờ T29-4c). Sẵn sàng để architect gate commit riêng.
