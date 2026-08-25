# T28-11 — verify (bắt được sơ bộ giữa chừng T28-6, ĐÓNG chính thức sau khi FE báo DONE)

## PHẦN CHÍNH THỨC — 2 thay đổi mới so với bản sơ bộ (deviation 2 duyệt + vá bug backdrop)

### A. Fetch chuyển mount→bấm-mở — verify bằng đếm request THẬT

Reload sạch, gắn counter chặn `window.fetch` (chỉ đếm, không chặn) trên widget nhúng thật
(`embed-demo.html`, đã `npm run build:embed` lại cho chắc bundle mới nhất): mở hộp lần 1 → đóng →
mở hộp lần 2 → **`window.__nCalls === 1`** (chỉ 1 lần gọi cho cả 2 lần mở). Khớp đúng khai
"mở lần 1 gọi 1 lần, mở lần 2 không gọi lại".

**Nhánh lỗi mạng — dòng nhỏ KHÔNG biến mất:** reload sạch, patch `window.fetch` chặn ĐÚNG path
`/api/agent-surface/customer` (reject thật) TRƯỚC khi mở hộp lần đầu tiên (tránh bẫy "loaded đã
true từ lần mở trước" tao vấp phải ở lần thử đầu — tự sửa, ghi lại làm bài học đo). Mở hộp lần đầu
tiên (fetch thật sự lỗi lần đầu) → **`barStillThere: true`** (dòng nhỏ vẫn đứng nguyên) + modal
hiện đúng `LOAD_ERROR` (`role="alert"`) + **`leaked: false`** (0 câu cam kết thật lọt ra). PASS.

### B. Bug backdrop tràn trang host — vá — verify bằng getBoundingClientRect THẬT + SCREENSHOT (không chỉ tin `closest()`)

Đọc code trước: `.shb-embed` thêm `position: relative` (fix), `.cgm--inline { position: absolute
}` kế thừa `inset:0` từ `.cgm` — đúng cơ chế containing-block CSS chuẩn.

**Đo hình học thật trên widget nhúng thật** (`embed-demo.html`, bundle build mới):
```
widgetRect:   {x:128.5, y:225.78, w:460, h:560, right:588.5, bottom:785.78}
backdropRect: {x:129.5, y:226.78, w:458, h:558, right:587.5, bottom:784.78}
viewport:     {w:1272, h:678}
widgetPosition: "relative"   backdropPosition: "absolute"
```
Backdrop lệch đúng ~1px so với widget (do border 1px) — **NẰM GỌN TRONG WIDGET, KHÔNG chạm tới
kích thước viewport 1272×678**. Không phải trường hợp `closest()` trả true giả — đo trực tiếp toạ
độ 4 cạnh, khác hẳn kích thước.

**Screenshot đối chứng** (ảnh chụp thật, không phải mô tả): phần "Nội dung sẵn có của trang host"
phía TRÊN widget hiển thị BÌNH THƯỜNG, không bị lớp phủ xám che — modal 6 câu cam kết chỉ nằm
TRONG khung "Trợ lý SHB". Khớp hoàn toàn với số đo `getBoundingClientRect`.

### C. Nội dung modal — 6 câu thật, đúng, không lộ nội bộ (đo cùng lượt A/B trên widget thật)

Modal (nhánh thành công, trước khi patch fetch lỗi) hiện đủ 6 câu — khớp đúng 6 câu đã xác nhận ở
T28-6. Console 0 lỗi/cảnh báo trong suốt phiên đo — khớp khai FE.

### D. Focus/a11y — ghi nhận, KHÔNG chặn

Focus ban đầu đúng vào modal (`activeElIsModalOrChild: true`) — xác nhận đúng phần FE đã làm. Gap
tự khai của FE (Tab thoát ra ngoài được, không full focus-trap) — CHẤP NHẬN như FE đề xuất, ghi
vào sổ ngoại lệ nhẹ (mức thẩm mỹ/a11y-nâng-cao, không phải chức năng cốt lõi bị thiếu theo SPEC).

## PHẦN SƠ BỘ (giữ nguyên, đã đúng từ trước — không cần đo lại)

Frontend báo trước sẽ vào T28-11 ngay sau [FIXED] T28-6; đúng lúc tao đang dựng browser test cho
T28-6 mục 7 thì component đổi từ `.cg` sang `.cgbar`+modal — verify gộp luôn theo đúng gợi ý
frontend, đọc code + đo browser thật cho cả 5 ca PREP đã cập nhật.

## Đọc code — `CustomerGuaranteesBar` (đổi tên từ `CustomerGuarantees`)

- Dòng nhỏ (`.cgbar`) là JSX TĨNH, KHÔNG có nhánh điều kiện nào theo state API — API chỉ được gọi
  `useCallback(load, ...)` bên trong `openBox()` (bấm MỚI gọi), không gọi lúc mount. Nghĩa là mục
  2 PREP ("dòng nhỏ hiện cả khi API lỗi") đúng theo CẤU TRÚC code, không phải may mắn — dòng nhỏ
  về bản chất không thể phụ thuộc kết quả API vì nó render TRƯỚC khi API được gọi.
- `role="alert"` CHỈ đặt ở khối lỗi trong modal (`.cgm__error`), KHÔNG đặt ở `.cgbar` — đúng ý "T28-11
  ý 6" ghi trong comment (dòng nền không phải cảnh báo).
- `inline` prop cho embed — lý do kỹ thuật rõ ràng (CSS scoping `.shb-embed` lúc build, modal
  render ngoài gốc widget sẽ mất style). `EmbedChat.tsx:245` gọi `<CustomerGuaranteesBar inline />`
  — xác nhận mục 4 (embed cùng hành vi) qua code.
- `useApi()` từ `ApiContext` (per-root, T27-2) — widget nhúng dùng đúng apiBase/token của chính nó,
  không lẫn config app chính.

## Đo browser thật (nối tiếp phiên T28-6, cùng ca)

**Mục 1 — chat không bị che:** đo `getBoundingClientRect()` thật: `msgArea.bottom=569` <
`composer.bottom=616` < `bar.top=644` — xếp chồng dọc rõ ràng, bar nằm HẲN dưới composer, không đè
lên vùng tin nhắn/ô nhập. PASS.

**Mục 2 — dòng nhỏ độc lập API:** xác nhận qua đọc code (JSX tĩnh, API lazy-load) — không cần đo
runtime riêng vì cấu trúc code đã LOẠI TRỪ khả năng phụ thuộc. Đo thêm cho chắc: bar text
"Trợ lý làm việc trong giới hạn ngân hàng cho phép · Xem cam kết an toàn" hiện đúng NGAY CẢ KHI
`window.fetch` đã bị patch trả `wording_status:'draft'` từ trước đó (patch chưa từng được gọi tới
lúc bar render — đúng thiết kế lazy). PASS.

**Mục 3 — modal đủ 6 câu byte-exact khi approved:** gỡ patch, reload, mở modal → `.cgm__item` × 6,
nội dung khớp đúng 6 câu đã xác nhận ở T28-6 mục 3 (cùng nguồn `/api/agent-surface/customer`,
`wording_status='approved'` thật). PASS.

**Mục 5 — wording_status draft → modal hiện câu lỗi-tải:** patch fetch trả `draft` kèm câu bẫy →
mở modal → `.cgm__error[role="alert"]` = đúng `LOAD_ERROR`, **0 câu thật/câu bẫy nào lộ**
(query trực tiếp `modal.textContent`, không chỉ quét `body.innerText`). PASS — gộp chung bằng
chứng với T28-6 mục 7 (cùng 1 phép đo).

**Mục 4 — embed cùng hành vi:** xác nhận Ở TẦNG CODE (mục "Đọc code" trên) — CHƯA tự tay mở widget
nhúng thật để đo browser (hết thời gian trong phiên này, ưu tiên đo path chính trước). Đánh dấu
**UNVERIFIABLE-BẰNG-BROWSER** cho riêng phần embed, sẽ đo khi FE báo DONE chính thức hoặc lượt sau.

## Bonus — byte-exact dòng nhỏ (script Python, không đọc mắt)

`BAR_TEXT + ' · ' + BAR_LINK` == `'Trợ lý làm việc trong giới hạn ngân hàng cho phép · Xem cam kết
an toàn'` → **True**. Khớp tuyệt đối với câu team-lead gửi trong lệnh dispatch T28-11.

## VERDICT CUỐI: PASS 5/5 mục PREP + 2 mục mới (fetch-lazy, backdrop-fix) — T28-11 ĐÓNG

Mục embed (trước đây UNVERIFIABLE) nay ĐÃ ĐÓNG bằng widget nhúng thật (`embed-demo.html`, bundle
build mới) — dòng nhỏ + hộp hoạt động đúng, backdrop không tràn ra host (đo hình học + screenshot),
fetch lazy đúng số lần, nhánh lỗi giữ dòng nhỏ + không lộ nội dung. 1 ghi nhận nhẹ (focus-trap chưa
đầy đủ) — chấp nhận, không chặn.

Chưa phải báo cáo chính thức (FE chưa báo DONE T28-11) — khi có tin DONE sẽ đóng nốt mục embed
bằng browser thật + đối chiếu byte-exact 2 chuỗi bar-text với bản team-lead chốt.
