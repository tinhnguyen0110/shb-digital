# T24-4 — chuẩn bị verify Embed SDK (tester), viết trước khi có MIGRATED

## Hiểu 2 bug FE tự khai đã fix (đọc code, chưa chạy)

**Bug 1 — chữ biến mất sau stream.** `EmbedChat.tsx:63-88`. Bản đầu `turnDone` chỉ `setStreaming(null)`
⇒ chữ vừa stream xong biến mất, khung còn trơ câu hỏi. Fix: `turnDone` **ghim** fullText thành
message thật `id=local_${turnId}`, kèm guard chống nhân đôi:
```js
if (last && last.sender === 'assistant' && last.content === fullText) return prev;
```

**Bug 2 — lượt lỗi im lặng.** `status='failed'` bản đầu chỉ tắt busy ⇒ lượt hỏng mà nhìn như không có
gì. Fix: hiện lỗi nhìn thấy được.

Unit test có sẵn: `embed.test.tsx:140` (turn.done giữ chữ) · `:184` (status=failed hiện lỗi).
**Tao vẫn phải đánh lại ở runtime** — test không chạy trọn vòng stream→done thật (chính lời FE thừa
nhận là lý do bug lọt lần đầu).

## Góc TẤN CÔNG tao chọn (không chỉ lặp lại test của nó)

1. **Fix có over-correct thành NHÂN ĐÔI không?** Guard dedupe chỉ so `last.content === fullText`.
   Nếu message thật từ DB về qua `applyFullState` SAU khi đã ghim `local_${turnId}`, mà nội dung khác
   một chút (whitespace/format) hoặc không phải phần tử cuối ⇒ **hiện 2 lần cùng câu trả lời**.
   → Đo: sau khi stream xong + chờ vài giây, đếm số bubble assistant có cùng nội dung.
2. **Reload sau khi stream xong** → chữ còn không? (ghim `local_` chỉ nằm trong state React; reload
   phải lấy từ DB). Nếu reload mất chữ ⇒ ghim chỉ che triệu chứng, DB chưa có.
3. **Bug 2**: ép lượt lỗi thật. Nếu không ép được bằng đường tự nhiên → ghi UNVERIFIABLE tường minh,
   KHÔNG mặc định coi là pass.
4. Cross-origin: `apiBase` khác origin → phải báo CORS RÕ, **không gọi API**, không chết câm.
5. Host page style không vỡ (widget bundle CSS inline — kiểm không rò style ra host).
6. Regression app thường :5555 (FE sửa `client.ts` + `openEventSource`).

## Kỷ luật đo (nhắc lại cho chính tao)
- Widget **ghi `shb`** (tạo ca thật) ⇒ không chạy song song với ai đang đo knob.
- Screenshot TRƯỚC mỗi click; `document.hidden=true` ⇒ click/type/resize không đáng tin.
- Bằng chứng dương cho "API thật": resource-timing `/api/*` + `read_network_requests` status code.
- Widget là file build (`public/embed/shb-assistant.js`, gitignored) ⇒ **đo bản build NÀO**: chạy
  `npm run build:embed` rồi ghi mtime/hash trước khi đo, kẻo đo bản cũ.

---

# KẾT QUẢ T24-4 (đo 24/8, ~21:45-22:25)

**Artifact đo:** `public/embed/shb-assistant.js` — build lại lúc 21:45:49, **383948 bytes**,
sha256 `b8d42ffb95cb778d`. (Ghi hash vì widget là FILE BUILD, gitignored — không ghi thì không biết
đo bản nào.)
Host page `frontend/embed-demo.html` trên :5555, backend :8888 thật, DB `shb`.

## PASS 6/6 mục dispatch

| # | mục | bằng chứng |
|---|---|---|
| 1a | mount trên trang HTML thuần | 1 `<script>` + 1 `<div>` + `mount()` → widget hiện, layout host nguyên (`01-*.jpg`) |
| 1b | OTP **trong widget** | logout → form "Đăng nhập để trò chuyện" → email → mã 6 số → vào chat với tư cách **khách** `khach-demo@example.test` (`02-*.jpg`, `03-*.jpg`). Dùng đúng endpoint OTP sẵn có, KHÔNG cửa auth mới |
| 1c | stream THẬT | trả lời stream markdown sống (đậm/bullet/chip `home_purchase`), model `claude-sonnet-5`, 21.0s, $0.05, 28K token |
| 1d | **bug "chữ biến mất"** | sau `turn.done`: **4 bubble UI = 4 message DB**, câu trả lời CÒN NGUYÊN |
| 1e | **bug "lặp đôi"** (góc tao tự thêm) | `dup_count = 1` — guard dedupe KHÔNG over-correct thành nhân đôi. Giả thuyết của tao bị bác |
| 2 | ca widget hiện trong app chính | "Ca nhúng" `cb8fd194…` hiện đủ nội dung ở :5555, BẢNG VIỆC "Pháp chế ✓ xong / Sản phẩm ✓ xong" |
| 3 | cross-origin | `apiBase='http://127.0.0.1:8888'` → câu báo lỗi CORS rõ + hướng sửa, **API call trước=1 sau=1 ⇒ KHÔNG gọi API**, không chết câm |
| 5 | regression app thường | :5555 nạp bình thường, **SSE mở 1**, 10 request `/api/*` thật |

