# T28-1 — Quét UI/UX toàn flow (QUÉT, CHƯA SỬA)

**Người quét:** frontend · **Ngày:** 2026-08-25 · **Môi trường:** Chrome thật, `http://127.0.0.1:5555`,
backend thật `:8888`, mock OFF.
**Ràng buộc lượt này:** chỉ ĐỌC — không tạo ca, không gửi tin nhắn, không quyết phiếu (tránh giẫm
tester đang đo perf). Trạng thái nào không dựng lại được nếu không ghi DB thì ghi thẳng là
**CHƯA QUÉT ĐƯỢC**, không đoán.

**Mức:** `P1` chữ đè / vỡ layout / không đọc được / lộ thứ không được lộ · `P2` khó hiểu, jargon nội
bộ lọt ra màn khách · `P3` thẩm mỹ.

---

## Tình trạng phủ

| Flow | Trạng thái |
|---|---|
| KHÁCH (login → chat → canvas/bảng việc) | ✅ quét |
| EMBED (trang host demo) | ✅ quét |
| ADMIN Tower (8 tab) | ✅ quét ở bề rộng 1272 |
| Responsive (breakpoint bề rộng) | ⛔ **KHÔNG KIỂM ĐƯỢC ở môi trường này** — xem "Vùng mù" |
| Trạng thái cần GHI DB (đang gửi · bubble streaming · "đội đang xử lý" · lỗi giữa lượt · badge phiếu mới) | ⏸ **CHƯA QUÉT ĐƯỢC** — chờ cửa sổ ghi (team-lead đã duyệt trước) |

---

## P1 — phải sửa

### P1-1. Màn KHÁCH hiện chữ nội bộ `[[WORDING-PENDING…]]`, to nhất màn hình
- **Màn:** Workspace, cửa khách (`khach-demo@example.test`, role=`customer`).
- **Vấn đề:** ngay đầu cột chat, hai dòng chữ đỏ cỡ lớn:
  `[[WORDING-PENDING: tiêu đề khu vực này]]`
  `[[WORDING-PENDING: câu báo lỗi khi không tải được lời hứa — team-lead soạn]]`
  Đây là **giàn giáo nội bộ lọt thẳng ra mặt người dùng cuối**, và nó là phần tử nổi bật nhất màn.
- **Nguyên nhân (đo được, không suy):** `GET /api/agent-surface` với role `customer` → **HTTP 403
  `forbidden`** → `CustomerGuarantees` rơi vào nhánh lỗi; mà cả tiêu đề lẫn câu lỗi của nhánh đó
  đến giờ vẫn là placeholder chưa soạn.
  → Đúng **blocker đã báo từ S23**: khối "lời hứa" của khách gọi endpoint **admin-only**; hướng đã
  chốt là làm endpoint riêng cho khách, nhưng chưa có ⇒ khách **luôn** thấy nhánh lỗi này.
- **Kèm theo:** khối đó mang `role="alert"` ⇒ trình đọc màn hình cũng đọc placeholder lên.
- **CẬP NHẬT — đã đo lại, nhẹ hơn tưởng nhiều:** endpoint khách **ĐÃ CÓ và ĐÃ CHẠY**. Gọi bằng
  chính phiên khách đang mở:
  ```
  GET /api/agent-surface/customer   (role=customer) → HTTP 200
  keys: generated_at · wording_status · guarantees[6]
  guarantees[0].claim_vi = "Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức
  500 triệu được duyệt ngay theo phân cấp ngân hàng quy định; từ 500 triệu trở lên luôn có nhân
  viên ngân hàng xem xét và phê duyệt."
  ```
  ⇒ **Câu chữ thật đã có đủ 6 lời hứa, KHÔNG còn placeholder.** Component `CustomerGuarantees` chỉ
  đang gọi **nhầm endpoint** (bản admin) nên ăn 403 rồi rơi vào nhánh lỗi.
- **Đề xuất 1 dòng:** trỏ `CustomerGuarantees` sang `/api/agent-surface/customer` (đổi 1 lời gọi
  + đọc `guarantees[].claim_vi`); 2 chuỗi placeholder còn lại chỉ là câu tiêu đề + câu-lỗi-tải,
  team-lead soạn nốt.
- **Mức công:** FE 1 lời gọi, không cần backend làm gì thêm.

---

## P2 — khó hiểu / jargon lọt ra màn khách

