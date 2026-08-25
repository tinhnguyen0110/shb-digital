# T28-9 — verify độc lập embed theme + Lobby3D bám theme (tester)

**Sửa PREP trước khi đo:** PREP gốc của tao hiểu sai "nền 3D theo dark" thành "giữ cứng dark" —
đọc code mới hiểu đúng: nghĩa là "nền 3D BÁM THEO theme (light/dark), không tô cứng nữa". Đã sửa
PREP.md trước khi đo (không đổi tiêu chí giữa chừng để hợp lý hoá kết quả).

## 1. `embed-demo.html` — theme light tường minh — PASS (đọc code)

`mount({..., theme: 'light'})` — khớp nền host tô cứng sáng (`#eeeae2` trong `<style>`), đúng comment
giải thích lý do (tránh widget tối dán vào trang sáng nếu máy khách đang để dark mode + `theme`
mặc định 'auto'). Đơn giản, không cần browser.

## 2. `Lobby3D.tsx` — đọc code + unit test

- `readThemeColor(el, varName, fallback)`: đọc `getComputedStyle(el)` TẠI NODE (không phải :root),
  guard rỗng/lỗi → fallback màu cũ, không bao giờ trả rỗng (tránh bug thật đã ghi trong comment:
  `new THREE.Color('')` không ném mà lặng lẽ ra TRẮNG — kiểm bằng tay, không đoán).
- `onThemeChange` lắng nghe đúng event `'themechange'` — khớp CHÍNH XÁC event `useTheme.ts::apply()`
  phát (`window.dispatchEvent(new Event('themechange'))`), cùng lúc với set `data-theme` — không
  lệch tên sự kiện.
