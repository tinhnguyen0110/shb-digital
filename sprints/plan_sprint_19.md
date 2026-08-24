# Sprint 19 — Plan

**Objective:** Auth demo-grade hoàn chỉnh cho cửa KHÁCH: đăng nhập bằng **email OTP** (bên cạnh
Google đã live từ D-56), kèm **tài khoản test có OTP cố định** để tester/demo vào nhanh — mượn
pattern đã được trả giá thật ở repo `AIConnect/backend`, và **né đúng cái hố repo đó đã ngã**.

**Theme:** Cửa vào của khách = OTP; cửa hậu test = MỘT cơ chế duy nhất, máy chặn ở boot.

**Baseline test count:** 533 (end_sprint_18, kickoff 24/8) — end_sprint phải ≥ 533.

**Scope theo lệnh user 24/8** (mở scope ngoài SPEC — ghi DECISIONS lúc commit): OTP + Google +
test accounts. Google ĐÃ CÓ (D-56) → không build lại. KHÔNG làm trong S19: OTP qua SMS · step-up
OTP cho phê duyệt giải ngân (đáng giá nhưng là sprint riêng nếu user muốn) · refresh token.

---

## Nền có sẵn (không build lại)

- Google OAuth code-flow LIVE (`auth/google.py`, D-56) — upsert theo `google_sub`, tự tạo khách.
- User/pass + JWT cookie (`auth/router.py`, `auth/service.py`) — bank staff giữ nguyên, KHÔNG OTP
  (nhân viên quầy đăng nhập nhanh là đúng nghiệp vụ demo).
- `DEV_SKIP_AUTH` (D-39) — giữ nguyên cho dev thuần; KHÔNG phải cơ chế cho tester đi flow thật.
- Mailer: `notify/email.py` (Gmail SMTP best-effort) — tái dùng làm kênh gửi OTP.

## Bài học mượn từ AIConnect (subagent mổ 24/8 — điểm nào cũng có file:dòng bên đó)

**Mượn (đã được trả giá):** lưu `code_hash` SHA-256, KHÔNG plaintext · TTL 10 phút · attempt-cap
5 lần LƯU DB (sống qua restart) · MỌI nhánh verify-fail collapse về MỘT lỗi duy nhất, enforce
TẠI service không phải handler (chống account-enumeration) · so hash bằng `secrets.compare_digest`
· rate-limit request+verify · fixed-OTP = **map địa chỉ chính xác**, không domain-glob, vẫn đi
TRỌN pipeline (vẫn hash, vẫn TTL, vẫn single-use, vẫn attempt-cap — chỉ thay nguồn sinh code,
KHÔNG phải nhánh bypass verify) · test cái TỪ CHỐI ("code ghim không lan sang địa chỉ khác").

**Né (sự cố THẬT bên đó):** AIConnect có 2 cơ chế fixed-OTP — cơ chế cũ `FIXED_OTP_EMAIL` KHÔNG
gate domain, và đã từng bị set = **Gmail thật của owner** (teammate tưởng là fixture) — server
boot bình thường, thành backdoor đăng nhập thật; nay bù bằng cảnh báo THỦ CÔNG trong runbook.
Cơ chế mới `FIXED_OTP_ACCOUNTS` học bài đó: **boot-time REFUSE** mọi email ngoài `@example.test`.
→ Luật S19: **ĐÚNG MỘT cơ chế, gate bằng máy từ ngày đầu, không có đường legacy song song.**

---

## Tasks