### P2-1. Màn KHÁCH lộ tên model + CHI PHÍ — và không chỉ một dòng, mà CẢ BẢNG
> Cân nhắc nâng lên **P1**: đây không phải chữ khó hiểu, mà là **số liệu vận hành nội bộ của ngân
> hàng hiển thị cho chính người đi vay**. Người quét để P2 theo đúng thang đã định (không vỡ layout,
> vẫn đọc được), nhưng đề nghị team-lead chấm lại mức khi xếp ưu tiên.

- **Màn A — dưới mỗi bong bóng trả lời (cửa khách):**
  `⚙ claude-haiku-4-5-20251001,claude-sonnet-5 · ⏱ 12.6s · 💰 $0.02 ước tính · 🔢 8K token`
- **Màn B — panel phải, tab `Công việc` (cửa khách):** nguyên một bảng đo nội bộ:
  - `Chi phí & token cả ca — 💰 $0.02 ước tính · 8K token`
  - `Token theo loại`: thanh chia `Input 2 · 0% · Output 849 · 10% · Cache đọc 6K · 78% · Cache tạo 973 · 12%`
  - `Tool-call nhiều nhất trong ca` (thuật ngữ máy nguyên bản: "tool-call")
- **Vì sao:** khách đi vay không dùng được tên model / số token / tỉ lệ cache; **và chi phí suy luận
  là con số nội bộ của ngân hàng** — để khách thấy "câu trả lời của tôi tốn $0.02" là thứ không ai
  chủ đích muốn. Đúng ý de-jargon PR-9.
- **Đề xuất 1 dòng:** ẩn TOÀN BỘ cụm chi phí/token/tool-call ở persona `customer` (giữ nguyên cho
  admin/RM), thay tab `Công việc` bằng phần sản phẩm công việc thuần nghiệp vụ.

### P2-2. Ô chọn model đứng cạnh ô nhập của KHÁCH
- **Màn:** Workspace khách, cạnh ô nhập: `haiku · claude-cli`.
- **Vấn đề:** khách không có ngữ cảnh để chọn model, và cũng không nên chọn.
- **Đề xuất 1 dòng:** ẩn `ModelSelect` với persona `customer`.

### P2-3. Widget nhúng mặc định theo theme MÁY, không theo trang host
- **Màn:** trang host demo (nền sáng `rgb(238,234,226)`) mà widget nền tối `rgb(26,25,23)`.
- **Vấn đề:** mặc định `theme:'auto'` = theo máy người xem ⇒ trên trang host sáng vẫn có thể ra
  widget tối, nhìn như lỗi nhúng. (Tester đã nêu như quan sát ở S24; đây là lần thấy tận mắt.)
- **Đề xuất 1 dòng:** `EMBED.md` khuyến nghị host truyền `theme` khớp trang mình; trang demo truyền
  `theme:'light'` làm mẫu.

---

## P3 — thẩm mỹ

### P3-1. Dark mode: khung 3D bên phải vẫn sáng trắng
- **Màn:** Workspace, panel phải (`Đội làm việc`), khi app ở chế độ tối.
- **Vấn đề:** cả app đã tối, riêng khung 3D còn nền sáng → mảng chói giữa nền tối.
- **Ghi chú:** giữ 3D là chủ ý của sếp — đây chỉ nói **nền của nó chưa theo theme**, không đề nghị bỏ 3D.
- **Đề xuất 1 dòng:** cho nền scene 3D đọc token nền theo theme (sáng/tối), giữ nguyên mọi thứ khác.

---

---

## ADMIN Tower — 8/8 tab, KHÔNG tìm thấy lỗi P1 ở bề rộng 1272

Quét bằng **bộ dò đo số trên DOM**, không nhìn ảnh (ảnh chụp trang Tower hay timeout ở môi trường
này, và mắt thường không bắt được đè-nhau 6px — chính loại lỗi tester từng bắt ở S23).

Bộ dò đo 3 thứ mỗi tab: (1) **chữ đè chữ** — cặp phần tử-lá có ô bao giao nhau >30% chiều cao;
(2) **tràn ngang** — phần tử vượt mép phải viewport hoặc `scrollWidth > clientWidth` mà
`overflow-x: visible`; (3) trạng thái **rỗng/lỗi** đang hiện.

