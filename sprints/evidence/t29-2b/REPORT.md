# T29-2b — verify độc lập vết đăng nhập Google (tester)

## 1. Đọc code

Hook `_safe_auth_event(EVENT_LOGIN, SOURCE_GOOGLE, str(user["id"]))` đặt NGAY TRƯỚC `return resp`,
SAU khi cookie JWT đã set + state cookie đã dọn — đúng nguyên tắc "vết chỉ ghi việc ĐÃ xảy ra"
(đặt sớm hơn sẽ ghi vết cho phiên chưa cấp xong nếu có lỗi ở giữa). Dùng lại `_safe_auth_event`
best-effort đã có từ T29-2, không tạo cơ chế mới.

**Đánh giá "stub-flow đủ đại diện" (team-lead hỏi):** đọc `google_callback()` trọn — 4 điểm I/O
ra ngoài duy nhất là `is_configured()`/`exchange_code()`/`fetch_userinfo()`/`upsert_google_user()`
(3 test stub đúng các điểm này). MỌI phần còn lại — so sánh state-cookie chống CSRF, nhánh lỗi,
`make_token()`, set cookie, và hook vết mới — chạy qua CODE THẬT, không stub. Test tự đặt cookie
state khớp để nhánh CSRF chạy thật (không bypass). **Kết luận: ĐỦ ĐẠI DIỆN** cho phần logic app
tự kiểm soát được; Google thật (network) vẫn ngoài tầm lab như đã khai đúng mức.

## 2. Test độc lập

```
pytest tests/test_auth_events_t292.py -v → 10/10 PASSED (7 cũ + 3 Google mới)
```

## 3. Đối chiếu row thật trên `shb_test`

```
SELECT source, event, count(*) FROM auth_events GROUP BY source, event;
→ google/login, otp/login, password/login, logout/logout — đủ 4 đường (số dòng cao hơn con số
  team-lead báo vì tao đã chạy lại suite nhiều lần trong phiên hôm nay — cộng dồn trên DB test
  dùng chung, không phải bất thường).
```
Nội dung 5 dòng `google` mới nhất: `user_id` luôn có giá trị thật (uid stub "999999" từ ca best-
effort, hoặc UUID thật từ ca thành công) — không có dòng NULL nào cho `event=login`.

## 4. Kiểm ngược "gỡ-wiring-đỏ"

**KHÔNG tự sửa code sản phẩm để test vật lý** (đúng luật author≠checker). Xác nhận bằng LOGIC đọc
code thay: `test_google_login_leaves_an_event` assert trực tiếp trên DÒNG DB THẬT
(`any(e=='login' and s=='google' ...)`), không mock cấp nào giữa hook và DB — nếu gỡ dòng gọi
`_safe_auth_event(...)` khỏi `google_callback()`, assertion này CHẮC CHẮN fail (0 dòng khớp). Kết
luận logic, không cần sabotage vật lý.

## VERDICT: PASS

Đủ 4/4 đường (password/otp/logout/google) có vết, nội dung đúng, best-effort giữ nguyên (login
Google vẫn 200 dù sổ vết hỏng — đã test), CSRF-fail không sinh vết. UNVERIFIABLE Google-thật ĐÓNG
được ở mức "stub-flow đủ đại diện logic app", Google network thật vẫn ngoài tầm lab (khai đúng).
