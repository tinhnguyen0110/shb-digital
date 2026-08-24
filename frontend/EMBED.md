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

`mount()` trả về `{ unmount() }` để gỡ widget và xoá cấu hình runtime.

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
