# T29-4b + T29-4c (GỘP) — verify độc lập trạng thái hiện tại (tester)

Chấm gộp theo yêu cầu team-lead: T29-4c (bước 1+2) đã hoàn tất TRƯỚC khi tao nộp T29-4b, nên
chấm trên TRẠNG THÁI HIỆN TẠI của repo, không chấm T29-4b tách rời khỏi thay đổi của T29-4c.

## 0. Sự cố nền trong quá trình verify (khai trước khi trình kết quả)

Lần chạy full-suite+ruff đầu tiên (task nền `bofjubx6w`, trước khi T29-4c chạy) trả
`exit_code=1` do **2 tiến trình `pytest -q` chạy CHỒNG LẤN** cùng nhắm `shb_test` (soát bằng
`ps aux`, không kill tuỳ tiện, đợi cả hai tự thoát bằng `Monitor`). Chạy lại 1 lần sạch, không
chồng lấn → khớp đúng con số kỳ vọng (896/16/0, ruff sạch). Đây LÀ trạng thái T29-4b lúc đó.

## 1. Chạy scanner độc lập (trạng thái SAU T29-4c)

```
uv run --project backend python scripts/scan_lab_context_drift.py
```
Kết quả: đúng **4 mục lệch còn lại**, TẤT CẢ là `SKILL.md::<role>` (credit/legal/operations/
products) — brand-sweep D-61 (allowlist đã duyệt). **`SCHEMAS::operations` giờ KHỚP (4 tool)**
— không còn lệch `ops_my_applications` như trước T29-4c. `SCHEMAS` cả 4 role: KHỚP.
`SCHEMAS_RETRIEVAL`: KHỚP. LAB `tools/server.py::SCHEMAS` đọc được **15 tool** — khớp đúng số
team-lead nêu.

## 2. Đọc allowlist theo tiêu chí "lọt-context"

`_ALLOWED_SKILL_COMMENTS`/`_BRAND_LAB`/`_BRAND_VO` chỉ phủ đúng phạm vi D-61 brand-sweep đã
duyệt. `_SCHEMA_WAIVER: set[str] = set()` — RỖNG, đúng như D-172 mô tả ("XOÁ waiver" bằng cách
DỌN drift, không phải nới sổ). Không có field lọt-context nào bị allowlist ngoài phạm vi.

## 3. Xác nhận 2 test gieo-drift-giả đánh đúng hàm thật

`test_lock_actually_catches_a_seeded_skill_drift`/`_schema_drift` gọi trực tiếp `_skill_drift()`
/`_schema_context_drift()` — ĐÚNG hàm mà test khoá thật cũng gọi, không phải test-riêng tách
biệt. Gieo giả (đổi mô tả/thêm tham số/tool-vắng-LAB/comment lạ) → drift đúng field; gieo
`readOnlyHint` → KHÔNG drift (đúng tiêu chí non-context).

## 4. Sabotage-and-restore trên bản roles (được team-lead cho phép riêng cho bài kiểm khoá)

Target: `roles/credit/SKILL.md`. Backup md5 `d25310c7c234c8ce88e19e48bf1c3354` → sabotage (append
1 dòng comment lạ) → CHỈ case `credit` đỏ (3 role khác vẫn xanh, đúng diff line = dòng vừa
thêm) → restore → md5 khớp lại nguyên văn, `git diff --stat` rỗng → chạy lại toàn file khoá:
**14/14 xanh**.

## 5. T29-4c — 2 ca thêm theo yêu cầu team-lead

**(a) Scanner xác nhận SCHEMAS đọc được 15 tool có `ops_my_applications`:** đã xác nhận ở §1
(scanner tự in "LAB tools/server.py::SCHEMAS đọc được 15 tool", `operations KHỚP (4 tool)`).
Grep trực tiếp xác nhận `ops_my_applications` có mặt cả 2 phía:
`grep -n "ops_my_applications" .../tools/server.py` → 3 dòng (import, ANNOTATIONS, SCHEMAS);
tương ứng bên `roles/operations/functions.py` cũng có đủ.

