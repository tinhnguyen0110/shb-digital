# T28-11 — cam kết: khối 6 câu che chat → dòng nhỏ dưới ô nhập + hộp mở ra

Ngày 2026-08-25 · frontend · lệnh sếp qua team-lead (S28 phase 2).

## Làm gì (đủ 6 ý dispatch)

| ý | yêu cầu | trạng thái |
|---|---|---|
| 1 | bỏ khối 6 câu ở đầu cột chat | ✅ `.cg__list/.cg__title` không còn tồn tại trên DOM |
| 2 | dòng nhỏ muted dưới ô nhập, vế sau là link | ✅ `Trợ lý làm việc trong giới hạn ngân hàng cho phép · Xem cam kết an toàn` (11px, `--faint`) |
| 3 | bấm → hộp hiện ĐỦ 6 câu nguyên văn, tiêu đề `Cam kết an toàn của trợ lý`, giữ logic fetch/lỗi/`wording_status` | ✅ |
| 4 | nhánh lỗi: dòng nhỏ VẪN hiện, câu lỗi chỉ trong hộp | ✅ **đo trên trình duyệt** (xem §2) |
| 5 | áp cho cả widget nhúng | ✅ `<CustomerGuaranteesBar inline />` |
| 6 | bỏ `role="alert"` khỏi đường-hiện-mặc-định, giữ trong hộp lỗi | ✅ |

Dữ liệu vẫn từ `GET /api/agent-surface/customer`, giữ nguyên **fail-closed** theo `wording_status`
(amendment T28-6). Component đổi tên `CustomerGuarantees` → **`CustomerGuaranteesBar`** cho khớp
vai trò mới. Đổi luôn `conversationApi` module-global → **`useApi()`** (per-root, S27 T27-2): trong
widget nhúng, dòng này phải bắn theo `apiBase`/`token` CỦA CHÍNH WIDGET, không phải cấu hình toàn cục.

**Gọi API LÚC MỞ, không lúc mount.** Dòng nhỏ không cần dữ liệu để hiện (ý 4), nên nạp sẵn cho mọi
khách chỉ để phục vụ số ít người bấm là phí một request mỗi lần vào màn. Mở lại lần 2 không gọi lại.

## 1. App — Chrome, phiên khách thật

- Khối cũ biến mất; khung chat cao **432px** (trước bị khối 6 câu ăn ~270px đầu cột).
- Dòng nhỏ nằm **dưới** `.composer` (đo bằng bounding-rect: `bar.top ≥ composer.bottom`).
- Bấm → hộp `role="dialog"`, tiêu đề đúng, **6 câu**, tiêu điểm nhảy vào hộp; Esc / ✕ đóng, tiêu
  điểm trả về nút vừa bấm.
- Đường hiện mặc định **không có** `role="alert"`.
- Console: **0 lỗi / 0 cảnh báo** sau load + mở/đóng.

## 2. Nhánh lỗi — lần này ĐO ĐƯỢC TRÊN TRÌNH DUYỆT (T28-6 chỉ khoá được bằng test)

Vì fetch nay chạy **lúc bấm**, chặn được endpoint mà không cần reload (reload sẽ xoá stub — đúng
lý do lần trước tao không dựng được cảnh này).

```
chặn riêng /api/agent-surface/customer → reject
→ dòng nhỏ TRƯỚC khi mở : có
→ dòng nhỏ SAU khi lỗi   : CÒN NGUYÊN   ← đây mới là thứ ý 4 đòi
→ trong hộp              : "Chưa tải được nội dung cam kết…" (role="alert")
→ số câu cam kết lọt ra  : 0
```
Đã gỡ chặn và kiểm lại `fetch` thật trả **200** — không để lại rác trong tab.

## 3. Widget nhúng — và MỘT BUG BẮT ĐƯỢC NHỜ ẢNH CHỤP

Đo trên **bundle đã build**: dòng nhỏ nằm trong `.shb-embed`, style scoped ăn đúng (11px, muted);
bấm → hộp mở, 6 câu. CSS trong bundle đều bị bọc `.shb-embed ` (`grep`: 0 rule trần lọt ra).

**Bug suýt lọt:** bản đầu, lớp phủ `position:absolute; inset:0` **tràn kín TRANG HOST** — widget
làm mờ nguyên trang của đối tác, hộp nổi giữa màn hình host. Nguyên nhân: `.shb-embed` **không**
`position:relative`, nên `inset:0` rơi về khối chứa ban đầu = viewport. Đã vá tại `embed/embed.css`.

⚠️ **Phép đo bằng JS KHÔNG bắt được lỗi này**: `bd.closest('.shb-embed')` trả `true` — về mặt DOM
lớp phủ NẰM TRONG widget, chỉ có hình học là tràn ra. Ảnh chụp mới lộ. Sau khi vá, đo lại bằng
bounding-rect (thứ đúng để hỏi): backdrop `21,227 458×558` nằm gọn trong widget `20,226 460×560`.
**Bài học: "nằm trong DOM" ≠ "nằm trong khung hình" — hỏi câu nào thì phải đo đúng đại lượng ấy.**

## 4. Test
`CustomerGuarantees.test.tsx` viết lại: **12 test**. Giữ mọi điều-phải-đúng cũ (endpoint khách ·
không `WORDING-PENDING` · fail-closed + ca lạ/thiếu + chứng dương · không lộ chi tiết nội bộ) và
thêm cho hình dạng mới: dòng nhỏ luôn hiện · **chưa bấm thì không gọi API** · dòng nhỏ sống sót qua
lỗi API · Esc/✕ đóng · mở lại không gọi API lần nữa.

Suite: **472/472 pass, exit 0**. Typecheck sạch. `npm run build` + `build:embed` OK.