## [FAIL] — widget TIÊM CSS KHÔNG SCOPE vào trang host

1. **EXPECTED:** widget nhúng chỉ tô style CHÍNH NÓ. Trang host giữ nguyên style của mình.
2. **ACTUAL:** widget `document.createElement('style')` + gắn vào `document.head` (thẻ
   `style[data-shb-embed]`), trong đó có selector **trần**:
   - `.composer{border-top:1px solid var(--bd);flex:none…}` ← rule ĐẦU TIÊN của bundle
   - `.composer__box` · `.composer__input` · `.composer__send` · `.composer__extras`
   - `.msg-bubble{white-space:pre-wrap;…}`

   Đo THẬT (dựng phần tử NGOÀI widget + phần tử ĐỐI CHỨNG tên không trùng):
   | phần tử host | white-space | flex-grow/shrink |
   |---|---|---|
   | `.msg-bubble` | **pre-wrap** ❌ | 0/0 |
   | `.composer` | normal | **0/0** ❌ (flex:none) |
   | đối chứng (tên không trùng) | normal ✅ | 0/1 ✅ |

   Đối chứng chứng minh khác biệt là do widget, không phải style sẵn của trang.
3. **REPRO:**
   ```js
   // trên trang host bất kỳ đã mount widget:
   const d=document.createElement('div'); d.className='msg-bubble';
   document.body.appendChild(d);
   getComputedStyle(d).whiteSpace   // → "pre-wrap" (đáng lẽ "normal")
   ```
4. **NGHI VẤN:** `frontend/src/embed/embed.css` — phần lớn rule ĐÃ scope đúng dưới `.shb-embed`
   (vd `.shb-embed *,.shb-embed :before,.shb-embed :after{box-sizing:border-box}`), nhưng nhóm
   `.composer*` và `.msg-bubble` (bê từ app chính sang) **chưa được thêm tiền tố**. Sửa: prefix
   `.shb-embed ` cho các rule đó, hoặc bọc cả file trong `.shb-embed{…}` nested.
5. **MỨC ĐỘ: nghiêm trọng** (không chặn-gate). Trang demo KHÔNG lộ lỗi này vì nó không dùng class
   trùng tên — đúng loại lỗi mà **trang host thật mới đụng**, và `.composer`/`.msg-bubble` là tên
   rất dễ trùng trên site có sẵn khung chat/bình luận.

## UNVERIFIABLE
- **Bug 2 "lượt lỗi im lặng"** (`conversation.status=failed` → phải hiện lỗi): **không ép được**
  lượt lỗi thật qua đường tự nhiên trong cửa sổ đo. Có unit test (`embed.test.tsx:184`) nhưng tao
  **KHÔNG coi đó là đã verify runtime**. Ghi tường minh, không mặc định pass.
  (Ghi chú: sidebar app chính có 1 "Ca nhúng" trạng thái **Lỗi** — nhưng widget không nạp lại ca cũ
  nên không xem được widget đã hiển thị gì lúc đó.)

## Quan sát (không FAIL)
1. **Mỗi lần tải trang = MỘT ca mới.** Widget không khôi phục hội thoại cũ: reload → khung rỗng.
   Sau ~4 lần tải, `shb` có **4 ca "Ca nhúng"**. Đúng phạm vi phase 1 (dispatch không đòi khôi phục),
   nhưng: người dùng lỡ refresh là mất mạch, và bảng `conversations` phình theo mỗi refresh.
2. **Trợ lý nhắc tới "canvas" mà widget không có.** Câu chốt: *"Mình đã tổng hợp xong (xem tờ trình
   trên canvas)"* — widget phase 1 cố ý bỏ canvas (`upsertTask` no-op). Khách nhúng sẽ đi tìm thứ
   không tồn tại. Cùng prompt MAIN nhưng bề mặt hẹp hơn.
