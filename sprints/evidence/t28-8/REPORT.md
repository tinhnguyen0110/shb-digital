# T28-8 — verify độc lập header hint "vẫn có thể nhắn thêm" + đính chính P3-2 (tester)

## 1. Đọc code — 1 nguồn cho `inputOpen`

`Workspace.tsx`: `inputOpen = !(busy || creating)`. `<Composer disabled={busy || creating}>` —
CÙNG 2 biến state, cùng scope component → không thể trôi lệch nhau giữa 2 lần render (React re-
render đồng bộ). `Composer.tsx`: `disabled` truyền THẲNG vào thuộc tính `disabled` của `<input>`
thật (dòng 36) + chặn cả `onSend` khi disabled (dòng 17) — không phải khoá giả (chỉ style).

`teamWorkingLabel = inputOpen ? 'Đội đang xử lý… — anh/chị vẫn có thể nhắn thêm' : 'Đội đang xử
lý…'` — đúng khai, câu chỉ thêm hậu tố khi `inputOpen` true.

## 2. Test độc lập

```
npm run typecheck → EXIT=0
npm run test → 43 file, 463/463 pass, không "Errors N"
```
Khớp đúng khai.

## 3. Live browser — bắt được CẢ 2 CHIỀU trong 1 lượt chat thật (không chỉ tin sabotage-test)

Đăng nhập admin, tạo ca mới, gửi câu kích 2 sub-agent (tín dụng + pháp lý, khách C019). Poll DOM
thật qua nhiều mốc thời gian (không dùng vòng lặp trong trang — gặp `document.hidden` throttle
`setTimeout` khiến vòng lặp 25s bị CDP timeout 45s; chuyển sang poll từng lần gọi riêng, ổn định):

| +giây (từ lúc gửi) | status header | input.disabled |
|---|---|---|
| +5.6s | `Đội đang xử lý…` | `true` (MAIN dispatch, đúng — không hứa lúc khoá thật) |
| +11s | `Đội đang xử lý…` | `true` |
| +16s | `Đội đang xử lý…` | `true` |
| **+21.6s** | **`Đội đang xử lý… — anh/chị vẫn có thể nhắn thêm`** | **`false`** |
| +38s (sau khi gõ thử) | (giữ nguyên câu trên) | `false` — **gõ thật vào input, giá trị nhận đúng** (`input.value` = chuỗi vừa gõ, không bị chặn) |
| +44s, +50s, +56s | (giữ nguyên câu trên) | `false` — ổn định qua nhiều mốc, không phải chớp nhoáng 1 khung hình |
| +70s | `Đội đang xử lý…` (hậu tố biến mất) | `true` — MAIN quay lại tổng hợp cuối, khoá đúng lúc |

**Xác nhận CẢ 2 CHIỀU bằng chính mắt (DOM thật), không chỉ tin sabotage-test:** sub chạy → mở +
hứa (đúng khai); MAIN chạy (dispatch đầu VÀ tổng hợp cuối) → khoá + KHÔNG hứa (đúng khai, không có
lúc nào hứa mà input vẫn khoá — đây là điều nguy nhất nếu sai, và không xảy ra).

## 4. Đính chính P3-2 (header trễ 12s) — soát bằng NGUỒN GHI ĐỘC LẬP (DB), không tin lời khai

Ca `Ca nhúng` (`14295053-ec3a-4152-8998-114eec35d351`) — đọc trực tiếp Postgres:

```
messages: user @ 00:36:39.546 → assistant(dispatch ack) @ 00:36:54.163 → assistant(final) @ 00:37:31.725
tasks:    credit queued @ 00:36:50.832, started @ 00:36:50.861, ended @ 00:37:19.858
```

Tính mốc tương đối từ user message:
- task credit **terminal (ended)** ở **+40.3s**
- message assistant **cuối cùng (final)** ở **+52.2s** — khớp GẦN ĐÚNG mốc "53s" frontend khai
  (chênh do tao tính từ user-msg, frontend có thể tính từ mốc khác)
- **khoảng cách +40.3s → +52.2s ≈ 12s** — ĐÚNG con số "12s trễ" nguyên gốc.

**Kết luận đo được:** trong 12s đó, task ĐÃ terminal (done) nhưng MAIN VẪN ĐANG SINH câu trả lời
cuối (message assistant thứ 2 chỉ xuất hiện SAU 12s đó). Nếu header từng bám theo "tasks hết
running/pending" (đề xuất cũ) thì nó đã báo "xong" ở +40.3s — **SỚM HƠN THẬT SỰ 12s**, trong khi
khách chưa hề nhận được câu trả lời cuối cùng (message thứ 2 chưa tồn tại). Đây đúng là hành vi
**ĐỘC** như frontend tự nhận: "xong" theo tasks không có nghĩa "xong" theo việc khách nhận được
trả lời.

**Xác nhận đính chính P3-2 ĐÚNG bằng nguồn độc lập (message/task timestamp thật trong DB), không
chỉ tin lời khai frontend.** Đề xuất "header bám tasks terminal" xác nhận ĐỘC, không nên làm.
**P3-2 đóng-không-sửa.**

## VERDICT: PASS (T28-8) + XÁC NHẬN ĐÍNH CHÍNH P3-2 ĐÚNG

Cơ chế 1 nguồn đúng khai, test sạch, live browser bắt được TRỌN VẸN cả 2 chiều qua 1 lượt chat
thật (không chỉ 1 điểm may mắn — theo dõi liên tục từ khoá→mở→khoá lại), và đính chính P3-2 được
xác nhận bằng timestamp thật trong DB (nguồn độc lập với lời khai) — task terminal SỚM HƠN message
cuối cùng đúng ~12s, chứng minh đề xuất "bám tasks terminal" sẽ báo sai.
