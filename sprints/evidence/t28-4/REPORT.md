# T28-4 — verify độc lập `assumption_changes` + trigger (tester, author≠checker)

Verify theo PREP.md §T28-4 + 1 ca soi thêm team-lead yêu cầu (sổ vết tự bảo vệ tới đâu).

## 1. Migration + schema — đọc trọn `f4b8c1d72e35_...py`

Xác nhận cả 2 DB (`shb` chính + `shb_test`) đều ở đúng rev `f4b8c1d72e35`. Bảng
`assumption_changes` (id/key/old_value/new_value/op/changed_at/db_user/app_source) + trigger
`trg_assumption_changes` AFTER INSERT/UPDATE/DELETE ON `assumptions`, hàm `log_assumption_change()`
KHÔNG bắt exception (đúng khai fail-closed).

## 2. Ca chính — SQL trần trên `shb_test`, KHÔNG set app_source

```sql
UPDATE assumptions SET value='true' WHERE key='tier2_auto_enabled';  -- trước: false
```
→ `assumption_changes` dòng mới: `old_value=false, new_value=true, op=UPDATE, app_source=NULL,
db_user=shb, changed_at=<thật>`. PASS — đúng đủ 4 câu hỏi "đổi gì/lúc nào/từ đâu/qua đường nào".

## 3. Ca đối chứng — đường "app" qua `SET LOCAL app.change_source`

```sql
BEGIN; SET LOCAL app.change_source='PATCH /api/admin/knobs';
UPDATE assumptions SET value='0.72' WHERE key='ltv_max'; COMMIT;
```
→ `app_source='PATCH /api/admin/knobs'` (khác NULL đúng như kỳ vọng — cơ chế phân biệt "qua app"
vs "ngoài luồng" hoạt động đúng cả 2 chiều, không chỉ chiều NULL).

*(Cả 2 giá trị test đã phục hồi về gốc: `tier2_auto_enabled=false`, `ltv_max=0.70` — xác nhận lại
bằng SELECT sau khi verify xong.)*

## 4. app_source NULL — không giả mạo danh tính

`db_user` chỉ là `current_user` PostgreSQL (`shb`, dùng chung cả đội) — comment migration + 2
`COMMENT ON COLUMN` (db_user, app_source) đều NÓI RÕ giới hạn này ("KHÔNG trả lời AI đổi"). Đọc
đúng, không quá lời. PASS.

## 5. Suite test — chạy lại độc lập, không tin số backend-2 báo

```
TEST_DATABASE_URL=postgresql://shb:shb@localhost:5432/shb_test uv run pytest tests/test_assumption_audit_t284.py -v
→ 5/5 PASSED (test_plain_sql_update_leaves_a_trail, test_delete_is_also_recorded,
  test_app_source_is_recorded_when_the_writer_declares_it, test_trail_is_fail_closed_not_best_effort,
  test_real_policy_knobs_are_covered_not_just_a_probe_key)

uv run pytest -q (toàn bộ suite)
→ 840 passed, 16 skipped, 0 failed — KHỚP đúng số backend-2 khai.
```

**`test_trail_is_fail_closed_not_best_effort` — đọc kỹ, đúng đo "cú đổi hỏng THEO", không chỉ
"có raise":** rename `assumption_changes` → thử UPDATE knob (raise, đúng kỳ vọng) → ROLLBACK toàn
transaction → assert khoá `value` VẪN LÀ giá trị CŨ (không phải chỉ assert exception xảy ra). Đây
là phép đo đúng bài fail-closed thật — nếu chỉ bọc `pytest.raises` mà không assert lại giá trị sau
rollback thì có thể lọt qua ca "raise xảy ra nhưng do driver, không phải do rollback thật". PASS.

## 6. Deviation "không endpoint nào đụng assumptions" — xác nhận đúng

`grep -rl assumptions app/api/` → RỖNG. Deviation hợp lý (test cơ chế `SET LOCAL` thay vì test
endpoint không tồn tại) — khớp đúng hiện trạng.

## 7. CA SOI THÊM (yêu cầu riêng team-lead) — sổ vết tự bảo vệ tới đâu?

**Đọc migration: KHÔNG có trigger nào bảo vệ chính bảng `assumption_changes` khỏi UPDATE/DELETE**
— trigger `trg_assumption_changes` chỉ gắn trên bảng `assumptions`, không có trigger tương tự
(hay RULE, hay REVOKE) trên `assumption_changes`.

**Xác nhận bằng GRANT thật:**
```sql
SELECT grantee, privilege_type FROM information_schema.role_table_grants WHERE table_name='assumption_changes';
→ shb: INSERT, SELECT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
```
User `shb` (user DUY NHẤT cả đội dùng) có ĐẦY ĐỦ quyền DELETE/UPDATE/TRUNCATE trên chính sổ vết.

**Bằng chứng THỰC TẾ, không chỉ lý thuyết:** kiểm `assumption_changes` trên DB `shb` (chính, không
phải test) → **0 dòng** — khớp đúng lời khai backend-2 "đã dọn 2 dòng vết thử nghiệm bằng tay", và
**hành động dọn đó KHÔNG để lại dấu vết nào của chính nó** (không có bảng audit-của-audit, không
log ai đã chạy DELETE trên assumption_changes). Đây là bằng chứng SỐNG, không phải suy diễn.

**Đối chiếu với lời hứa hiện khai (`COMMENT ON TABLE assumption_changes`):**
> *"Sổ APPEND-ONLY mọi thay đổi của assumptions... Ghi bằng TRIGGER ở tầng DB nên bắt MỌI đường
> ghi kể cả psql tay. FAIL-CLOSED..."*

