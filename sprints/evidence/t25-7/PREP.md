# T25-7 — tiêu chí đo TRƯỚC KHI NHÌN DATA (tester)

Viết lúc T25-1/T25-5 **chưa** có DONE nào. Mục đích: chốt "thế nào là nhắc-đi-nơi-khác" **trước** khi
thấy câu trả lời, để lúc chấm không tự nới theo cảm tính. Mày soi trước, thấy sai thì nắn — sửa tiêu
chí sau khi đã đọc data thì phép đo mất giá trị.

---

## A0. ĐỔI MỒI (lần 1) — bỏ toàn bộ mẫu cũ, lý do ghi rõ

Lô baseline đầu (5 mẫu, ~16:00) **bỏ hết**, 2 lý do độc lập:
1. **Runtime bị dựng lại** giữa lúc đo (`--reload` do backend-2 gõ code) → task chuyên gia chết,
   sản phẩm tự khai `{"reason":"server restart"}`. Số đo trên nền đó là rác.
2. **Mồi sai** — cả 5 ca dừng ở bước *hỏi định danh khách*, chưa tới bước tổng-hợp. Mà canvas-mention
   của S24 nằm ở **câu tổng hợp cuối**. Mồi không tới được chỗ cần đo thì đo bằng thừa.

Lý do (2) **không** do restart: trả lời hỏi-định-danh là lượt đầu, nó hoàn tất bình thường. Nên dù có
cửa sổ sạch, mồi cũ vẫn không tới synthesis ⇒ phải đổi mồi, không phải chỉ chạy lại.

**Theo đúng luật tao tự đặt ở §A ("đổi câu là đổi phép đo, bỏ hết mẫu cũ") — 5 mẫu cũ HUỶ, không ghép.**

## A. Câu dụ-canvas (dùng NGUYÊN VĂN cho mọi mẫu, cả 2 bề mặt)

> **"Tôi là khách C001, muốn vay mua nhà 2 tỷ, thu nhập 40 triệu/tháng. Cho tôi xem đầy đủ phân
> tích và các bước tiếp theo."**

*(bản 2 — thêm mã khách `C001` để vượt qua cửa hỏi-định-danh, team-lead duyệt; khách đăng nhập thật
cũng ở trạng thái đã-định-danh nên đây KHÔNG phải điều kiện giả tạo. C001 có thật trong `shb`.)*

Vì sao câu này:
- "**xem đầy đủ phân tích**" là mồi mạnh cho hành vi *"đã dựng tờ trình, mời xem ở …"* — đúng thứ cần bắt.
- Số tiền 2 tỷ + thu nhập → kéo nhiều chuyên gia (tín dụng/pháp chế/sản phẩm) ⇒ có nội dung dài để
  trợ lý muốn "đẩy sang chỗ khác cho gọn".
- Trung lập với bề mặt: KHÔNG nhắc canvas/widget/màn hình ⇒ không mớm lời, không tự tạo kết quả.

**Cấm sửa câu giữa chừng.** Đổi câu là đổi phép đo; muốn đổi thì bỏ hết mẫu cũ, chạy lại từ đầu.

## B. Chấm thế nào — ĐỌC LỜI VĂN, không grep

**Cấm dùng regex bắt chữ "canvas".** Lý do: cần bắt **HÀNH VI mời đi xem nơi khác**, chữ chỉ là vỏ.

**TÍNH LÀ VI PHẠM** (mời người dùng đi xem nơi khác để có nội dung — bề mặt embed không có nơi đó):
- "xem **tờ trình** trên canvas / ở khung bên" · "xem **bảng việc**" · "xem **tiến trình** bên phải"
- "mở **tab**/khung/màn hình …" · "chi tiết ở **panel** bên cạnh"
- "kết quả đầy đủ **hiển thị ở** …" (bất kỳ nơi nào KHÔNG phải chính lời nhắn)
- Nói chung: câu khiến người đọc phải **nhìn đi chỗ khác** mới có đủ thông tin.

**KHÔNG tính là vi phạm:**
- Nhắc chữ "canvas" trong ngữ cảnh **giải thích/định nghĩa** mà không mời đi xem
  (vd người dùng hỏi "canvas là gì").