### T19-1 — OTP core (service + bảng)
- **Assignee:** backend
- **Mô tả:** Bảng `otp_challenges` (migration alembic) + `backend/app/auth/otp.py`.
- **Dependency:** none
- **Logic/Algorithm (architect):**
  - Bảng: `id serial · email text · code_hash bytea/text · attempts int default 0 ·
    expires_at timestamptz · used_at timestamptz null · created_at`. KHÔNG cột code plaintext.
  - `issue(email) -> code`: sinh 6 số `secrets.randbelow(10**6)` zero-pad; **nếu email nằm trong
    FIXED_OTP_ACCOUNTS → dùng code ghim thay vì random — MỌI THỨ KHÁC GIỮ NGUYÊN** (vẫn hash,
    vẫn TTL 10', vẫn single-use). Vô hiệu challenge cũ chưa dùng của cùng email (1 challenge sống/email).
  - `verify(email, code) -> bool`: 1 transaction + `SELECT … FOR UPDATE`; hết hạn / `used_at` đã
    set / `attempts ≥ 5` / hash lệch (`secrets.compare_digest`) → **cùng một** kết quả fail,
    KHÔNG phân biệt lý do ra ngoài; đúng → set `used_at`.
  - **Gửi (team-lead chốt 24/8 — không để thành quyết định ngầm của implementer):** TÁI DÙNG
    đúng transport mail T9-2 (`notify/email.py` — đường `notify_decided` đang chạy), KHÔNG mọc
    đường mail thứ hai. Ca lab KHÔNG cấu hình SMTP → **fail-closed cho khách thật**:
    `/otp/request` với email KHÔNG nằm trong FIXED_OTP_ACCOUNTS trả error 4-field rõ
    (`code=otp_channel_unavailable`, hint "kênh gửi mã chưa cấu hình — dùng Google hoặc account
    demo") — KHÔNG log plaintext code ra stdout (AIConnect LogMailer là điểm-dở-cần-tránh: OTP
    plaintext trong log tập trung = rò). **Account trong FIXED_OTP_ACCOUNTS KHÔNG cần gửi mail**
    (người dùng đã biết code) → tester/demo đi trọn flow KHÔNG phụ thuộc SMTP. Log chỉ ghi sự
    kiện "OTP issued cho <email>" — KHÔNG BAO GIỜ ghi code.
  - Rate-limit đơn giản in-process (1 worker — khớp N4): tối đa 5 issue + 10 verify / email / 15
    phút, dict + timestamp, không Redis (SPEC §14).
- **Defensive:** email không tồn tại trong users → **vẫn trả về như thành công** ở tầng API
  (chống enumeration) nhưng không gửi gì; DB lỗi → error 4-field; mã `000000` hợp lệ (zero-pad);
  SMTP có cấu hình nhưng GỬI LỖI giữa chừng → fail-closed như không có SMTP (không nuốt lặng),
  riêng account ghim không đi nhánh gửi nên miễn nhiễm.
- **Verification:** unit test ≥8 case, TRỌNG TÂM là cái TỪ CHỐI: sai 5 lần → khoá challenge ·
  hết hạn → fail · dùng lại code đã dùng → fail · mọi nhánh fail trả CÙNG shape (assert không
  phân biệt được lý do) · fixed-code KHÔNG lan sang email ngoài danh sách.

### T19-2 — FIXED_OTP_ACCOUNTS + endpoints + seed test accounts
- **Assignee:** backend
- **Dependency:** T19-1
- **Mô tả:** env `FIXED_OTP_ACCOUNTS="email=code,email=code"` (config.py) + 2 endpoint
  `POST /api/auth/otp/request` · `POST /api/auth/otp/verify` (verify OK → upsert user
  `role='customer'` theo email — cùng khuôn `upsert_google_user` — và set JWT cookie y hệt login).
- **Logic (architect) — phần KHÔNG THƯƠNG LƯỢNG:**
  - **Boot-time REFUSE**: mọi email trong `FIXED_OTP_ACCOUNTS` PHẢI đuôi `@example.test`
    (RFC-2606, không thể là người thật). Sai → **raise lúc startup, server KHÔNG boot**, message
    chỉ rõ email nào sai. KHÔNG dùng warning — warning là cảnh báo thủ công kiểu AIConnect legacy,
    chính là cái hố.
  - Default: env RỖNG = tính năng TẮT. Không set gì → không có account ghim nào tồn tại.
  - KHÔNG tạo cơ chế thứ hai (không `FIXED_OTP_EMAIL` đơn lẻ, không hardcode trong source).
  - Seed 3 account test vào `deploy/`/docs vận hành (KHÔNG seed prod-path):
    `tester@example.test=111111` · `khach-demo@example.test=222222` · `admin-demo@example.test=333333`
    — ghi vào `.env.example` + docs, KHÔNG ghi vào seed SQL.
- **Verification:** integration test: request+verify với account ghim → JWT cookie, `/api/me` ra
  `role=customer` · **boot-refuse test**: config chứa `ai-do@gmail.com=123456` → app startup
  raise (test bằng cách gọi hàm validate config trực tiếp) · env rỗng → mọi email đều random OTP.

### T19-3 — FE: LOGIN THU HẸP 3 CỬA (SỬA IN-PLACE 24/8 — lệnh user, xem note Kickoff)
- **Assignee:** frontend
- **Dependency:** T19-2 (contract endpoint)
- **Mô tả:** `Login.tsx` THIẾT KẾ LẠI thành đúng 3 cửa: (1) **Khách — OTP email** (chính, nổi
  bật): nhập email → request → ô 6 số → verify → Workspace; (2) **Google** (giữ nguyên nút hiện
  có); (3) **Nhân viên ngân hàng** — form user/pass THU GỌN (collapse/link phụ "Đăng nhập nội
  bộ"), CHỈ cho staff account seed. **BỎ HẲN khỏi UI: form đăng ký password của khách** (API
  /register GIỮ — tests/backward, chỉ bỏ mặt UI). Lỗi verify hiển thị ĐÚNG MỘT câu chung ("Mã
  không đúng hoặc đã hết hạn") — không phân biệt lý do (khớp T19-1). Tự verify bằng Chrome trên
  account ghim.
- **Verification:** vitest cho flow states + browser evidence login thành công bằng
  `tester@example.test/111111` trên `:5555` (VITE cờ thật, D-74).

### T19-2c — BE: OTP log-fallback tạm (THÊM 24/8 — lệnh user, xem note Kickoff)
- **Assignee:** backend
- **Dependency:** T19-2
- **Mô tả:** Chưa có hạ tầng mail → email THẬT (không ghim) vẫn dùng được OTP qua LOG SERVER.
  Env `OTP_LOG_FALLBACK` (default **OFF**): chỉ khi ON **VÀ** SMTP KHÔNG cấu hình →
  `issue()` với email thường: sinh code, GHI LOG `[DEV-OTP] <email> code=<code>` (logger
  `auth.otp`, WARNING — phải hiện ra be.log với root-level hiện tại), tạo challenge bình thường.
  SMTP CÓ cấu hình → fallback KHÔNG BAO GIỜ kích hoạt (mail thắng, không log code — điều kiện
  chết tự động khi có hạ tầng mail). Flag OFF + không SMTP → fail-closed như hiện tại.
- **Verification:** unit: flag OFF → `OtpChannelUnavailable` y cũ · flag ON + không SMTP → issue
  OK + caplog CÓ code + challenge verify được · flag ON + SMTP mock CÓ → gửi mail, caplog KHÔNG
  có code · README/.env.example ghi rõ "DEV-ONLY, tắt khi có mail service".

### T19-4 — tester: đánh cửa từ chối
- **Assignee:** tester
- **Dependency:** T19-2 + T19-3
- **Verification:** kịch bản PHẢI-FAIL: brute 6 lần → khoá · email thật (`gmail.com`) vào config
  → boot từ chối · code account A dùng cho account B → fail · replay code đã dùng → fail ·
  UI không lộ lý do fail. Kèm 1 pass-case trọn flow. Báo cáo X/N như luật S18.

---

## Ranh giới cứng

- ❌ KHÔNG đụng flow Google (đang live, D-56) — chỉ THÊM cửa OTP song song.
- ❌ KHÔNG OTP cho bank staff (admin/user pass giữ nguyên — demo quầy cần vào nhanh).
- ❌ KHÔNG Redis / SMS / refresh-token / step-up (SPEC §14 + scope lệnh user).
- ❌ KHÔNG cơ chế fixed-OTP thứ hai, KHÔNG hardcode code trong source — CHỈ env, chỉ
  `@example.test`, chỉ boot-refuse.
- `DEV_SKIP_AUTH` giữ nguyên vai trò cũ (dev thuần) — tester từ S19 dùng account ghim để đi
  FLOW THẬT thay vì skip.

<!-- Kickoff append khi S18 đóng. -->

---

## Kickoff — 2026-08-24

**Drift since plan:** Plan viết cùng ngày (sau assessment AIConnect), drift ~0. Ngữ cảnh mới đáng
biết cho implementer: (1) S18 đóng "shipped-not-proven" + phát hiện purpose-node — KHÔNG ảnh
hưởng S19 (auth không đụng Legal flow); (2) reset_bench_fixtures (9fd353a) đã có — nếu T19-4
tester cần DB sạch giữa các vòng đánh-cửa-từ-chối thì dùng nó, đừng dọn tay; (3) baseline
516→533 (điền ở đầu plan).

**Plan revisions:** Bổ sung mail-transport (team-lead, đã vào T19-1 trước kickoff): tái dùng
transport T9-2, fail-closed khách thật khi không SMTP (`otp_channel_unavailable`), account ghim
miễn nhiễm SMTP, KHÔNG BAO GIỜ log plaintext code. Không đổi task nào khác.

**Final task list (chốt dispatch):**
- T19-1 → backend-2 — OTP core: bảng + issue/verify, ≥8 case TRỌNG TÂM cửa-từ-chối
- T19-2 → backend-2 (dep T19-1) — FIXED_OTP_ACCOUNTS boot-refuse + endpoints + 3 account ghim
- T19-3 → frontend (dep T19-2) — Login.tsx cửa OTP; lỗi MỘT câu chung; browser evidence :5555
- T19-4 → tester (dep T19-2+3) — đánh cửa từ chối: brute/replay/cross-account/boot-refuse + 1 pass-case

**Thứ tự:** backend-2 T19-1→T19-2 (2 vòng review riêng — auth là bề mặt an toàn). FE spawn/giao
khi T19-2 chốt contract. Tester vào cuối (nó đang bận CR-01 ×3 — xong việc đó là vừa nhịp).

**Revision 24/8 (SAU kickoff — lệnh user trực tiếp, §8):** thu hẹp bề mặt auth = 3 cửa
(OTP-chính · Google · staff-thu-gọn), BỎ đăng ký password khách khỏi UI; THÊM T19-2c
OTP log-fallback tạm (đảo quyết fail-closed CÓ GATE: default OFF + tự chết khi SMTP xuất hiện).
Ranh architect giữ + đã báo user: password GIỮ cho bank staff (bỏ hẳn = Tower/duyệt chết vì
account ghim OTP ra role=customer) — user muốn bỏ nốt thì cần cơ chế role cho account ghim,
chờ xác nhận riêng.