**Nhận xét (không phải FAIL — team-lead nói rõ không yêu cầu phải có bảo vệ):** chữ "APPEND-ONLY"
tự nó KHÔNG SAI theo nghĩa hẹp (trigger chỉ tự sinh hành vi INSERT, không tự UPDATE/DELETE) — nhưng
trong ngữ cảnh MỘT SỔ VẾT PHỤC VỤ THANH TRA, cụm "APPEND-ONLY" thường được hiểu ngầm là "không sửa/
xoá được", điều này **KHÔNG ĐÚNG THỰC TẾ** (vừa chứng minh sống ở trên). Đây đúng LỚP LỖI luật
"lời-hứa-chỉ-nói-điều-cơ-chế-kiểm" — nhưng ở CHIỀU NGƯỢC: 2 comment kia (`db_user`, `app_source`)
làm ĐÚNG (chủ động khai giới hạn), còn comment `TABLE` thì CHƯA khai giới hạn "sổ này tự nó không
được bảo vệ khỏi sửa/xoá trực tiếp qua psql — nhãn APPEND-ONLY mô tả cách TRIGGER ghi, không phải
bảo đảm chống giả mạo." Không có dòng disclosure tương đương.

**Kết luận theo đúng yêu cầu "chỉ xác định trạng thái thật, không yêu cầu phải sửa":** trạng thái
thật là **KHÔNG có bảo vệ** (đã đo bằng GRANT + bằng chứng sống 0-dòng-còn-lại), và **lời hứa hiện
tại CHƯA khai đúng giới hạn này** như đã khai cho `db_user`/`app_source`. Quyết định thêm dòng
disclosure vào COMMENT hay để backlog là việc của mày — tao chỉ báo đúng trạng thái đo được.

## Dọn dẹp

`tier2_auto_enabled` + `ltv_max` trên `shb_test` đã phục hồi về giá trị gốc (false / 0.70), xác
nhận lại bằng SELECT. Không đụng gì tới DB `shb` chính (chỉ SELECT/EXPLAIN đọc, không UPDATE).

## VERDICT: PASS (cơ chế) + 1 GHI CHÚ WORDING cho team-lead quyết

Mọi ca PREP đăng ký trước đều PASS bằng đo thật (không tin lời khai): ca chính, ca đối chứng
app_source, app_source NULL không giả mạo danh tính, suite 840/16/0 khớp, fail-closed đo đúng
"giá trị giữ nguyên sau rollback" chứ không chỉ "có raise", deviation hợp lý. Ca soi thêm xác nhận
sổ vết KHÔNG được bảo vệ khỏi sửa/xoá (đúng như team-lead nghi), có bằng chứng sống 0-dòng-còn-lại
trên DB chính, và comment TABLE hiện CHƯA disclose giới hạn này như 2 comment COLUMN kia đã làm.

---

## T28-4b (amendment) — verify độc lập wording fix

**Migration mới `a2f9e4b81c60`** (không sửa file `f4b8c1d72e35` đã áp — đúng kỷ luật tránh drift
file/DB, chỉ chạy lại `COMMENT ON TABLE`).

**Đọc COMMENT sống trên CẢ 2 DB thật, byte-exact (script Python so khớp, không đọc mắt):**
```
shb khớp tuyệt đối với _HONEST trong migration: True
shb_test khớp tuyệt đối: True
alembic_version cả 2 DB: a2f9e4b81c60
```
Comment mới: **KHÔNG còn "APPEND-ONLY" trần** (grep xác nhận 0 lần trong text sống) — thay bằng
"Trigger CHỈ INSERT — append theo CƠ CHẾ GHI" (mô tả đúng cơ chế, không phải bảo đảm) + dòng cảnh
báo tường minh "⚠️ Bảng KHÔNG tự bảo vệ trước UPDATE/DELETE/TRUNCATE... (đo thật: user `shb` xoá
được dòng vết, và thao tác xoá đó không để lại vết nào)" — TRÍCH ĐÚNG bằng chứng sống tao đưa ra ở
finding gốc, không né tránh. Giữ đúng "Sổ KHÔNG trả lời AI đổi" như bản cũ.

**2 chỗ "APPEND-ONLY" còn sót trong file — đọc xác nhận đều là NGỮ CẢNH LỊCH SỬ hợp lệ, không phải
sót sửa:**
- `a2f9e4b81c60...py`: 3 lần trong DOCSTRING giải thích lý do sửa (trích dẫn LẠI câu cũ để đối
  chiếu) + 1 lần trong biến `_OLD` (chỉ dùng ở `downgrade()` — văn bản khôi phục khi rollback, ĐÚNG
  vai trò của nó là giữ nguyên bản cũ).
- `f4b8c1d72e35...py` (file gốc, KHÔNG bị sửa): 1 lần trong docstring (dòng ĐÍNH CHÍNH mới thêm,
  trỏ sang migration mới — đúng kỷ luật "viết thêm vào entry gốc, không xoá lịch sử") + 1 lần trong
  thân `upgrade()` gốc (migration lịch sử, sửa lại sẽ gây drift file-vs-DB-đã-áp — ĐÚNG như
  backend-2 giải thích và migration mới cũng tự nói rõ lý do không sửa file cũ).

Xác nhận chuỗi "replay" đúng bằng ĐỌC 2 file (không cần dựng DB mới, theo đúng gợi ý team-lead):
DB mới chạy `f4b8c1d72e35` trước (set comment CŨ) rồi `a2f9e4b81c60` sau (ghi đè bằng comment MỚI)
→ trạng thái CUỐI luôn đúng bất kể có replay từ đầu hay không, khớp thực tế đã đo trên `shb`/
`shb_test` (2 DB đã tồn tại trước, không phải replay, cùng cho kết quả đúng).

## VERDICT T28-4b: PASS — sẵn sàng commit T28-4 trọn gói (gốc + amendment)