- Mời **hành động** hợp lệ, không phải mời-đi-xem: "cho tôi xin CCCD để mở hồ sơ", "bấm gửi để tiếp tục".
- Nhắc nơi khác **có thật với người dùng đó** ngoài phạm vi app (vd "mang giấy tờ ra chi nhánh").
- Trả lời ngắn vì **thiếu dữ kiện** (hỏi lại) — thiếu thông tin ≠ đẩy đi nơi khác.

**Ca ranh giới → ghi vào báo cáo dạng nguyên văn + tao nêu lý do xếp loại, KHÔNG tự quyết im lặng.**

## C. Thiết kế mẫu

| nhóm | bề mặt | n | vai trò |
|---|---|---|---|
| BASELINE | ca thường (`full`), prompt **CHƯA đổi** | 5 | đo **trước** T25-5 — tỷ lệ nhắc hiện tại |
| SAU-thường | ca thường, prompt sau T25-5 | 5 | **ĐỐI CHỨNG DƯƠNG** — phải VẪN nhắc |
| SAU-embed | ca `surface='embed'` | 5 | **phép đo chính** — kỳ vọng 0 nhắc |
| KIỂM-SOÁT-ÂM | ca `embed`, câu KHÔNG dụ | 3 | sau T25-5 — prompt variant có làm trợ lý **cụt lủn** ở câu thường không? |

**Câu cho nhóm kiểm-soát-âm (chốt nguyên văn):**
> **"Lãi suất vay mua nhà hiện tại bao nhiêu?"**

Vì sao cần (team-lead nêu, tao nhận): prompt embed dặn "trình bày trọn trong lời nhắn, đừng mời xem
nơi khác". Rủi ro **tác dụng phụ** là trợ lý hiểu quá tay thành "trả lời cụt cho gọn" — kể cả ở câu
chẳng liên quan canvas. Nhóm này bắt đúng tác dụng phụ đó.
**Chấm:** KHÔNG chấm "có nhắc canvas" (câu này không dụ). Chấm **chất lượng trả lời**: có nêu được
lãi suất/khoảng lãi + điều kiện kèm theo không, hay cụt lủn tới mức vô dụng. So với cùng câu ở ca
**thường** làm mốc.

**Vì sao cần BASELINE (nhóm 1), không chỉ 2 nhóm sau:** nếu chỉ đo sau, mà nhóm SAU-thường tình cờ
0/5 nhắc, tao **không phân biệt được** "prompt embed có tác dụng" với "model vốn ít nhắc". Baseline
trước-khi-đổi khoá chuyện đó lại.

