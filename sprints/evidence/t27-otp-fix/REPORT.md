# Lô OTP-fix — verify độc lập (tester, author≠checker)

Mốc dừng-ghi backend-2 báo: `03:51`. Tự soát trước khi làm (không tin lời khai):

## 0. Tự soát server + env (không tin lời khai backend-2)

```
ss -ltnp | grep :8888  → đúng 1 dòng listen (pid=222065 + pid=219754, parent+worker --reload, bình thường)
curl /api/health → {"ok":true}
curl /api/ready  → ready:true, 4/4 (database/migration/providers/roles đều ok)
tr '\0' '\n' < /proc/<pid>/environ | grep FIXED_OTP  → CÓ ở CẢ 2 pid:
  FIXED_OTP_ACCOUNTS=tester@example.test=111111,khach-demo@example.test=222222,admin-demo@example.test=333333
```
Xác nhận độc lập qua `/proc` thật (không đọc env shell của tao, không tin lời khai) — đúng cách
mà chính comment code `check_fixed_otp_env` cảnh báo phải làm.

## 1. T27-2 + T27-3 chính thức trên bundle `bbc0c04a` — CHỐT

Đã verify đầy đủ ở `sprints/evidence/t27-2/REPORT.md` (network thật 3 lần lặp, 5 test guard re-map
đúng ý định, 445/445 test, edge case surface thiếu/lạ đo thật). Bổ sung DUY NHẤT còn thiếu — nhánh
`OtpLogin` bên trong WIDGET (giờ đo được vì OTP sống) — xem §2 dưới, verify bằng CHÍNH widget thật,
không phải app chính.

## 2. Login demo trọn flow — CẢ 2 mặt, real network, real OTP code

**Mặt widget nhúng** (`tài khoản tester@example.test=111111`, dùng account KHÁC admin-demo để dành
budget rate-limit cho ca 429 ở §4): logout thật (`POST /api/auth/logout` → 200) → mount widget mới
→ xác nhận đúng trạng thái `OtpLogin` (`embed-login` + `embed-email` có mặt) → gõ email, bấm gửi
mã (`embed-send-code`) → chuyển bước nhập mã (`embed-code` xuất hiện) → gõ `111111`, bấm "Xác nhận"
→ **vào thẳng khung chat, hiện đúng `tester@example.test`** (`embed-messages` có mặt,
`embed-login` biến mất). Toàn bộ qua network thật, server thật.

**Mặt app chính** (`khach-demo@example.test=222222`): logout thật → landing page → bấm "Đăng nhập"
→ form OTP hiện `input[name="otp_email"]` → gõ email, submit → "Đã gửi mã tới
khach-demo@example.test." → gõ `222222`, submit → `GET /api/me` xác nhận
`{"username":"khach-demo@example.test","role":"customer",...}`, form login biến mất. **Trọn flow
qua UI thật, không mock, không gọi thẳng API bỏ qua UI.**

## 3. Hint 2 nhánh — cả 2 verify bằng gọi THẬT

- **env-CÓ** (trạng thái server hiện tại): `curl -X POST /api/auth/otp/request
  {"email":"random-not-fixed-user@example.com"}` (email KHÔNG nằm trong FIXED_OTP_ACCOUNTS, kênh
  SMTP dev không khả dụng → 503 `otp_channel_unavailable`) → `hint` = **"Dùng đăng nhập Google,
  hoặc tài khoản demo (@example.test) nếu bạn là tester."** — ĐÚNG câu cũ, không đổi. PASS.
- **env-rỗng**: KHÔNG restart server thật (server đang sống, đúng lời nhắc của mày — "đừng giết
  env chỉ để đo 1 câu chữ"). Thay vào đó: gọi hàm `_otp_unavailable_hint()` TRỰC TIẾP qua 1 tiến
  trình Python độc lập, MỘT LẦN, không đụng server: `env -u FIXED_OTP_ACCOUNTS uv run python -c
  "from app.auth.router import _otp_unavailable_hint; from app import config;
  config.FIXED_OTP_ACCOUNTS={}; print(_otp_unavailable_hint())"` → **"Dùng đăng nhập Google. (Tài
  khoản demo @example.test hiện KHÔNG khả dụng trên máy chủ này.)"** — đúng câu mới. PASS. Cách
  này rẻ + KHÔNG side-effect (tiến trình riêng, chết ngay sau lệnh, server thật không hề biết).

