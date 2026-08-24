# Sprint 19 — Sổ đóng (24/8/2026)

**Verdict: ĐÓNG THÀNH CÔNG.** Auth demo-grade hoàn chỉnh — và scope được USER ĐỊNH NGHĨA LẠI
GIỮA SPRINT qua 2 nhịp lệnh, đội hấp thụ trọn không vỡ nhịp.

## 1. Sprint làm gì (kể cả phần scope đổi giữa chừng)

Plan gốc: OTP email cho cửa KHÁCH (cạnh Google + password hiện có) + account ghim cho tester.
**User đổi 2 nhịp giữa sprint** (§8 lệnh user thắng, mỗi nhịp một DISPATCH UPDATE):
- Nhịp 1: "bỏ login thường — chỉ account fix + OTP (tạm bắn log server, mở rộng khi có hạ tầng
  mail) + Google" → Login 3 cửa, thêm T19-2c log-fallback.
- Nhịp 2: "OTP luôn cũng được, role mình tự set trong DB" → Login **2 CỬA** (OTP + Google),
  password gỡ HẲN khỏi UI kể cả staff — bank staff đi OTP account ghim, role neo trong DB.

## 2. Đã ship — 4 commit build + 1 evidence

| Task | Commit | Nội dung |
|---|---|---|
| T19-1 | `efa8d51` | OTP core: `otp_challenges` + issue/verify — hash SHA-256, TTL 10', attempt-cap-5 LƯU DB (commit cả khi fail), MỌI fail collapse 1 kết quả, FOR-UPDATE + tie-break id, mail fail-closed TRƯỚC DB. +15 test. Kèm fix conftest (migrate-luôn-chạy) |
| T19-2 | `32b8315` | `FIXED_OTP_ACCOUNTS` **boot-refuse lúc IMPORT** (ngoài `@example.test` → server không boot — bài AIConnect: refuse, không warning) + 2 endpoint + **vá lỗ cross-path OTP→Google** (review chặn commit — xem §4) +19 test |
| T19-2c | `7f2b154` | Log-fallback CÓ PHANH (`OTP_LOG_FALLBACK` default OFF · SMTP xuất hiện → chết TỰ ĐỘNG bất kể flag) + admin-demo role neo DB (cơ chế có sẵn — upsert không đè role). +8 test |
| T19-3 | `71e483b` | Login 2 CỬA — OTP mặt tiền + Google; user/pass + đăng ký GỠ HẲN UI (API giữ ngầm). FE hardcode câu lỗi chung + test message-giả-lập-rò-rỉ = defense-in-depth tầng 2 trên oracle |
| — | `6508e60` | Evidence CR-01 ×3 (việc D-107, cùng đợt push) |

**Test: BE 533 → 575 (+42) · FE 326 → 327.** Toàn bộ đã PUSH `private` (lệnh user).

## 3. T19-4 — tester đánh cửa từ chối: **9/9 PASS**

Phải-fail (7/7): brute 5-sai-rồi-ĐÚNG-vẫn-fail (verify 3 tầng API→DB→UI; architect spot-check
DB: `attempts=5, used_at=NULL` khớp) · replay · cross-account (kèm bonus: challenge của A SỐNG
SÓT sau khi B thử — không đốt nhầm) · rate-limit 429 đúng message · boot-refuse (gọi hàm trực
tiếp, không đè port live) · UI không lộ lý do (DOM + console + network body đối chiếu) ·
account ghim **0 dòng `[DEV-OTP]`** trong log (architect spot-check: 0 khớp).
Pass (2/2): khách → Khách hàng · admin-demo qua OTP → **Quản lý → Control Tower MỞ THẬT** (số
liệu sống, danh sách phiếu thật — KHÔNG bấm Duyệt/Từ chối, tránh side-effect).

**Phụ lục 24/8 — "UI không lộ lý do" RE-VERIFY, PASS GIỮ NGUYÊN (không phải PASS rỗng):** phát
hiện của FE (`computer:left_click` bắn ngay sau `navigate()` khi tab hidden → click có thể
không chạm DOM, xem §quirk trong sổ ngoại lệ) đặt nghi vấn liệu ca này có phải PASS-rỗng.
Tester đo lại với screenshot NGAY TRƯỚC mỗi click (email mới `ui-fail-retest@gmail.com`, 2 lần
nhập sai OTP) — **3 lớp bằng chứng dương độc lập**: (1) screenshot trước/sau đổi state thật
(dòng lỗi xuất hiện mới, layout co giãn) — riêng lần thử #2 ảnh trước/sau GIỐNG HỆT (kiểu
"PASS rỗng nhìn y hệt PASS thật" đúng như FE cảnh báo); (2) network log tách bạch: **2 POST
`/api/auth/otp/verify` riêng biệt, status 401** — phân biệt được ca #2 dù ảnh không đổi;
(3) DB ground-truth độc lập UI: `otp_challenges.attempts=2` khớp đúng 2 lần submit thật.
Kết luận: submit THẬT tới nơi cả 2 lần, PASS 23/8 KHÔNG phải rỗng. Không sửa verdict, chỉ nâng
mức bằng chứng.

## 4. Ba cú review đáng ghi của sprint

1. **Chặn commit T19-2 vì lỗ ĐỔI-PHÂN-BỐ-INPUT** (review-lân-cận): `upsert_otp_user` đúng,
   nhưng nó biến ca-hiếm của `upsert_google_user` cũ (username=email) thành ca-hệ-thống →
   OTP-trước-Google-sau nổ `users_username_key` 500. Vá theo bài AIConnect: link-only-khi-
   `email_verified`, sai-thì-tách, UniqueViolation re-check 2 tầng. → Thành mục soát CỐ ĐỊNH
   trong playbook architect §C.
