# S29 — tiêu chí đo TRƯỚC KHI THẤY CODE (tester, pre-register)

Viết ngay sau kickoff, đọc `sprints/plan_sprint_29.md` trọn. Baseline đã biết: BE 840/16/0 (với
`TEST_DATABASE_URL`) · FE 475/475. Verify cuốn chiếu như S28 — task nào DONE route ngay.

---

## T29-1 (backend) — vết xoá conversation: ghi ĐÚNG "ai" (app-level, KHÁC db_user T28-4)

**Điểm khác biệt cố ý với T28-4 (đọc kỹ trước khi chấm, đừng áp nhầm khuôn):** `assumption_changes`
CHỈ được nói "qua đường nào", KHÔNG được nói "ai" (db_user PG dùng chung `shb`). Ở đây NGƯỢC LẠI —
app tầng HTTP biết THẬT danh tính người bấm xoá (JWT/session), nên ĐƯỢC PHÉP ghi "ai" — không phải
lỗi nếu vết này có user_id thật, đừng đi soi "sao lại hứa AI" như đã soi T28-4.

- **Ca chính:** DELETE `/api/conversations/{id}` qua API thật (không SQL trần) bằng user A →
  đọc lại bảng/cột vết → mang ĐÚNG `user_id`=A + `at` (thời điểm) hợp lý (gần thời điểm gọi, không
  lệch múi giờ).
- **Authz KHÔNG đổi:** DELETE ca của người khác vẫn xử đúng như trước T29-1 (404-hide theo D-56,
  không phải 403) — so sánh hành vi TRƯỚC/SAU bằng cùng 1 kịch bản, phải giống hệt ngoại trừ có
  thêm vết.
- **D-67 (1-transaction, audit giữ nguyên khi xoá conv):** xác nhận chưa bị phá — audit rows liên
  quan ca đã xoá vẫn còn nguyên sau DELETE (không cascade xoá audit).
- **Ca đối chứng:** conv KHÔNG tồn tại / đã xoá rồi → DELETE trả đúng lỗi cũ (404/409 tuỳ thiết
  kế cũ), KHÔNG ghi vết rác cho thao tác thất bại.

## T29-2 (backend) — `auth_events` — BEST-EFFORT NGƯỢC D-159, ca thử THEN CHỐT là ca hỏng

**Trọng tâm khác hẳn T28-4:** T28-4 fail-closed (ghi vết hỏng → giao dịch hỏng theo, CỐ Ý). T29-2
CHỌN HƯỚNG NGƯỢC (best-effort — ghi vết hỏng KHÔNG được chặn login). Đây KHÔNG phải mâu thuẫn với
D-159 nếu dispatch giải thích đúng lý do (nút-tiền vs cửa-vào) — nhiệm vụ của tao là soi ĐÚNG
LỰA CHỌN HƯỚNG có được giải thích rõ trong code/docstring hay không, không phải áp cứng "phải
fail-closed vì T28-4 làm vậy".

- **Ca thử THEN CHỐT (quan trọng nhất):** dựng cảnh ghi `auth_events` HỎNG (vd DROP/rename bảng
  trong 1 transaction giống bài `test_trail_is_fail_closed_not_best_effort` T28-4, nhưng đảo kỳ
  vọng) → login/OTP-verify/Google-callback/logout **VẪN THÀNH CÔNG** (khác hẳn T28-4 — ở đây
  KHÔNG được raise/rollback). Nếu login CHẾT theo vết hỏng → FAIL nặng (đảo đúng chủ đích task).
- **Không log OTP/token/secret:** đọc trọn schema + code ghi — cột nào, giá trị nào được ghi;
  xác nhận KHÔNG có cột chứa OTP code/JWT/session token/mật khẩu. Grep giá trị thật trong DB sau
  vài lần login thử để chắc không có chuỗi trông giống secret lọt vào.
- **Phủ đủ 3 đường:** OTP-verify, Google callback (nếu test được — có thể cần mock/skip nếu cần
  OAuth thật, đánh dấu UNVERIFIABLE nếu không dựng được rẻ), logout — mỗi đường đều sinh đúng
  1 dòng `event` tương ứng.
- **Wording:** đọc comment/docstring — có tự nhận "best-effort, có thể mất vài dòng nếu ghi lỗi"
  không, hay lỡ hứa "mọi lần đăng nhập đều có vết" (over-promise nếu best-effort mà hứa chắc).

## T29-3 (backend + frontend nhỏ) — cắt metrics TẠI NGUỒN theo role

**Khác hẳn T28-7 (display-layer, DevTools vẫn thấy) — đây là SERVER-SIDE, field phải THỰC SỰ
KHÔNG CÓ trong JSON, không phải null/rỗng/ẩn.**

- **Ca then chốt (quan trọng nhất, đúng dispatch):** CÙNG 1 conversation, gọi
  `GET /api/conversations/{id}` (hoặc endpoint liên quan) bằng 2 role khác nhau (admin vs customer
  chủ ca) → so **field-set** (key list) của 2 response:
  - Admin: **shape-lock KHÔNG ĐỔI** — đúng field cũ (cost/token/model/tool-rank CÒN, đối chiếu
    với response mẫu đã lưu ở PERF-BASELINE/T28 nếu còn giữ).
  - Customer: response **KHÔNG CÓ KHOÁ** cost/token/model/tool-rank nào (kiểm bằng
    `'cost' in obj` / `Object.keys()`, không phải `obj.cost == null` — null vẫn còn khoá, khác
    hẳn "field không tồn tại").
- **FE không đổi hành vi:** đọc diff FE — nếu có đổi, hỏi lại vì dispatch nói "FE không đổi hành
  vi, cờ D-161 giữ làm phòng thủ 2 lớp" (2 lớp = BE cắt tại nguồn + FE vẫn còn cờ ẩn hiển thị,
  không phải 1 trong 2 rồi bỏ cái kia).
- **Test D-149 shape-lock cũ (admin) phải pass nguyên vẹn** — không hồi quy do refactor phục vụ
  T29-3.
- Đo bằng gọi API THẬT (curl/script), không chỉ tin test — cùng kỷ luật mọi sprint trước.

---

## Kỷ luật đo chung (không đổi)
- 127.0.0.1, D-141b cửa sổ server-yên nếu cần đo lại perf liên quan.
- Không tin lời khai số liệu — tự chạy `pytest`/`npm test`/curl lại.
- Đối chứng dương cho mọi kết luận phủ định (0 vết / 0 field / không lỗi).
- author≠checker: chỉ đọc code, không sửa code sản phẩm.
