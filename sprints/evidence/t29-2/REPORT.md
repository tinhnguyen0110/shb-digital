# T29-2 — verify độc lập `auth_events` best-effort (tester)

## 1. Đọc migration + wording — đúng khuôn, phân biệt rõ 3 hướng fail

Comment `TABLE`: khai rõ BEST-EFFORT + lý do (login=cửa vào, khác knob=nút tiền/xoá=huỷ dữ liệu),
khai "KHÔNG phải bằng chứng mọi-truy-cập-đều-có-vết" (phiên cookie cũ trước khi bảng tồn tại),
khai "không tự bảo vệ" — đúng nếp T28-4b/T29-1 đã lập.

## 2. Đọc code — 2 LỖ TỰ BẮT, xác nhận cả 2 đã sửa đúng chỗ

**Lớp chắn thứ 2 (`_safe_auth_event` trong `router.py`):** `events.record()` tự nuốt lỗi BÊN
TRONG try/except của chính nó (lỗi kết nối DB) — nhưng nếu CHÍNH HÀM `record` hỏng (bug/import/
đổi chữ ký) thì exception thoát thẳng, KHÔNG bị try/except nội bộ của nó bắt (vì lỗi xảy ra TRƯỚC
khi vào thân hàm, hoặc do gọi sai). `_safe_auth_event` bọc thêm 1 lớp try/except NGOÀI lời gọi —
đúng cùng khuôn `_record_shadow`/`_ring_doorbell` đã có tiền lệ (T24-3/T26-1). Test
`test_login_still_works_when_the_trail_is_broken` dùng `monkeypatch.setattr(auth_events, "record",
boom)` — THAY THẾ TOÀN BỘ hàm bằng bản luôn raise, bỏ qua try/except nội bộ hoàn toàn — đúng bài
kiểm lớp chắn NGOÀI, không phải lớp trong.

**Nội dung `user_id` (không chỉ tồn tại dòng vết):** `authenticate()` (đường password) trả
`{token, user:{username,role}}` — KHÔNG có field id — nên bản đầu đoán khoá `id/user_id/sub` trên
đúng dict này luôn `None`. Fix: `_uid_of()` GIẢI MÃ CHÍNH token vừa phát, đọc `sub` (nguồn sự thật
thật sự, vì đó là cái đã encode vào JWT trao cho khách). Đây đúng bài học "có dòng vết ≠ dòng vết
dùng được" — test cũ (`test_password_login_leaves_an_event`) chỉ assert tồn tại nên không bắt được.

## 3. Test độc lập

```
pytest tests/test_auth_events_t292.py -v → 7/7 PASSED
pytest -q (toàn bộ) → 851 passed, 16 skipped, 0 failed — khớp đúng số backend-2 khai.
```

## 4. LIVE trên server thật (:8888, DB `shb` chính, migration `c9e2a5f83b71` xác nhận đã áp)

**Login/logout thật → vết đúng, `user_id` khớp DB thật (không chỉ non-null):**
```
POST /api/auth/login {user/user} → 200 → auth_events id=7: user_id=d2700bd9-…, event=login, source=password
POST /api/auth/logout            → 200 → auth_events id=8: user_id=NULL, event=logout, source=logout
```
Đối chiếu `SELECT id FROM users WHERE username='user'` → **`d2700bd9-b110-47de-a1b4-22861ea745ea`
— KHỚP TUYỆT ĐỐI** với vết vừa ghi. Đây là bằng chứng NỘI DUNG thật, không chỉ "có dòng".

**Login sai thật → 0 vết:** `POST /api/auth/login` sai mật khẩu → 401 → soát `auth_events id>8` →
**0 dòng**. Khớp "vết chỉ ghi việc đã xảy ra".

**Quét bí mật trên bảng thật (không chỉ unit test):** `string_agg` toàn bảng, lowercase, grep
`token|bearer|otp=|hash|cookie|secret` → **0 dấu hiệu**.

**Phạm vi Google — đúng như PREP đã lường:** team-lead tách T29-2b, KHÔNG chấm ở đây. UNVERIFIABLE
có lý do rõ (deviation đã duyệt), không phải bỏ sót.

## VERDICT: PASS

Cả 2 lỗ tự bắt của backend-2 đều xác nhận sửa đúng bằng đọc code + test độc lập + đo live: lớp
chắn thứ 2 đúng vị trí (bọc NGOÀI lời gọi, không phải sửa lại try/except nội bộ), nội dung
`user_id` khớp tuyệt đối với DB thật (không chỉ "có ghi"). Best-effort đúng hướng (login sống khi
vết hỏng — xác nhận qua test monkeypatch, không tự dựng lại vì cần sửa code sản phẩm). 0 bí mật
lộ trên bảng thật.
