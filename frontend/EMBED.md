# Nhúng trợ lý SHB vào trang khác (Embed SDK — phase 1)

```html
<div id="tro-ly" style="height:560px;max-width:460px"></div>
<script src="/embed/shb-assistant.js"></script>
<script>ShbAssistant.mount({ el: '#tro-ly' })</script>
```

Build ra file đó: `npm run build:embed` → `frontend/public/embed/shb-assistant.js` (1 file, CSS nằm
sẵn bên trong, không cần thẻ `<link>`). Đem file này đặt ở chỗ trang host tải được.

**Tham số `mount()`**

| tham số | bắt buộc | ý nghĩa |
|---|---|---|
| `el` | có | selector (`'#id'`) hoặc phần tử DOM. Không tìm thấy → **ném lỗi** kèm tên selector. |
| `apiBase` | không | gốc backend. Bỏ trống = **cùng origin** (đường tương đối `/api/...`). |
| `token` | không | JWT do host cấp → bỏ qua bước đăng nhập. Bỏ trống = dùng cookie phiên; chưa đăng nhập thì widget tự hiện form OTP. |
| `title` | không | chữ trên đầu widget. |
| `convId` | không | gắn vào **ca có sẵn** thay vì mở ca mới. Ca không tồn tại / không đủ quyền → widget **hiện lỗi nêu rõ mã ca** (host cấu hình sai thì phải thấy). |
| `theme` | không | `'auto'` (mặc định, theo máy người xem) · `'light'` · `'dark'`. Giá trị khác → **ném lỗi** (không im lặng rơi về auto). **Nên khai tường minh — xem ngay dưới.** |

### `theme`: trang của bạn tô cứng màu thì PHẢI khai

Mặc định `'auto'` = widget theo **máy người xem**, không theo trang bạn. Nếu trang host tô cứng một
tông (đa số trang ngân hàng để nền sáng cố định), thì khách đang bật dark mode sẽ thấy **một widget
tối dán giữa trang sáng** — trông như lỗi hiển thị, dù không thành phần nào hỏng.

- Trang tô cứng nền sáng → `theme: 'light'` · tô cứng nền tối → `theme: 'dark'`.
- Trang **tự nó** đổi màu theo `prefers-color-scheme` → để trống (`'auto'`) là đúng, hai bên đổi cùng nhau.
- Trang có nút bật/tắt tối-sáng riêng → **gọi lại `mount()` trên cùng thẻ `div`** với `theme` mới.
  Không cần `unmount()` trước: mount lại đúng node sẽ tự thay instance cũ, và **ca đang trò chuyện
  được nhớ lại** (widget lưu mã ca ở `localStorage`, hạn 30 phút kể từ lần chạm cuối) nên khách
  không mất mạch hội thoại.

```js
ShbAssistant.mount({ el: '#tro-ly', title: 'Trợ lý SHB', theme: 'light' });
```


`mount()` trả về `{ unmount() }` để gỡ widget và xoá cấu hình runtime.

## Muốn trợ lý cư xử đúng "bề mặt nhúng" thì phải TẠO ca từ widget

Ca sinh ra từ widget được đánh dấu `surface='embed'`, nhờ đó trợ lý **trình bày trọn trong lời
nhắn** — không mời "xem tờ trình trên canvas" (widget không có canvas).

**Đừng trỏ `convId` vào ca của app chính.** Ca đó là `surface='full'`, và bề mặt là **thuộc tính
lúc sinh ca — không đổi được về sau**. Trỏ vào ca `full` thì widget vẫn chạy, nhưng trợ lý sẽ mời
khách xem những thứ **không tồn tại trong widget**. Cần nối tiếp một ca cũ thì tạo ca đó với
`surface:'embed'` ngay từ đầu.

## Nhiều widget trên một trang: mỗi cái một cấu hình riêng

Nhúng bao nhiêu widget cũng được, **mỗi cái có `apiBase`/`token` riêng** — kể cả trỏ hai backend
khác nhau, hoặc hai danh tính khác nhau trên cùng một trang. Cấu hình sống trong từng widget, gỡ
widget này không đụng widget kia.

```html
<div id="tro-ly-a"></div><div id="tro-ly-b"></div>
<script>
  ShbAssistant.mount({ el: '#tro-ly-a', apiBase: 'https://bank-a.example.com', token: TOKEN_A });
  ShbAssistant.mount({ el: '#tro-ly-b', apiBase: 'https://bank-b.example.com', token: TOKEN_B });
</script>
```

> **Đổi so với phase 2a.** Trước đây `apiBase`/`token` dùng chung cả trang, nên gắn widget thứ hai
> với cấu hình khác sẽ **ném lỗi** (chặn có chủ ý — nếu cho chạy thì widget cũ âm thầm bắn yêu cầu
> sang backend của widget mới). Giới hạn đó **đã gỡ**; lời gọi trước đây bị chặn nay chạy đúng.
> Không có gì phải sửa ở phía host: cách nhúng cũ (một widget, hoặc nhiều widget cùng cấu hình)
> vẫn y nguyên.

Vẫn còn cho lần sau: mỗi widget **tự làm mới token riêng** chưa có (phase 3b).

## Giữ mạch khi khách F5

Widget nhớ ca đang mở trong `localStorage`, **khoá theo `apiBase`** (2 widget trỏ 2 backend không
giẫm ca của nhau). Reload → gắn lại ca cũ, hiện đủ lịch sử.

- **TTL 30 phút, tính từ LẦN GỬI CUỐI** (mỗi câu hỏi gia hạn lại). Đang trò chuyện thì không bị cắt
  giữa chừng; nghỉ hẳn 30' mới coi là phiên mới.
- Truyền `convId` tường minh → **thắng** ca lưu trong localStorage.
- Ca lưu bị xoá/hết quyền → widget **im lặng mở ca mới** (đó là cache của widget, cũ là chuyện
  thường). Khác hẳn `convId` do host truyền: cái đó sai thì **báo lỗi**.
- `localStorage` bị chặn (chế độ riêng tư, trình duyệt chặn site data) → mất tính năng nhớ ca,
  **widget vẫn chạy bình thường**.

## ⚠ Giới hạn phase 1 — đọc trước khi hứa với đối tác

**Chỉ nhúng được CÙNG ORIGIN.** Backend hiện **chưa bật CORS** (đo 24/8: `OPTIONS /api/me` với
Origin lạ → 405; GET với Origin lạ → 200 nhưng không có `Access-Control-Allow-Origin`; source
`backend/app/` không có `CORSMiddleware`). Trỏ `apiBase` sang tên miền khác thì **trình duyệt
chặn** — widget sẽ hiện thông báo nói rõ chuyện đó thay vì im lặng. Muốn nhúng thật sang tên miền
khác thì backend phải thêm CORS (allowlist origin + `allow_credentials` + cho header
`Authorization`) — đã báo team-lead, thuộc phase sau.

Cách chạy được ngay hôm nay: đặt trang host **cùng origin** với API, hoặc cho host proxy `/api`
sang backend.

## Chạy thử

```bash
cd frontend
npm run build:embed
VITE_API_PROXY_TARGET=http://localhost:8888 VITE_USE_MOCK_API=false npm run dev -- --port 5555 --strictPort
# mở http://localhost:5555/embed-demo.html
```

Trang demo (`frontend/embed-demo.html`) đóng vai website bên thứ ba: HTML tĩnh, nạp **file đã
build** (không nạp source — để thử đúng thứ đem giao), gọi backend thật `:8888` qua proxy cùng origin.