3. **Widget theo dark-mode của MÁY người xem, không theo theme trang host** (`@media
   (prefers-color-scheme:dark)`), nên widget tối nằm trong trang host sáng. Chủ ý hay không thì cần
   người quyết.

---

# ĐÓNG T24-4 (vòng 2, sau [FIXED] CSS)

## CSS scope — PASS, verify 3 tầng độc lập
1. **Build lại ở máy tao**: `9f508abe40fc60d7`, 384641 bytes — trùng khít số FE khai ⇒ build tái lập
   được, hai bên chấm đúng một artifact.
2. **Parse CSS ngược từ file JS build**: **60 selector top-level, 0 chưa scope**; at-rule chỉ `@media`;
   `}.composer{` · `}.msg-bubble{` · `}.md ` · `:root{` → hết sạch.
3. **Runtime** (repro cũ + mở rộng cụm `.md` FE tự khai):

| phần tử HOST | white-space | flex | border-top | margin `<p>` |
|---|---|---|---|---|
| `.composer` | normal | 0/1 | 0px | 0/16px |
| `.msg-bubble` | normal | 0/1 | 0px | 0/16px |
| `.md` | normal | 0/1 | 0px | 0/16px |
| **đối chứng** | normal | 0/1 | 0px | 0/16px |

4 dòng **giống hệt** ⇒ hết rò. **Chiều ngược:** `.shb-embed .composer` vẫn `border-top:1px`, widget
render 460×560 đủ header + ô nhập ⇒ scope không làm widget tự hỏng.

## Mục UNVERIFIABLE "lượt lỗi im lặng" — **ĐÓNG** (mức: ghép 2 mảnh, không có đường tự nhiên đơn)

Tao tự đo CẢ HAI mảnh + **mối nối**, không nhận số của FE:

**(a) Server CÓ phát sự kiện khi lượt hỏng** — tao bắt frame THẬT trên `shb`:
```
POST /api/conversations {"provider":"claude-cli","model":"khong-ton-tai-model-xyz"} → ca dc1e5e0e…
POST /{id}/chat {"content":"xin chao"} → 202
SSE bắt được:
  {"type":"conversation.status", …, "data":{"status":"running"}}   15:22:13
  {"type":"conversation.status", …, "data":{"status":"failed"}}    15:22:15
DB: conversations.status = failed
```

**(b) Widget CÓ hiện lỗi khi sự kiện tới** — tao chạy trên **đúng bundle build**, widget thật, ca thật
`52cb9cb4…`, hook `EventSource` rồi bơm **ĐÚNG frame ở (a)** (không phải frame tao bịa):
```
alert TRƯỚC bơm = 0   →   alert SAU bơm = 1
"Lượt xử lý gặp lỗi — thử hỏi lại. (Câu trả lời phía trên, nếu có, là phần chạy được trước khi lỗi.)"
```
Đối chứng nằm trong phép đo: alert xuất hiện VÌ sự kiện, không phải có sẵn.

**MỐI NỐI — chỗ tao kiểm kỹ nhất:** ghép 2 mảnh chỉ có giá trị nếu frame bơm ở (b) **đúng hình dạng**
frame server phát ở (a). Nếu FE tự bịa hình dạng frame thì (b) chỉ chứng minh widget xử lý được một
frame KHÔNG AI GỬI. Tao bắt frame thật ở (a) TRƯỚC, rồi bơm chính nó ở (b) ⇒ mối nối có thật.

**Verdict:** ĐÓNG ở mức **"kiểm được bằng ghép 2 mảnh, cả 2 do tester tự đo, mối nối đã xác minh;
KHÔNG có một đường tự nhiên đơn xuyên suốt qua UI phase 1"**. Lý do đủ để đóng chứ không waiver:
lớp bug gốc là *"widget im lặng khi sự kiện tới"* — (b) phủ ĐÚNG lớp đó, ở runtime, trên artifact
giao đi. Phần thiếu là **thao tác người dùng nối liền 2 mảnh**, đó là giới hạn PHẠM VI phase 1
(widget tự tạo ca, không nhận `model`/`convId`), không phải lỗ hổng kiểm chứng của hành vi.

Bằng chứng phụ: ca `4d9c93f3…` ("Ca nhúng") **hỏng TỰ NHIÊN** trong lúc verify vòng 1, app chính hiện
"Lượt xử lý gặp lỗi" ⇒ nhánh reachable thật, chỉ không tất định.
**Giữ lại 2 ca làm bằng chứng, KHÔNG xoá:** `cb8fd194…` (luồng thành công đầy đủ, báo cáo trích) và
`4d9c93f3…` (hỏng tự nhiên).