## 4. `demo_preflight.py` — đếm mục thật + ca 429 THẬT

**Ca lành (trước khi ép):** chạy `uv run --directory backend python ../scripts/demo_preflight.py`
→ **7/7 PASS máy-kiểm + 6 MANUAL = 13 mục** (đúng số mày báo "7/7 + mục OTP mới" — mục mới "OTP
tài khoản ghim" CÓ MẶT và PASS ở dòng `admin-demo@example.test xin mã được (200)`). `EXIT=0`.
Xác nhận hàm `check_fixed_otp_env` ĐÃ được nối vào `main()` (không phải hàm-viết-mà-quên-nối như
lo ngại — đếm được đủ 13 dòng kết quả, không chỉ đọc chữ PASS).

**Ca 429 THẬT (không giả lập):** đếm `_MAX_ISSUE_PER_WINDOW=5` trong `otp.py`, bắn thêm request
thật `POST /otp/request {"email":"admin-demo@example.test"}` liên tiếp qua curl tới khi tự nhiên
ra 429 (không cần script riêng — dùng đúng request thật server xử lý) → đạt 429 ở lần gọi kế tiếp
sau vài lần 200 (khớp cửa sổ 5 lần/15 phút, có thể cộng dồn với vài lần gọi trước đó trong ngày
của backend-2/FE lúc tự verify OTP-fix — không phải bug, chỉ là ngân sách chung 15 phút).

Chạy lại preflight NGAY SAU KHI 429 thật đã xảy ra: mục **"OTP tài khoản ghim" chuyển đúng thành
`👁 MANUAL`, text "429 rate-limit — tài khoản SỐNG nhưng đang bị giới hạn"**, fix hint đúng ("đợi
hết 15 phút; đừng thử lại liên tục"). Máy-kiểm giảm còn 6/6 PASS (đúng — 1 mục chuyển nhóm),
**`EXIT=0`** — xác nhận **MANUAL không đỏ oan**, đúng luật A4 team-lead yêu cầu kiểm.

**Tác dụng phụ đã biết, KHÔNG cần sửa:** `admin-demo@example.test` giờ đang bị rate-limit thật,
tự hết sau ~15 phút kể từ lần 429 (không có API reset ngoài — `reset_rate_limits()` trong code chỉ
dành cho test, không expose qua HTTP). Nếu cần đăng nhập admin-demo TRƯỚC 15 phút nữa: dùng
`tester@example.test`/`khach-demo@example.test` (còn nguyên) hoặc đợi.

## 5. Ca rác

`SELECT count(*) FROM conversations WHERE title ILIKE '%Ca nhúng%' OR ...` → **64** (tăng từ 61 do
2 ca test T27-3 tao tạo (`951d55bd-…` + 1 ca reuse cũ) + T27-2 network test không tạo conv nào
mới thực sự vì đa số bị chặn CORS trước khi gọi createConversation — chỉ +2-3 hợp lý). Đúng
MANUAL, không FAIL, đúng thiết kế.

## VERDICT: PASS toàn bộ lô

- T27-2 + T27-3: PASS đầy đủ (bundle bbc0c04a, kể cả nhánh OtpLogin trong widget giờ đo được).
- Login demo 2 mặt (widget + app chính), OTP thật, code thật, network thật: PASS.
- Hint 2 nhánh (env-có/env-rỗng): cả 2 verify bằng gọi thật, PASS, cách đo env-rỗng KHÔNG đụng
  server sống (một-lần-gọi cô lập, đúng gợi ý của mày).
- `demo_preflight.py`: 13 mục đúng số (7 PASS + 6 MANUAL ca lành), mục OTP mới có mặt + nối đúng
  vào `main()`, ca 429 THẬT xác nhận MANUAL không đỏ exit code.

Không phát hiện FAIL nào trong lô này. Sẵn sàng cho architect commit 3 cụm (T27-2+3 FE · OTP-fix
lot · docs) + gate S27.
