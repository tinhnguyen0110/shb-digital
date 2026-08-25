# T28-9 — theme cho trang host nhúng · nền scene 3D bám token

Ngày 2026-08-25 · frontend · dispatch S28 phase 2 T28-9 (P2/P3).

## 1. Trang host demo khai `theme: 'light'`

`frontend/embed-demo.html`: thêm `theme: 'light'` vào `ShbAssistant.mount({...})`.
Lý do ghi ngay tại chỗ: trang này **tô cứng nền sáng** (`#eeeae2` trong `<style>`), mà mặc định
`'auto'` là theo **máy người xem** ⇒ khách để dark mode sẽ thấy widget ĐEN dán giữa trang SÁNG.

**Đo trên Chrome, bundle ĐÃ BUILD** (`npm run build:embed` → `/embed/shb-assistant.js`, không phải source):
```
#tro-ly > div  →  class="shb-embed"  data-shb-theme="light"
```
Tham số đi thẳng tới gốc widget. Widget hiện đúng tông sáng, khớp trang host.

## 2. `EMBED.md` — khuyến nghị host khai theme khớp trang

Thêm mục `### theme: trang của bạn tô cứng màu thì PHẢI khai`, nói rõ 3 ca:
tô cứng sáng → `'light'` · tô cứng tối → `'dark'` · trang tự đổi theo `prefers-color-scheme` → để trống.

Có kiểm trước khi viết (không bịa API): host có nút tối/sáng riêng thì **gọi lại `mount()` trên cùng
thẻ div**, KHÔNG cần `unmount()` trước — `index.ts` tự gỡ instance cũ ở đúng node
(`instances.get(host)` → `root.unmount()`), và `convStore` nhớ mã ca (localStorage, TTL 30' kể từ
lần chạm cuối) nên khách không mất mạch hội thoại.

## 3. Nền scene 3D bám token theme (CHỈ nền — cảnh 3D giữ nguyên)

`Lobby3D.tsx`: `scene.background` + `scene.fog` đọc `--p1` (token mặt panel, cùng token bảng việc
ngay dưới) thay cho hằng số `0xf4f7fc`. Đổi theme lúc đang xem → bắt sự kiện `themechange`
(tín hiệu SẴN CÓ của `useTheme`, không dựng MutationObserver mới) → đọc lại token, vẽ lại ngay.
Fallback = **đúng màu cũ** `#f4f7fc` nếu đọc token hụt.

**Đo trên Chrome — cùng vùng ảnh, cùng build, chỉ khác theme** (dải nền phía trên tường sảnh):

| theme | `--p1` tại node canvas | dải nền trên cùng khung 3D |
|---|---|---|
| light | `#ffffff` | trắng/kem |
| dark | `#211f1d` | **tối** |

Đổi bằng nút toggle, **không reload** — tức nhánh `themechange` chạy thật.

### Nói thẳng: hiệu quả THỊ GIÁC của mục này nhỏ
Khung 3D bị **tường + sàn sảnh (màu sáng, tô cứng)** che gần hết; nền chỉ lộ ra một dải mỏng phía
trên. Nên ở dark mode khung 3D **vẫn là một mảng sáng** trong panel tối — đúng như trước, chỉ bớt
viền chói. Muốn nó thật sự dịu ở dark mode thì phải đổi màu **tường/sàn/ánh sáng** của sảnh, mà
dispatch chốt rõ "nền thôi — giữ cảnh 3D, đó là chủ ý của sếp". **Tao không tự vượt.** Nếu muốn đi
tiếp, đây là quyết định thẩm mỹ cần sếp/team-lead chốt, không phải việc FE tự quyết.

## 4. Test
`readThemeColor` tách thành hàm thuần, export, 3 test trong `Lobby3D.test.tsx` (jsdom không có
WebGL nên scene không dựng được — test đúng phần test được).
Đã **kiểm bằng tay** hành vi thư viện thay vì đoán: `new THREE.Color('')` **không ném**, nó cảnh báo
rồi trả **trắng** ⇒ hậu quả của việc trả rỗng là "nền trắng câm ở dark mode", đúng cái bug này sinh
ra để dẹp. Test khoá bằng `getHexString() === 'f4f7fc'`, không khoá bằng "không ném".

Suite: **466/466 pass, exit 0**. Typecheck sạch. `npm run build` + `npm run build:embed` OK.