**(b) Đối chiếu mô tả tool LAB vs roles NGUYÊN VĂN:** đọc trực tiếp cả 2 khối SCHEMAS entry
`ops_my_applications` (LAB `tools/server.py:188-192`, roles `functions.py` khối tương ứng) —
**KHỚP TỪNG CHỮ**, cả `mô tả` lẫn `params.owner_id` (type/default/desc) — không có chỗ nào bị
diễn giải lại lần hai. (Lưu ý phụ, không chặn: comment nội bộ dòng ~304 của
`roles/operations/functions.py` — *"LAB chưa có, KHÔNG phải re-sync"* — giờ đã STALE vì LAB đã
có; đây là comment nội bộ không lọt-context nên không phải lỗi khoá, nhưng nên dọn câu chữ cho
khỏi gây hiểu lầm về sau — nêu cho architect, không phải blocker.)

**Bước-1 (0/22 ca chạm luồng khách) — spot-check rẻ bằng grep, không chỉ tin số:**
```
grep -c "ops_my_applications" keys/operations-test-locked-de.json  → 0  (7 ca)
grep -c "ops_my_applications" keys/operations-train-de.json        → 0  (15 ca)
```
Khớp đúng "0/22". Kiểm thêm 7/7 ca khoá (`OP-L01..07`) đều có sẵn `application_id`/mã `APP0x`
trong payload — khớp đúng nhận định D-172 "đã bỏ qua đúng tiền đề khiến tool này tồn tại".
→ Số liệu D-172 xác nhận đúng bằng đo trực tiếp, không chỉ tin lời khai.

## 6. Full suite + ruff — trạng thái HIỆN TẠI (sau T29-4c)

Test khoá riêng: `pytest tests/test_lab_sync_lock_legal_retrieval.py -v` → **14/14 PASSED**,
bao gồm `test_schemas_context_identical_lab[operations]` giờ pass THẬT (không còn nhờ waiver).

Full suite chạy **3 lần liên tiếp** (đúng luật 3-run cho phần nhạy):
- Lần 1: **3 FAILED** (`test_auth_events_t292.py::test_failed_login_leaves_no_event`,
  `test_legal_datalayer_t71.py::test_assessments_seeded_empty`,
  `test_signup_intake_t91.py::test_form_submit_happy_creates_c9xx_and_links`) — 893 passed, 16
  skipped.
- Điều tra: không có tiến trình pytest/ruff nào chạy chồng lấn lúc này (`ps aux` sạch). Chạy
  riêng 3 test đó → **PASSED cả 3 ngay lập tức**, không sửa gì. Cả 3 file đều KHÔNG liên quan
  scope T29-4b/4c (chỉ đụng `roles/**` + LAB + file khoá sync) — nghi ngờ ô nhiễm state DB dùng
  chung giữa test khi chạy full suite (flaky pre-existing, không phải regression từ thay đổi
  đang chấm).
- Lần 2: **896 passed, 16 skipped, 0 failed.**
- Lần 3: **896 passed, 16 skipped, 0 failed.**
→ 2/3 lần sạch tuyệt đối, lần fail có nguyên nhân không liên quan tới thay đổi đang chấm (pass
ngay khi chạy đơn lẻ). **Không chặn gate T29-4b/4c** vì lỗi không nằm trong phạm vi thay đổi,
nhưng CẦN báo architect/backend như một flaky-test pre-existing cần điều tra riêng (ô nhiễm
state DB thi giữa các test suite chạy chung `shb_test`) — ghi vào sổ theo dõi, không phải waiver
của T29-4b/4c.

`ruff check .` → **All checks passed!**

## VERDICT: PASS (T29-4b + T29-4c gộp)

Tất cả checklist team-lead giao đều pass, gồm 2 ca thêm của 4c. Không có UNVERIFIABLE. Không có
deviation ngoài DECISIONS đã ghi (D-171, D-172). **1 phát hiện phụ không chặn** cần architect
lưu ý riêng: flaky pre-existing ở 3 test không liên quan (test-pollution nghi do state DB chung,
xem §6) — đề nghị mở theo dõi riêng, KHÔNG gộp vào waiver của D-171/D-172.

Sẵn sàng để architect gate T29-4b+T29-4c thành 1 commit.