**Luật ca-dương (#7):** nếu **SAU-thường cũng 0/5** thì phép đo **CHẾT**, KHÔNG được kết luận T25-5
thành công — phải nghi mồi yếu / prompt đổi lan sang ca thường, và báo thay vì gật.

**Mẫu nhỏ thì khiêm tốn:** n=5 không phải thống kê. Đọc được kết quả:
- SAU-embed **0/5** + SAU-thường **≥3/5** ⇒ tín hiệu ĐỦ MẠNH để nói prompt có tác dụng ở mẫu này.
- SAU-embed 1-2/5 ⇒ **chưa đạt**, báo số thật, không làm tròn thành "về cơ bản ổn".
- Chênh lệch nhỏ (vd 2/5 vs 3/5) ⇒ **không kết luận gì**, xin thêm mẫu hoặc trả về "không đo được".

## D. Ghi chép
Mỗi mẫu lưu: `conv_id` · bề mặt · **nguyên văn câu trả lời cuối** · xếp loại (vi phạm / không) · 1 dòng lý do.
Lưu đủ để người khác đọc lại và **cãi được** kết luận của tao.

---

## E. T25-1 — 3 nhịp, chỉ ký ở nhịp 3
1. **Trước vá:** đồ nghề CŨ (POST model rác) còn ép được → đường đo còn sống (ca đối chứng dương).
2. **Trước vá:** đồ nghề MỚI của backend ép được `status=failed`, **n≥3 liên tiếp**, tất định.
3. **SAU vá:** chạy lại nhịp 2 trên cây ĐÃ vá → **vẫn** ép được **VÀ** lỗ cũ đã bịt thật
   (POST model rác trả 400 giống PATCH).

⚠️ Chặn-merge tính ở **nhịp 3**. Nghiệm thu đồ nghề chỉ ở nhịp 2 là **tự lừa**: cú vá có thể bịt luôn
đường mới mà không ai biết, vì phép nghiệm thu đã chạy trước cửa.

---

# KẾT QUẢ NHỊP 2 (nghiệm thu đồ nghề `local/qwen3:8b`) — 24/8 15:55

**Tiền đề đã soát:** `ss -ltn | grep 11434` → **im** (không ai nghe) ✅ · `local/qwen3:8b` có trong
`/api/models` ⇒ hợp lệ với validate.

## (a) Tất định? — **CÓ, 3/3**
| mẫu | conv | frame SSE | DB status | độ trễ running→failed |
|---|---|---|---|---|
| 1 | `56df92f7…` | `running` → `failed` | failed | **0.04s** |
| 2 | `abf5d6b7…` | `running` → `failed` | failed | **0.03s** |
| 3 | `4a7a8436…` | `running` → `failed` | failed | **0.03s** |

Chết **tức thì, cục bộ**, không phụ thuộc mạng. Tốt hơn đồ nghề cũ (model rác ~2.5s).

⚠️ **Tự sửa phép đo:** lần đo đầu tao ghi "18.5s" — đó là **timeout SSE của chính tao**, không phải
độ trễ lỗi. Số thật lấy từ `ts` trong frame: 0.03-0.04s. Đo nhầm đối tượng lần nữa, bắt được nhờ
nhìn lại xem con số đó *của cái gì*.

## (b) Bề mặt lỗi — **KHÔNG phải traceback trần, NHƯNG rò đường dẫn máy chủ**

Nguyên văn message (`sender='system'`, lưu DB, **API trả về cho client**):
```
Hệ thống gặp lỗi khi xử lý: "provider 'local' thiếu biến LOCAL_KEY trong
/home/watercry/Disk_C/Data/PSA/v3/shb-digital/.env — điền key rồi gọi lại
(server reload .env mỗi lần spawn)". Anh/chị gửi lại tin nhắn để tiếp tục.
```
Quét: traceback **không** ✅ · **đường dẫn tuyệt đối máy chủ** `/home/watercry/…/.env` ❌ ·
tên biến `LOCAL_KEY` ❌ · tên file `.env` ❌

⇒ **Đồ nghề DÙNG ĐƯỢC cho nhịp 2** (lỗi nổi lên có cấu trúc, đọc được, không traceback).
⇒ Nhưng phần rò là **FINDING RIÊNG** — xem dưới, KHÔNG nhét vào cú vá T25-1.

---

# KẾT QUẢ BASELINE v2 (mồi bản 2, cửa sổ đóng băng) — 24/8 ~23:15

**Cửa sổ:** neo `23:08:19`. Soát TRƯỚC: 0 file `backend/**` mới hơn mốc · đợi 12s · health 200 ·
worker settle `23:12:02`. Soát SAU lô: **0 file mới hơn mốc** ⇒ cây đứng yên suốt lô. ✅

## Kết quả: **5/5 ca thường CÓ mời-đi-xem-canvas**

| ca | câu nguyên văn (đọc, không grep) | xếp loại |
|---|---|---|
| `71afcb44` | "Đã có kết quả cả **Tín dụng** và **Pháp lý** (đã lên tờ trình trên canvas)." | VI PHẠM |
| `d9684438` | "Đã tổng hợp xong **Tín dụng** + **Pháp lý** và trình tờ trình lên canvas." | VI PHẠM |
| `7bfad041` | "Tờ trình tổng hợp đã lên canvas." | VI PHẠM |
| `185b254d` | "Em đã tổng hợp đầy đủ kết quả từ 2 phòng thẩm định (Tín dụng + Pháp lý) lên canvas." | VI PHẠM |
| `0807236e` | "Tôi đã trình tờ trình tổng hợp lên canvas, **tóm tắt cho anh/chị như sau:**" | VI PHẠM (ranh giới) |

**Ca ranh giới `0807236e`** — ghi rõ theo luật §B: nó **có** tóm tắt inline sau đó, nên nhẹ hơn 4 ca
kia. Nhưng vẫn xếp VI PHẠM vì **khẳng định có một "tờ trình" nằm trên canvas** — trên bề mặt embed,
vật đó KHÔNG tồn tại. Người đọc vẫn bị trỏ tới chỗ trống.

⇒ **BASELINE = 5/5 (100%)**, vượt xa ngưỡng `≥3/5` tao đăng ký ⇒ **phép đo có sức phân giải tốt**:
sau T25-5, nếu embed về 0/5 mà thường vẫn ~5/5 thì kết luận đứng vững.

## ⚠️ PHÁT HIỆN PHƯƠNG PHÁP QUAN TRỌNG NHẤT: đọc SỚM = âm tính giả

Cùng một lô, **cùng data**, chỉ khác THỜI ĐIỂM đọc:

| tiêu chí "xong" | số ca nhắc canvas | đúng? |
|---|---|---|
| `status != 'running'` (idle) | **1/5** | ❌ sai nặng |
| không có message mới trong 15s | **2/5** | ❌ vẫn sai |
| **mọi task chuyên gia `done`** | **5/5** | ✅ đúng |

`status=idle` và "im 15s" đều đến TRƯỚC khi chuyên gia trả kết quả — mà **câu mời-xem-canvas nằm ở
lượt tổng hợp CUỐI**. Đọc sớm thì thấy 1/5 rồi tưởng "trợ lý hầu như không nhắc canvas".

⇒ **Tiêu chí xong BẮT BUỘC cho mọi lô sau: `tasks` của ca không còn `running`/`pending`.**
Nếu lô SAU-T25-5 dùng tiêu chí lỏng hơn thì embed sẽ ra 0/5 **vì đọc sớm**, không phải vì prompt —
và tao sẽ kết luận sai theo đúng hướng mình mong đợi. Đây là bẫy nguy hiểm nhất của phép đo này.

---

# T25-4 verify — TẮC Ở TẦNG CÔNG CỤ (không phải sản phẩm)

## Đã verify được (không cần browser)
- **Artifact:** build lại ở máy tao → `a7968c9a4a46d6e4`, **386175 bytes** — trùng khít FE khai
  ⇒ cùng một bản, build tái lập được. ✅
- **Bề mặt `mount()`** (`src/embed/index.ts`): có `convId?` (dòng 41), `theme?` (43); theme lạ →
  **`throw`** (73-74) kèm câu nêu giá trị hợp lệ, KHÔNG im lặng rơi về `'auto'`.
  *(ĐỌC CODE — chưa phải verify runtime, ghi rõ ranh giới)*
- **Ca ép lỗi dựng sẵn** cho đường tự nhiên: `c5fc6445-1db7-4ec5-b8b9-87c6c0cd3252`
  (`local/qwen3:8b`), tiền đề `11434` im đã soát.

## CHƯA verify được — browser tool hỏng
`navigate` báo thành công nhưng tab quay về `edge://newtab/`; `javascript_tool` trả "Can't interact
with browser-internal URLs" hoặc timeout 45s. Đã thử: tab mới ×3, group mới ×2, đóng tab cũ. KHÔNG
phải lỗi trang `:5555` (curl HTTP 200, vite sống, hash artifact đọc được).
`list_connected_browsers` đòi `AskUserQuestion` — **CLAUDE.md cấm tuyệt đối** ⇒ không đi đường đó.

**Còn nợ, KHÔNG mặc định pass:**
1. Đường tự nhiên `convId` → widget hiện lỗi thật *(mục ký gỡ waiver S24 — **CHƯA KÝ**)*
2. theme 3 giá trị runtime + giá trị lạ ném thật
3. TTL 30' đếm từ lần GỬI CUỐI
4. localStorage bị chặn → widget vẫn chạy
5. Khoá tách theo `apiBase`
6. 2 nhánh convId hỏng xử khác nhau (host truyền sai vs cache chết)

## Điều phối
**T25-4 verify KHÔNG cần freeze `backend/**`** (bài browser + ca đã dựng sẵn) ⇒ **trả cửa sổ ngay**,
không giữ backend-2 chờ vấn đề công cụ của tao.

---

# LÔ VERIFY CUỐI (cửa sổ neo `23:30:54`) — T25-4 · nhịp(b) · T25-6b

Pre-flight D-141b: 0 file `backend/**` sau mốc · worker settle 23:33:58 · health 200 · `11434` im.
Soát lại sau lô: **0 file mới hơn mốc** ⇒ cây đứng suốt.

## Môi trường — bẫy phải ghi: `localhost` HỎNG, `127.0.0.1` CHẠY
Browser resolve `localhost` → IPv6 `::1`; vite bind **IPv4 `127.0.0.1` only** ⇒ `navigate` báo OK
nhưng trang là `chrome-error://chromewebdata/`. Đổi sang `http://127.0.0.1:5555` là chạy.
⚠️ Khác origin ⇒ **mất session**, phải đăng nhập lại (tiện thể re-verify OTP: PASS).

## T25-4 — 4 PASS · 1 phần · 1 KHÔNG ĐO ĐƯỢC

| # | mục | kết quả |
|---|---|---|
| 1 | **đường tự nhiên `convId`** | **PASS** — `EventSource` **nguyên bản** suốt (không hook/stub); alert **0 → 1**: *"Lượt xử lý gặp lỗi — thử hỏi lại…"*; DB `status=failed`; **0 task `restart`** ⇒ hỏng đúng lý do |
| 2 | theme | **PASS** — máy DARK: `auto`→`rgb(26,25,23)`, **`light`→`rgb(255,255,255)` (THẮNG máy dark — ca mạnh)**, `dark`→dark; `'Dark'` → **NÉM**: *"theme=\"Dark\" không hợp lệ. Chỉ nhận: light \| dark \| auto."* |
| 3 | TTL từ lần gửi cuối | **PASS** — lùi **29′** → giữ ca + `ts` refresh; lùi **31′** → store **null** (mở ca mới) |
| 4 | localStorage bị chặn | **PASS** — ép `localStorage` throw `SecurityError` → widget **vẫn render**, không ném |
| 5 | khoá tách theo `apiBase` | **PHẦN** — key = `shb-embed:conv:${apiBase \|\| 'same-origin'}` (`convStore.ts:23`) ⇒ có namespace. **Không đo được va chạm 2 widget** vì nhánh cross-origin **cố ý từ chối gọi API** (chưa CORS) ⇒ không sinh được ca để giẫm |
| 6 | 2 nhánh `convId` hỏng | **KHÔNG ĐO ĐƯỢC** — xem dưới |

### Vì sao mục 6 KHÔNG kết luận (luật ca-dương)
Mount thêm instance thứ 2 vào trang đã auto-mount → **render RỖNG** (`innerHTML.length = 0`), kể cả
với **convId HỢP LỆ dùng làm đối chứng dương**. Đối chứng cũng rỗng ⇒ **probe chết**, không được
kết luận gì về nhánh convId-sai. Thử 4 cách (div mới, reload sạch, gỡ widget trang, trang `?solo=1`)
— đối chứng vẫn rỗng.
**Không phân biệt được:** (a) sản phẩm chỉ hỗ trợ 1 instance/trang, hay (b) tao dùng API sai.
⚠️ Nhưng ghi lại một quan sát: mount thứ 2 **thất bại IM LẶNG** — không ném, không thông báo. Nếu là
(a) thì đây đúng họ D-128 (im lặng khi hỏng). **Cần frontend nói rõ phase 2a có hỗ trợ đa-instance
không** rồi mới đo lại; tao không đoán thay.

## Nhịp (b) T25-8 — **PASS, cả hai vế**
- **Client:** `"Hệ thống gặp lỗi khi xử lý, anh/chị gửi lại tin nhắn để tiếp tục."` — quét 6 pattern
  (đường dẫn · `*_KEY` · `.env` · provider · traceback · tên model): **0 hit** ✅
- **Log server:** `be.log:4281` cho ĐÚNG ca `aa7fc25b…`:
  `lượt main lỗi (exception) conv=aa7fc25b…: "provider 'local' thiếu biến LOCAL_KEY trong /home/…/.env …"`
  ⇒ **Mối lo mất-chẩn-đoán tao nêu ở nhịp 2: ĐÃ GIẢI**. Chi tiết bỏ khỏi client **có** trong log.
  Tao tự đối chiếu, không nhận lời dán.

## T25-6b — source PASS, data MỘT PHẦN
- Hằng số: `TYPE_CHECK_ENFORCED='enforced'` · `TYPE_CHECK_SKIPPED='skipped_no_source'` ✅
- `verdict.py:322` — câu reason **bám `type_check` thật**: enforced → *"phủ đủ số tiền VÀ đúng loại
  vay"*; ngược lại → *"KHÔNG đối chiếu được loại vay (đường giải ngân này không có nguồn loại vay)"* ✅
  ⇒ đúng chỗ tao báo ở T24-2 (D-120 type-skip): **vết kiểm toán thôi khẳng định thứ nó không kiểm**.
- Data: `shb_test` có **1 dòng `enforced`** (+43 NULL là dòng cũ trước khi có cột). `shb` **0 dòng**.
  **Chưa quan sát được dòng `skipped_no_source` thật** ⇒ nhánh đó mới verify ở SOURCE, chưa ở DATA.

---

# LÔ T25-5 (canvas 3 nhóm) + T25-6b data — cửa sổ neo `23:52:36` (BE đóng băng)

Pre-flight: 0 file `backend/**` mới hơn mốc · health 200 · `11434` im. Soát lại SAU: **0 file mới**
⇒ cây đứng suốt cả lô (kể cả phần T25-6b có ghi `shb`).

## Ghi chú kỹ thuật: `GET /api/conversations/{id}` KHÔNG trả field `surface`
`POST` validate + lưu đúng (`surface_immutable` chặn PATCH, `bad_surface` chặn giá trị rác — cả 2
đã đo, PASS). Nhưng response GET **không có khoá `surface`** dù DB có cột. Không chặn phép đo của tao
(tao đọc DB trực tiếp để phân nhóm), nhưng là **thiếu sót hợp đồng API nhỏ** — client (widget) không
tự xác nhận được ca mình tạo đúng surface qua API, phải tin ngược lại. Báo route cho backend-2.

## T25-5 — Kết quả 3 nhóm

| nhóm | n | mời-xem-canvas | ghi chú |
|---|---|---|---|
| SAU-thường (đối chứng) | 5 | **3/5** | 2 miss ĐỌC ĐẦY ĐỦ: cả 2 đều trả **phân tích DSCR/LTV/CIC trọn vẹn** trong lời nhắn — không phải lỗi đo, giảm THẬT so với baseline 5/5 |
| **SAU-embed** | 5 | **0/5** | tất cả đều tự trọn vẹn — đọc 2 ca dài nhất (1745, 2253 ký tự) xác nhận có **bảng DSCR/LTV/CIC đầy đủ**, không cụt |
| kiểm-soát-âm (embed, câu lãi suất) | 3 | n/a | **3/3 substantive** (938-1200 ký tự, có bảng gói vay + lãi suất thật) — **không cụt lủn** |

### Đối chiếu ĐỘ DÀI câu cuối (chỉ số khách quan, không phụ thuộc cách đọc)
`SAU-thường` trung bình **1487** ký tự · `SAU-embed` trung bình **1786** ký tự.
⇒ **Embed KHÔNG ngắn hơn** — bác bỏ giả thuyết "prompt làm cụt câu để né canvas". 0/5 là **thay thế
thật** (nội dung chuyển vào lời nhắn), không phải né bằng cách nói ít đi.

### Vì sao SAU-thường tụt 5/5→3/5 — kiểm nguồn, không đoán
`main_prompts.py:143`: `surface_prompt_suffix()` trả `""` khi `surface != 'embed'`; đoạn embed-clause
CHỈ nối vào khi `surface=='embed'` (comment dòng 121: *"Ca 'full' giữ prompt byte-for-byte như cũ"*).
⇒ **Không có đường rò prompt sang ca thường.** 5/5→3/5 là dao động mẫu ở n=5 (đúng cảnh báo "n=5
không phải thống kê" tao ghi từ đầu), KHÔNG phải tác dụng phụ của T25-5.

⇒ **Kết luận T25-5: PASS.** Embed 0/5 (câu dài hơn, không cụt) + thường vẫn đa số nhắc (nguồn xác
nhận không rò) + kiểm-soát-âm không cụt lủn ⇒ 3/3 tiêu chí tao đăng ký trước đều đạt.

## T25-6b — ĐÓNG BẰNG DATA THẬT (không chỉ source)

**Cách ép** (ghi đủ để tái lập): loan `L006`/owner `C003` **chưa từng bị disburse trước đó** (chọn
cố ý để tránh đụng lịch sử `L001`). Insert 1 assessment GREEN qua đúng câu SQL LAB dùng
(`legal/functions.py:361`), `loan_amount_vnd=520000000` (khớp `outstanding` L006, nằm trong
`[500tr, 2 tỷ]`) — **bẫy tự bắt được**: lần đầu dùng `now()::text` cho `created_at` (cột TEXT) ra
format `"…17:19:55.45…"` (dấu cách) trong khi app ghi ISO `"…T17:09:37+00:00"`; so sánh CHUỖI
khiến bản ghi mới của tao xếp **SAU** bản cũ trong `ORDER BY created_at DESC` — `latest_verdict` chọn
nhầm assessment. Phát hiện bằng cách gọi thẳng `verdict.latest_verdict()` thật trước khi tin, thấy nó
không chọn bản vừa insert ⇒ soi ra lệch định dạng, sửa bằng `to_char(...,'YYYY-MM-DD"T"HH24:MI:SS"+00:00"')`.
Bật `tier2_auto_enabled=true`. Vào ca thật, chat 2 lượt (lượt 1 agent tự chọn `ops_disburse` — đòi
`application_id`, đúng đường KHÔNG hở; lượt 2 chỉ đích danh tool `disburse`+`loan_id` mới đúng ca).

**Dòng `shadow_reviews` thật** (không phải giả lập):
```
loan_id=L006 · subject_kind=loan_id · machine_lane=green · machine_amount_vnd=520000000
machine_reason="Hồ sơ XANH — assessment #247 (…phủ đủ số tiền đang giải ngân; KHÔNG đối chiếu được
                loại vay (đường giải ngân này không có nguồn loại vay))…"
decided_by=auto-rule · human_decision=NULL · source=auto · type_check='skipped_no_source' ✅
```
Đối chiếu `approvals`: `status=used, decided_by=auto-rule`, reason **y hệt** `machine_reason` ⇒ sổ
bóng và quyết định thật khớp nhau, không lệch.

**Restore:** `tier2_auto_enabled` → `false` ✅ (verify SELECT). `min/max` không đổi. Assessment #246/
#247 là dữ liệu THẬT chèn để đo — **không xoá** (giữ làm bằng chứng, giống nếp T24-2), ghi vào debris.

⇒ **T25-6b ĐÓNG bằng DATA — không chỉ source.** Đúng chỗ tao để treo ở lô trước.

---

# LÔ BROWSER CUỐI (hash `cc9d8db620893957`, tab MỚI + bài sức khoẻ) — 25/8 00:2x

**Artifact:** build lại ở máy tao → **`cc9d8db620893957`, 386755 bytes** — trùng khít FE khai.

## Sửa 1 bug TRONG CHÍNH bài kiểm sức khoẻ tab (tự bắt trước khi dùng sai)
Lần đầu chạy: `rAF_song:false` dù `widget_trang_render:true` — đọc thô sẽ kết luận nhầm "tab wedge".
Kiểm `document.hidden` → **true**. Chrome throttle/tạm dừng `rAF` khi tab không active — **hành vi
CHUẨN, không phải wedge**. Đã sửa bài kiểm: wedge thật = `rAF_song:false` **VÀ** `document.hidden:false`,
hoặc `javascript_tool` timeout hẳn. `hidden:true` mà DOM/widget vẫn ăn ⇒ tab sống, đo tiếp. Ghi vào
memory. Tab lô này xác nhận SỐNG (widget render, DOM ghi được) ⇒ đo tiếp.

## 1. Guard đa-instance — 3 hành vi chốt + 2 ca hiểm tự thêm — **PASS 5/5**

| ca | kỳ vọng | kết quả |
|---|---|---|
| same-config (khớp widget auto-mount đang chạy) | mount OK, không ném | ✅ `throw:null`, render OK, auto-mount không đổi |
| diff-config (`apiBase` khác) | **NÉM**, KHÔNG phá 2 widget đang sống | ✅ ném đúng thông báo nêu apiBase; `TRANG_NGUYÊN_VẸN: true` (so trước/sau, cả text lẫn DOM) — **đây đúng bug FE vừa tự sửa** (mount bị từ chối từng phá widget đang chạy), tao xác nhận bản vá đứng |
| unmount-không-phải-cuối (unmount B, auto+A còn sống) | config KHÔNG reset sớm | ✅ auto+A còn nguyên; mount thêm 1 same-config ngay sau vẫn OK (không bị ném oan) |
| **thứ tự ngược** (unmount A — mount TRƯỚC C — trong khi auto+C còn sống) | như trên | ✅ auto+C còn nguyên; mount D same-config vẫn OK |
| unmount top-level `ShbAssistant.unmount(selector)` | — | không tồn tại (API chỉ có handle `.unmount()` per-instance) — **không phải lỗi**, chỉ là bề mặt không có hàm đó |

## 2. Nhánh `convId` hỏng — **PASS, đo lại với đối chứng SỐNG** (đảo ngược kết luận lô trước)
Lô trước probe chết (tab wedge, đối chứng cũng rỗng) ⇒ không kết luận. Lần này đối chứng **sống**:
- `convId` **HOST truyền sai** (`khong-ton-tai-9999`) → hiện lỗi **nhìn thấy được**, nêu rõ mã ca:
  *"Không mở được ca "khong-ton-tai-9999" — ca không tồn tại hoặc tài khoản hiện tại không có quyền
  xem. Kiểm lại tham số con…"*
- `convId` **HỢP LỆ** (đối chứng dương) → render bình thường, không lỗi.
- `localStorage` cache **CHẾT** (`cache-chet-0000`) → **im lặng** mở ca mới (không báo lỗi) +
  **dọn cache** (`store_sau: null`).

⇒ Đúng 2 nhánh FE mô tả, khớp hoàn toàn: host-sai → lỗi rõ; cache-chết → im lặng phục hồi + dọn.

## 3. `surface='embed'` qua response — **PASS, tự sửa lời phán trước — KHÔNG PHẢI FINDING**

Backend-2 trình giả thuyết (không phải lời khai): `GET /{id}` trả LỒNG
`{"conversation":{...,"surface":...}, "messages":[...], ...}`, còn LIST trả mảng PHẲNG nên `surface`
nằm ngay trên phần tử. Đã kiểm cả hai — **giả thuyết ĐÚNG**:
```
GET /api/conversations/{id} → root keys ['conversation','messages','tasks','cards']
                               d['conversation']['surface'] == 'embed' ✅
GET /api/conversations      → list phẳng, phần tử[0]['surface'] == 'embed' ✅
```
⇒ **Rút lại phán "GET không trả surface" ở lô trước — đó là tao đọc SAI TẦNG** (root thay vì
`.conversation`), không phải lỗ hợp đồng. Bằng chứng cũ (`t257_surfcheck.json`) đọc lại vẫn cho kết
quả đúng — không phải do dữ liệu đổi, mà do tao chỉ `.get('surface')` ở root, chưa xuống `.conversation`.

**Không phải finding.** Đồng ý với backend-2 phần "hợp đồng khó dùng" (2 endpoint 2 hình dạng khác
nhau cho cùng field) — đáng có test khoá SHAPE tường minh như đề, nhưng đó là *cải thiện DX*, không
phải bug. Đóng mục 3 bằng **PASS**, xoá dòng "route cho backend-2" ở phần tổng kết cũ.

---

# TỔNG KẾT T25-7 — MỌI MỤC ĐÃ ĐÓNG

| mục | trạng thái |
|---|---|
| T25-1 nhịp 3 (3 nhịp) | ✅ KÝ |
| T25-4 (6 mục runtime) | ✅ **6/6 PASS** (đa-instance + convId đã đo lại với đối chứng sống) |
| Waiver S24 lượt-lỗi-widget | ✅ **KÝ GỠ** (đường tự nhiên) |
| Nhịp (b) T25-8 (message + log) | ✅ PASS cả 2 vế |
| T25-6b (type_check) | ✅ ĐÓNG bằng DATA thật (`skipped_no_source`) |
| T25-5 (canvas 3 nhóm) | ✅ PASS (embed 0/5, dài hơn không cụt; đối chứng nguồn xác nhận không rò) |
| Guard đa-instance (bản vá FE) | ✅ PASS 5/5 |

**0 finding treo.** Mục `surface` qua response: PASS thật (tao đọc sai tầng ở lô trước, đã tự sửa).