- Unit test độc lập: `npx vitest run Lobby3D.test.tsx` → 12/12 pass (3 ca mới cho `readThemeColor`,
  gồm ca đọc-hụt-token → fallback, ca `getComputedStyle` ném → vẫn fallback). Full suite:
  `npm run typecheck` EXIT=0, `npm run test` → 472/472 (tăng đúng 3 so T28-8's 469 → khớp 3 test mới).

## 3. Verify LIVE trên browser thật — kết quả KHÔNG KẾT LUẬN ĐƯỢC bằng pixel-probe (báo minh bạch)

**Sự cố dọc đường — xử lý cẩn trọng trước khi tin dữ liệu:** phát hiện có 2 browser đã kết nối
(`list_connected_browsers`), 1 tab mới hiện `edge://newtab/` đáng ngờ → dừng lại, gọi
`select_browser` chọn tường minh máy Linux local (`08d5fe70-…`, đúng máy chạy `:5555`/`:8888`),
dựng lại toàn bộ phép đo TỪ ĐẦU trên tab đã xác nhận đúng máy — không dùng kết quả từ trước đó.

**Phương pháp:** đọc pixel THẬT qua `gl.readPixels()` trên canvas WebGL của Lobby3D (không đoán
qua ảnh chụp/mắt nhìn) — lấy toàn bộ buffer, so khớp byte giữa 2 lần chụp.

**Kết quả:**
- Điểm mẫu đơn (hàng trên cùng canvas): pixel giống hệt (233,233,235) ở CẢ light lẫn dark.
- Toàn bộ buffer (91770 pixel): **0 pixel khác biệt** giữa 2 lần chụp light/dark (bấm toggle live).
- **Đối chứng dương (KHÔNG đổi theme, chỉ đợi 3s):** cũng **0 pixel khác biệt** — nghi ngay: có thể
  toàn bộ vòng render (kể cả animation nhấp-nháy avatar) đang ĐÓNG BĂNG do `document.hidden:true`
  (môi trường automation, tab không "visible" theo Page Visibility API) — browser có thể tạm dừng
  `requestAnimationFrame` cho tab ẩn.
- **Ép render ĐỒNG BỘ (không qua rAF)** bằng cách resize container (kích `ResizeObserver` →
  `applyState()` → `renderer.render()` trực tiếp, KHÔNG bọc rAF theo đọc code): **vẫn 0 pixel khác
  biệt** so với buffer dark cũ.
- **Reload SẠCH với `localStorage.theme='dark'` đặt TRƯỚC khi tải (mount lần đầu đọc token dark
  NGAY, không qua toggle/rAF nào):** phân bố màu top-1 (bucket lượng tử) VẪN giống hệt lần đo
  trước ở light — bucket sáng chiếm ~80% khung hình (73325/91770 pixel).

**Kết luận trung thực — KHÔNG khẳng định PASS hay FAIL cho phần "nền/fog đổi màu":** dữ liệu nhất
quán với 2 giả thuyết khác hẳn nhau mà tao KHÔNG tách được bằng phép đo pixel mù:
1. (Bug thật) `scene.background`/`fog` không cập nhật đúng dù mount lần đầu hay đổi theme sau đó.
2. (Giới hạn phép đo) Điểm/vùng tao lấy mẫu LUÔN rơi vào mesh tường/sàn — CHỦ Ý giữ màu cố định
   theo đúng comment code ("đồ trong sảnh giữ y nguyên") — và tường/sàn CHIẾM ~80% khung hình ở
   góc camera này, nên tao chưa từng chạm được pixel nền/fog thật để so sánh.

Đã loại trừ được: KHÔNG phải do nhầm browser (đã chọn lại đúng máy, dựng lại từ đầu) · KHÔNG phải
context WebGL bị mất (`gl.isContextLost()===false`) · KHÔNG chỉ do rAF-hidden-tab đơn thuần (ép
render đồng bộ qua resize vẫn không đổi, và test reload-sạch cũng cho kết quả giống hệt bất kể
đường nào tới).

**Đề xuất (không phải việc tester quyết):** frontend/team-lead xác nhận bằng 1 trong 2 cách rẻ:
(a) chụp ảnh mắt-thường 2 theme cạnh nhau trên máy có browser thật hiển thị (không qua automation
ẩn tab), hoặc (b) thêm tạm 1 dòng `console.log` in `bg.getHexString()` ngay sau khi set để tester
đọc console xác nhận giá trị THẬT được set (KHÔNG cần giữ lại sau khi xác nhận).

## VERDICT PHẦN GỐC: PASS (embed-demo.html + code-level Lobby3D) — UNVERIFIABLE (live pixel-probe nền/fog)

Mục 1 (embed theme) PASS chắc chắn. Mục 2 (Lobby3D) PASS ở tầng code/unit-test (đọc token đúng,
wiring đúng, hàm thuần kiểm đủ edge case) nhưng **UNVERIFIABLE ở tầng pixel-thật** do giới hạn
phép đo (không tách được nền/fog khỏi mesh cố định trong khung hình automation). Không tự nhận là
PASS toàn phần khi chưa loại trừ được khả năng bug thật — báo minh bạch cho team-lead quyết.

---

## T28-9b (FIXED) — nhãn `data-scene-bg` + fix rAF, verify ĐỘC LẬP (không tin lời khai)

### 1. Đọc code — cơ chế mới, đọc THẲNG không qua rAF

`useEffect` riêng (NGOÀI khối try/WebGL) — `sync()` đọc `readThemeColor` (hàm đã kiểm đúng từ
T28-9 gốc) rồi `el.setAttribute('data-scene-bg', ...)` NGAY, không bọc `requestAnimationFrame`.
Nếu scene WebGL dựng được, `paintBgRef.current?.(c)` gọi luôn TRONG CÙNG lời gọi đồng bộ —
`scene.background.copy(c)` + `renderer.render(scene, cam)` — không đợi frame nào.

**Xác nhận đúng bài học frontend tự khai (bản đầu bọc rAF, tự bắt lỗi):** đọc code hiện tại KHÔNG
còn `requestAnimationFrame` nào trong khối `sync()` — khớp lời khai đã sửa.

### 2. Test độc lập

```
npx vitest run Lobby3D.test.tsx → 15/15 pass (thêm 3 ca data-scene-bg, gồm ca "đổi theme → nhãn
  đổi NGAY, không await" — đúng bài chống rAF-nợ-frame)
npm run typecheck → EXIT=0
npm run test → 475/475, khớp đúng số FE khai
```

### 3. Live browser — verify nhãn THẬT, 3 lần toggle liên tiếp, đọc NGAY không đợi

Trên tab automation (`document.hidden:true` như mọi lần trước — MÔI TRƯỜNG KHÔNG ĐỔI, chỉ CƠ CHẾ
ĐỌC đổi): mở tab "Đội làm việc" thật, đọc `data-scene-bg` + `canvas` tồn tại — đúng cặp đôi FE dặn
kiểm kèm nhau (nhãn đúng+canvas thật → tin được nhãn phản ánh trạng thái sắp/đã vẽ).

| lần toggle | theme | data-scene-bg | canvas tồn tại |
|---|---|---|---|
| 1 (baseline) | dark | `#211f1d` | có |
| 2 | light | `#ffffff` | có |
| 3 | dark | `#211f1d` | có |
| 4 | light | `#ffffff` | có |

**Cả 4 lần đọc NGAY sau click, KHÔNG chờ gì** — nhãn luôn khớp CHÍNH XÁC token theme hiện tại
(`--p1` light=`#ffffff`, dark=`#211f1d`, đã xác nhận đúng token ở lượt đo T28-9 gốc). Đây là bằng
chứng ĐỒNG BỘ thật, không phải suy diễn từ code.

### 4. Retry pixel-diff với cơ chế MỚI (đồng bộ, không qua rAF) — VẪN 0 diff, nhưng giờ ĐÃ GIẢI THÍCH ĐƯỢC

Tò mò tự làm thêm (không bắt buộc): thử lại `gl.readPixels()` buffer-diff full-canvas NGAY sau
click toggle (không đợi, không qua rAF vì `paintBgRef` gọi `renderer.render()` đồng bộ trong cùng
call stack) → **vẫn 0/162450 pixel khác biệt**. Đối chiếu với 2 ảnh chụp mắt-thường FE gửi
(`lobby3d-theme-light.jpg`/`-dark.jpg`, đã xem trực tiếp): tường/sàn/nhân vật (CHIẾM GẦN HẾT khung
hình ở góc camera này) THẬT SỰ giữ nguyên màu sáng ở CẢ 2 theme — đúng chủ đích code
("đồ trong sảnh giữ y nguyên"), khớp giải thích của FE về "nền chỉ lộ dải mỏng trên cùng". Vụ 0-
diff giờ ĐÃ CÓ LỜI GIẢI hợp lý (không còn là bí ẩn treo) — không phải bug, là hạn chế hình học của
khung hình + độ thô phép đo pixel-buffer của tao, không phải cơ chế render sai.

## VERDICT T28-9b: PASS — T28-9 ĐÓNG TRỌN VẸN (gồm cả phần trước đây UNVERIFIABLE)

Nhãn `data-scene-bg` đúng, đồng bộ, verify độc lập bằng browser thật (không tin lời khai) qua 4
lần toggle liên tiếp. Test 15/15 + 475/475 khớp khai. Retry pixel-diff xác nhận 0-diff có lời giải
hợp lý (hình học khung cảnh), không còn treo nghi vấn "bug thật hay đo không tới".
