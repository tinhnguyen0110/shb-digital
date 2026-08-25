# T28-9b — nhãn DOM `data-scene-bg` cho nền 3D (gỡ kẹt phép đo của tester)

Ngày 2026-08-25 · frontend · dispatch micro-task từ team-lead.

## Vấn đề tester gặp
`gl.readPixels()` trên canvas Lobby3D: 0/91770 pixel đổi khi đổi theme — NHƯNG **đối chứng dương**
(đợi 3s, không đổi gì) **cũng 0** ⇒ phép đo mù, không phân biệt được "bug thật" với "đo không tới".

## Trả lời dứt điểm: ĐO KHÔNG TỚI. Có bằng chứng.
Đo ngay trong tab automation:
```
document.visibilityState → "hidden"
document.hasFocus()      → false
requestAnimationFrame(cb) sau 1000ms → cb CHƯA CHẠY (rafFired=false)
```
Tab automation bị coi là ẩn ⇒ rAF không chạy ⇒ WebGL không vẽ lại ⇒ pixel đứng im **bất kể code
đúng hay sai**. Đúng họ hàng vụ rAF/tab-hidden đội đã biết. **Không phải bug sản phẩm.**

## Việc đã làm
`Lobby3D.tsx`: gắn `data-scene-bg="#rrggbb"` lên container `.lobby3d` — lời khai DOM-đọc-được của
chính code render, cập nhật lúc mount VÀ mỗi `themechange`. Giữ vĩnh viễn, không phải debug tạm.

**Nhãn chứng minh gì — và KHÔNG chứng minh gì** (ghi ngay trong code, tránh ai đó đọc quá lời):
- CÓ: màu mà code đọc-token tính ra và đã bơm vào scene tại thời điểm đó.
- KHÔNG: rằng WebGL đã VẼ ra pixel. Máy không dựng được scene thì nhãn vẫn có nhưng container
  KHÔNG có `<canvas>` ⇒ **kiểm nhãn thì kiểm kèm sự tồn tại `canvas`**.

## 🔴 Bản đầu của chính nhãn này ĐÃ MẮC ĐÚNG BỆNH nó sinh ra để chữa
Tao bọc `requestAnimationFrame(sync)` cho "chắc ăn chờ style tính lại". Đo trên trình duyệt:
```
theme → light, token --p1 = #ffffff, nhưng data-scene-bg vẫn kẹt #211f1d
```
Vì rAF không chạy trong tab ẩn. Nhãn cứu-phép-đo-pixel lại chết y như phép đo pixel.
**Sửa:** đọc THẲNG, bỏ rAF — `useTheme.apply` set `documentElement.dataset.theme` TRƯỚC khi
dispatch event, custom property tính lại đồng bộ theo attribute, nên không cần chờ frame nào.

Đo lại sau sửa, vẫn trong tab `visibilityState="hidden"`:
```
light  → data-scene-bg #ffffff  (token #ffffff)   canvas: có
dark   → data-scene-bg #211f1d  (token #211f1d)   canvas: có
light  → data-scene-bg #ffffff  (token #ffffff)
nhãn bám token: ĐÚNG cả 3 lần
```

## Test — 3 ca mới (tổng file 15), chạy được trong jsdom vì nhãn nằm NGOÀI khối dựng WebGL
- mount → có nhãn ngay, đúng token;
- `themechange` → nhãn ĐỔI, **assert NGAY không cho nợ một frame nào** (test cũ `await 20ms` sẽ
  PASS cho cả bản rAF hỏng — cố tình siết lại);
- không đọc được token → nhãn về đúng fallback `#f4f7fc`, không rỗng/không đen.

**Sabotage-test 3 chiều:** bỏ listener → đỏ · hardcode nhãn → đỏ 2 ca · bọc lại rAF → đỏ đúng ca
đổi-theme. Trả lại → 15/15 xanh.

Suite: **475/475 pass, exit 0**. Typecheck sạch.

## Ảnh mắt-thường (cùng khung, chỉ khác theme)
- `lobby3d-theme-light.jpg`
- `lobby3d-theme-dark.jpg`

⚠️ Xem ảnh nhớ điều này: **hiệu quả thị giác nhỏ** — tường/sàn sảnh 3D tô cứng màu sáng che gần
hết khung, nền chỉ lộ dải mỏng phía trên. Đổi màu tường/sàn là quyết định thẩm mỹ của sếp, dispatch
T28-9 chốt "nền thôi". Nên đừng lấy ảnh này làm chuẩn PASS/FAIL — **`data-scene-bg` mới là thước đo**.