| Tab | Chữ đè | Tràn ngang | Ghi chú |
|---|---|---|---|
| Tổng quan | 0 | 0 | — |
| Bảng khai quyền | 0 | 0 | — |
| Audit câu chuyện | 0 | 0 | empty-state đúng: "Chưa tra cứu — nhập mã ở trên rồi bấm Tra cứu (hoặc Enter)." |
| Hàng chờ duyệt (26) | 0 | 0 | — |
| Hồ sơ + lý do AI | 0 | 0 | — |
| Nhật ký tool | 0 | 0 | — |
| Trạng thái đội | 0 | 0 | — |
| So sánh 1 vs đội | 0 | 0 | — |

**Kết luận:** ở bề rộng 1272, Tower **sạch** — không có P1/P3 layout nào. Đây là kết quả ÂM TÍNH có
giá trị (bộ dò có bắt được lỗi thật: nó chính là phép đo đã dùng để xác nhận cú sửa đè-6px ở S23).

---

## Vùng mù — nói rõ để đừng ai đọc nhầm thành "đã kiểm và ổn"

### ⛔ Responsive breakpoint: KHÔNG kiểm được ở lượt này
- Gọi `resize_window` báo **thành công**, nhưng đo lại thì `window.innerWidth` vẫn **1272** và
  `window.outerWidth = 0` ⇒ viewport **không hề đổi**. Trình duyệt ở môi trường này render ở bề
  rộng cố định.
- ⇒ Mọi kết quả "responsive ổn" nếu báo ra sẽ là **đo sai đối tượng**. Không báo.
- App **CÓ** breakpoint thật (đọc CSS): `1440 · 1200 · 1180 · 900 · 860 · 720 · 640 · 560`
  (`App.css`, `ControlTower.css`, `Canvas.css`, `StatsOverview.css`, `AssessmentsView.css`,
  `ChartBlock.css`, `Landing.css`, `SuggestedChips.css`, `FormCard.css`).
- **Đề xuất 1 dòng:** kiểm breakpoint bằng tay trên máy có cửa sổ đổi được, hoặc thêm bước đo
  responsive vào preflight — đừng để nó rơi vào vùng "không ai kiểm" như vụ `npm run build`.

### ✅ Nhóm trạng thái động — ĐÃ QUÉT (cửa sổ ghi, team-lead mở)
Chạy 1 lượt thật (câu hỏi thẩm định C001, 2 sub Credit+Legal) + 1 lượt ép hỏng. Kết quả ở mục
"Trạng thái động" bên dưới. Debris đã tạo ghi ở cuối file.

---

---

## Trạng thái động (cửa sổ ghi) — 1 lượt thật + 1 lượt ép hỏng

### P2-4. Ô nhập mở lại TRƯỚC khi đội làm xong — hai tín hiệu trên cùng màn nói ngược nhau
- **Đo được** (ổn định qua 4 mẫu, ~10s): header ghi `Đội đang xử lý…`, bảng việc còn
  `Pháp chế · chờ`, **nhưng** `ô nhập disabled=false` và **nút gửi bật** ngay khi gõ chữ vào
  ⇒ **gửi tiếp được giữa lúc đội đang chạy**.
- Lúc VỪA bấm gửi thì ô nhập CÓ khoá (`disabled=true`) — tức khoá có, nhưng **nhả sớm**: `busy` tắt
  theo `conversation.status` rời `running`, trong khi sub vẫn còn việc.
- **Vì sao đáng sửa:** người dùng đọc "Đội đang xử lý…" mà ô nhập vẫn mời gõ → không biết gửi tiếp
  là được phép hay sẽ phá lượt đang chạy. Đây là **câu hỏi thiết kế**, không phải lỗi hiển nhiên:
  cho gửi tiếp cũng hợp lý (hỏi bồi), nhưng lúc đó **header không nên nói đội đang bận**.
- **Đề xuất 1 dòng:** chọn MỘT trong hai — khoá ô nhập theo `teamWorking` (không phải `busy`), hoặc
  giữ mở nhưng đổi chữ header thành trạng thái cho phép hỏi tiếp.

### P3-2. Header trạng thái TRỄ so với thực tế (tự lành, không kẹt)
- Sau khi **cả 2 sub đã `✓ xong`** và câu trả lời tổng hợp đã hiện đủ, header vẫn ghi
  `Đội đang xử lý…` — đo 3 mẫu ở **+4s / +8s / +12s** đều còn; lần đo sau đó đã về `Sẵn sàng`.