2. **Backend-2 tự bắt lỗi test-race trước khi nộp** (cùng họ F821 — lần này lưới nằm ở chính
   nó) + test tự-thêm-ngoài-spec đắt nhất sprint: "SMTP có nhưng gửi lỗi → KHÔNG rớt về
   log-fallback" (một sự cố SMTP không được biến thành rò code).
3. **Relaunch server FAIL CÂM + worker mồ côi THẾ HỆ HAI trả lời health** — bắt được nhờ soát
   env qua `/proc` thay vì tin health-check: **"health OK" không chứng minh "đúng process"**.

## 5. Trạng thái vận hành chốt (server lab `:8888`)

3 account ghim (`tester@…/111111` khách · `khach-demo@…/222222` khách · `admin-demo@…/333333`
**admin**) + `OTP_LOG_FALLBACK=1` (không SMTP) — email thật bất kỳ nhận mã qua `be.log`
`[DEV-OTP]`, round-trip architect tự chạy. Đường Google giữ nguyên. `DEV_SKIP_AUTH` giữ cho dev.

## 6. Sổ ngoại lệ (§6b — architect duyệt 24/8)

| Mục | Lý do chấp nhận | Điều kiện xét lại |
|---|---|---|
| Rate-limit chỉ theo EMAIL — spam N email khác nhau = N×5 mã | Per-spec plan (in-process, N4 không Redis); lab không SMTP nên "mail bombing" chỉ là log lines | Có SMTP thật / public → per-IP (pattern AIConnect IP+hash-email) |
| `OTP_LOG_FALLBACK=1` đang BẬT trên lab | Lệnh user (chưa có hạ tầng mail); phanh máy: SMTP xuất hiện → tự chết | Có mail service → bỏ flag |
| ~~Modal login đôi khi cần click ≥2 lần~~ — **MỤC ĐÓNG 24/8, KHÉP HỒ SƠ** | **Chẩn đoán "nuốt pointer-events lúc dựng scene" (ghi 24/8 sáng) ĐÃ BỊ LẬT bằng đo lại cùng ngày, chiều.** Chuỗi điều tra: PA4 (cache texture) đo 9/10→10/10 FAIL, PA2 (defer mount + placeholder) đo 9/10→10/10 FAIL — CẢ HAI can thiệp biên độ khác hẳn đều ra 0 cải thiện → nghi công cụ đo, không nghi app. Xác nhận: gỡ hẳn `<Lobby3D>` khỏi Landing → VẪN 10/10 FAIL (3D vô tội tuyệt đối) → điều tra bằng `document` capture-phase click listener lộ: `computer:left_click` bắn NGAY SAU `navigate()` khi tab `visibilityState=hidden` KHÔNG CHẠM TỚI DOM trang (0 event nhận được kể cả mousedown/pointerdown); `.click()` JS giả lập thì listener bắt được ngay, modal mở ổn định. Sửa cách đo (chèn `screenshot` NGAY TRƯỚC mỗi `left_click`) → **fresh-visit 10/10 PASS + kịch bản gốc thật (login→logout SPA→click) 10/10 PASS = 20/20**, trên CODE GỐC (không PA2/PA4), PROD build. **Kết luận cuối: quirk là ARTIFACT của chính công cụ test (`computer:left_click` không đợi tab active), KHÔNG PHẢI bug app.** PA2 + PA4 đã REVERT VĨNH VIỄN (`git stash drop`), FE tree về đúng `9649051` (leak-fix GPU gốc — mục THẬT, giữ), test 336/336. Bài học: `.claude/agent-memory/frontend/browser-click-tool-needs-screenshot-first.md`. | Đóng hẳn — không còn điều kiện xét lại cho MỤC NÀY. Backlog MỚI phát sinh (không liên quan quirk này, ghi riêng): `blink()` trong Lobby3D chạy rAF vô hạn khi Landing hero có agent status='run' (3/5 agent demo cố định 'run') — tốn GPU/pin thật, chưa đo mức độ, không chặn gì — item riêng khi cần. |
| Debris `otp_challenges` + 2 user test (`replay-test@`, `cross-a-test@`) | Vô hại (không phải assessments — không đè lane ai); liệt kê đủ trong báo cáo T19-4 | Dọn nếu cần demo-sạch: DELETE theo email gmail-test |

## 7. Gate 3 (từng ô)

☑ số liệu độc lập (575/327 architect tự chạy mỗi commit; spot-check DB brute + log ghim khớp)
☑ đọc trọn function (4 vòng review, 1 lần chặn) ☑ tester 9/9 + browser cả 2 persona ☑ test
575+327 ≥ baseline 533+326 ☑ phát hiện ngoài scope đã ghi (cross-path → playbook; env-không-
load-.env → đính chính niềm tin đội; worker-mồ-côi-thế-hệ-2) ☑ commit format ☑ §15 giữ (JWT
không lộ gì mới; log không bao giờ chứa code ghim) ☑ UNVERIFIABLE: không mục nào — mọi claim
đã tự chạy lại hoặc spot-check.

## 8. Nợ để lại (đã vào guồng)

- Per-IP rate-limit (waiver trên) · quirk modal (FE backlog) · hướng dài hạn user hỏi
  ("admin ở hệ duyệt app khác?") — assessment đã ghi trong D-108, quyết khi có nhu cầu thật.