- **Đối chiếu nguồn:** server lúc đó trả `status = idle`, `tasks = credit:done, legal:done`
  ⇒ đây là **độ trễ phía hiển thị**, không phải server còn chạy. (Kiểm nguồn trước khi đổ cho UI.)
- **Không phải kẹt vĩnh viễn** — nói rõ để đừng ai đọc quá lời.
- **Đề xuất 1 dòng:** cho header bám `tasks` đã terminal + `status` thay vì chờ riêng một tín hiệu.

> ## ❌ RÚT LẠI — P3-2 LÀ PHÁT HIỆN SAI. Người bắt: chính tao. Ngày 2026-08-25 (T28-8).
>
> Tao đã **tái hiện đúng con số 12s** bằng cách đo liên tục 1 mẫu/giây trên trình duyệt (không phải
> vài lát cắt rời), và cái 12 giây đó **KHÔNG phải độ trễ hiển thị — đội thật sự đang làm việc**:
>
> ```
> 41.1s  sub Tín dụng → ✓ xong   | header "Đội đang xử lý…" | ô nhập KHOÁ
> …      (12 giây)                | y nguyên
> 53.1s  header → "Sẵn sàng"      | ô nhập mở
> ```
> Đối chiếu DB: message assistant thứ hai được ghi lúc **00:37:31**, đúng mốc 53s — tức **MAIN chạy
> LƯỢT THỨ HAI** (tổng hợp kết quả sub) trong đúng khoảng 41→53s. Backend bắn `conversation.status
> = running` khi mở lượt đó và `idle` khi đóng (`orch/main_session.py:450,473`). Header nói "đang
> xử lý" là **ĐÚNG SỰ THẬT**.
>
> **Vì sao lần đầu tao kết luận sai:** tao so **hai phép đo ở hai thời điểm khác nhau** trên một đại
> lượng **dao động** (`status` nhảy running ↔ idle giữa các lượt). Một cú `curl` bắt trúng khe `idle`
> giữa hai lượt, rồi tao đem so với ảnh màn hình chụp trong khe `running` → ra kết luận "hiển thị
> trễ". Bài học ghi vào bộ nhớ role: **đại lượng dao động thì phải đo CÙNG LÚC hoặc đo LIÊN TỤC;
> hai lát cắt lệch giờ không chứng minh được lệch trạng thái.**
>
> **Hệ quả:** không sửa gì cho P3-2. Đề xuất "cho header bám tasks terminal" ở trên **là sai và
> nguy hiểm** — làm thế thì header sẽ báo "xong" trong lúc MAIN còn đang viết câu trả lời tổng hợp.

### ✅ Lỗi giữa lượt — XỬ ĐÚNG, không cần sửa
Ép hỏng thật (ca dùng provider `local`, `has_key=false`) → server `failed`. Trên màn:
- header đổi thành **`Lỗi`**;
- trong khung chat có bong bóng tiếng Việt rõ ràng, **có hướng dẫn làm gì tiếp**:
  *"Hệ thống gặp lỗi khi xử lý, anh/chị gửi lại tin nhắn để tiếp tục."*
- không jargon, không mã lỗi trần, không im lặng. **Ghi lại như điểm ĐẠT**, để phase 2 khỏi "sửa" nhầm.

### ✅ Khoá lúc gửi — ĐÚNG
Ngay sau khi bấm gửi: ô nhập `disabled=true`, nút gửi khoá, header đổi `Đội đang xử lý…` — không có
cửa sổ nào cho double-send tức thời.

---

## Debris tạo trong cửa sổ ghi (không tự xoá — dữ liệu chung)
| Ca | Mục đích |
|---|---|
| `Ca mới` (`72040e3e…`) | 1 lượt thẩm định thật để soi streaming/task badge/trạng thái |
| `T28-1 debris — ep loi giua luot` (`b661f2e7…`, provider `local`) | ép lượt hỏng để soi trạng thái lỗi |

---

## Ghi chú phương pháp

- Mọi con số/chuỗi trong file này lấy từ **DOM + response thật**, không phải đọc từ ảnh chụp.
  Nguyên nhân P1-1 xác nhận bằng `GET /api/agent-surface` → 403 tại đúng phiên khách đang mở.
- Phần Tower và các trạng thái cần ghi DB **cố ý để trống**, không suy diễn. Sẽ bổ sung khi có cửa sổ.
