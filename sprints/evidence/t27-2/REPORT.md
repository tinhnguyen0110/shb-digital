# T27-2 — verify độc lập per-root config (tester, author≠checker)

Theo tiêu chí pre-registered PREP.md §B: (1) ca mới 2-instance-2-config bằng NETWORK THẬT, (2) 5
ca guard cũ chấm theo Ý ĐỊNH GỐC (đọc code trước khi phán test-thừa hay vẫn-cần), (3) đối chứng
single-instance/app-chính y cũ, (4) build lại đối chiếu hash.

## 1. Đọc code — kiến trúc mới đúng như khai

`src/api/ApiContext.tsx` (mới): Context per-root, default `null` → không-Provider đọc global
SỐNG (không snapshot lúc nạp module — comment nói rõ lý do: chốt sẵn `getRuntimeConfig()` làm
default sẽ đông cứng, bug này chính FE tự bắt được nhờ giữ test cũ). `src/api/client.ts`:
`createApiClient(getCfg)` — `getCfg` là HÀM, đọc TẠI THỜI ĐIỂM GỌI, không snapshot lúc tạo client.
`src/embed/index.ts`: `mount()` tạo `config` cục bộ, KHÔNG còn gọi `setRuntimeConfig()` nào (grep
xác nhận: 0 chỗ gọi `setRuntimeConfig` trong file này); `instances: Map<HTMLElement, Instance>`
giữ `{root, config}` từng node. `unmount()` chỉ `root.unmount() + Map.delete` — hoàn toàn ĐỐI XỨNG
theo instance, không còn logic phụ thuộc THỨ TỰ nào trong code (xác nhận bằng đọc code, không chỉ
suy đoán — đây là câu trả lời cho mục "thứ tự ngược" trong bảng PREP §B: dưới kiến trúc mới nó
KHÔNG CÒN Ý NGHĨA vì code không còn nhánh nào rẽ theo thứ tự, "test thứ tự ngược" bị bỏ là ĐÚNG,
không phải nới lỏng).

## 2. Ca MỚI bắt buộc — 2-instance-2-config, NETWORK THẬT (không đọc UI đoán)

Dựng trang test riêng (`.archive/t272-tester-check.html`, đã dọn khỏi `public/` sau khi xong —
không để lẫn vào git), build lại `npm run build:embed` để chắc chắn đo ĐÚNG bundle mới nhất (không
đo bản build cũ), mount 3 instance thật trên `:5555` (real dev server, real backend `:8888` qua
proxy) + 1 backend giả CORS-đủ do tester tự dựng ở `:19191` (script `/tmp/t272_second_origin.py`,
xác nhận qua `curl` CORS header đúng trước khi dùng) để có MỘT ORIGIN THẬT KHÁC hẳn `:5555`/`:8888`.

- Instance A: apiBase mặc định (cùng origin `:5555`, proxy sang `:8888` thật).
- Instance B: `apiBase='http://127.0.0.1:19191'` (origin CÓ THẬT, CORS đủ, tester tự dựng).
- Instance C: `apiBase='http://127.0.0.1:8888'` (origin thật nhưng KHÔNG CÓ CORS — đúng giới hạn
  phase 1 đã ghi trong EMBED.md).

`read_network_requests` (không đọc UI đoán) qua **3 lần reload độc lập, kết quả GIỐNG NHAU cả 3
lần**: chỉ đúng 1 request thật `/api/me` (từ A, qua proxy `:5555`→`:8888`, 200), **0 request nào**
tới `:19191` hay `:8888` trực tiếp (từ B và C). Đối chiếu DOM cùng lúc: `aCors:false, bCors:true,
cCors:true` — B và C đều tự nhận đúng "khác origin" và CHẶN fetch tại client (đúng thiết kế phase-1
đã ghi trong EMBED.md: mọi apiBase khác origin trang đều bị chặn phòng thủ, KHÔNG phân biệt đích
có CORS hay không — không phải bug của T27-2, là giới hạn đã biết của hệ). Điểm chốt thật sự cần
verify — **per-instance KHÔNG GIẪM NHAU** — được chứng minh: A luôn thành công độc lập bất kể B/C
mang config gì, và ngược lại B/C bị chặn không hề rò sang A, lặp lại y hệt qua 3 lần tải trang.

## 3. 5 ca guard cũ — chấm theo Ý ĐỊNH GỐC (không rập khuôn "phải ném")

Đọc diff `git show HEAD:.../embed.test.tsx` vs bản mới — 4 test cũ (KHÁC cấu hình→NÉM, unmount
giữa chừng→không reset, mount bị từ chối→không phá, đè node→đổi tại chỗ) được thay bằng 5 test
mới. Chấm từng ý định gốc:

| ý định gốc | test mới thay thế | đúng ý định? |
|---|---|---|
| không-đè-config-lẫn-nhau | "2 instance KHÁC cấu hình → CHẠY SONG SONG, mỗi cái giữ config riêng" | ĐÚNG — cơ chế đổi (không ném), ý định giữ (đo bằng nhánh CORS khác nhau CÙNG lúc) |
| unmount giữa chừng không phá cấu hình instance khác | "unmount 1 instance → instance còn lại KHÔNG bị ảnh hưởng" | ĐÚNG — tái hiện đúng mối lo cũ dưới cơ chế mới |
| mount bị từ chối không phá widget đang chạy | "mount instance thứ 2 KHÔNG đụng gì instance đang chạy" | ĐÚNG — không còn "bị từ chối" (guard gỡ) nhưng vế "không phá" vẫn khoá |
| đè node = đổi tại chỗ | "mount ĐÈ lên cùng node → đổi config TẠI CHỖ, vẫn 1 instance" | GIỮ NGUYÊN — hành vi này KHÔNG đổi giữa 2 kiến trúc |
| (mới, không có tiền lệ) | "mount KHÔNG còn ghi vào runtimeConfig TOÀN CỤC" | CHỐT CHẶN hợp lý — tự thừa nhận trong comment: nếu ai đưa `setRuntimeConfig()` trở lại vào `mount()` thì test này đỏ ngay; đây đúng dạng test "khoá kiến trúc" cần có sau một refactor xoá-biến-toàn-cục |

"Top-level unmount không tồn tại" (API shape): xác nhận bằng grep export của `embed/index.ts` —
vẫn chỉ export `mount` + type, không export gì khác — bất biến này giữ NGUYÊN từ S24, không cần
test runtime riêng (đảm bảo ở tầng module, không phải hành vi).

Không phát hiện "nới lỏng lặng lẽ" nào — mọi thay thế đều XIẾT thêm hoặc GIỮ đúng mối lo gốc,
không có test nào bị xoá mà không có test tương đương/mạnh hơn thay thế.

## 4. Đối chứng single-instance / app chính y cũ

`ApiProvider` default = `null` → `useApi()`/`useApiConfig()` fallback về
`{api: conversationApi, config: getRuntimeConfig()}` — ĐÚNG API/config toàn cục cũ, không đổi
hành vi app chính (không có Provider nào bọc app chính — xác nhận bằng grep `ApiProvider` chỉ xuất
hiện trong `embed/index.ts`, không xuất hiện ở `App.tsx`/`Workspace.tsx`). `apiClient` export cũ
(`createApiClient(getRuntimeConfig)`) vẫn còn nguyên cho code cũ gọi thẳng.

## 5. typecheck + test độc lập

```
npm run typecheck → tsc -b --noEmit, EXIT=0
npm run test → 41 file, 445/445 pass (2 unhandled jsdom scrollIntoView — ĐÃ xác nhận pre-existing ở T27-1, không liên quan)
```

**Lệch số liệu (báo minh bạch, không phải FAIL):** FE khai "441/441". Đếm thật: **445/445**. Truy
nguồn: `embed.test.tsx` từ 33 (HEAD) → 38 test hiện tại (+5), khớp đúng 440(T27-1)+5=445. Bóc tách
+5 này: **+1 thực từ T27-2** (4 test guard cũ thay bằng 5 test mới = net +1) **+4 từ T27-3** — mã
`describe('EmbedChat — ca lệch surface (T27-3)')` **ĐÃ CÓ SẴN trong cây làm việc** dù T27-3 chưa
được báo DONE chính thức (xem §6). FE khai 441 có thể chỉ đếm state lúc T27-2 xong (440+1), chưa
tính 4 test T27-3 đã viết thêm ngay sau đó cùng phiên — không phải lỗi T27-2, là mốc báo cáo bị
vượt qua bởi việc đã làm tiếp.

## 6. T27-3 — TIỆN THỂ (mã đã có trong cây, CHƯA báo DONE chính thức — verify sơ bộ)

Team-lead gợi ý gom báo nếu tiện. Phát hiện `EmbedChat.tsx` + `embed.test.tsx` đã có sẵn logic +
4 test cho surface-mismatch. Verify NHANH bằng DỮ LIỆU THẬT (không phải vitest mock): dựng trang
test riêng, mount `convId` trỏ 1 ca `full` thật (`2c611991-…`) và 1 ca `embed` thật (`08861a0b-…`,
cùng chủ `admin-demo@example.test`, query trực tiếp Postgres để lấy) qua bundle build thật.

Kết quả real DOM: ca `full` → `embed-surface-note` hiện đúng text ("Ca này thuộc bề mặt đầy đủ
(full)… Vẫn trò chuyện bình thường được"); ca `embed` → không có note. **Ô input CẢ HAI đều
`disabled:false`** — xác nhận đúng yêu cầu PREP §C "PHẢI cảnh báo, KHÔNG được chặn chat", bằng dữ
liệu thật chứ không phải đọc test giả định.

**FE đã báo DONE T27-3 chính thức (hash `bbc0c04a5c756491` — TRÙNG KHÍT hash tao tự build lại 2
lần ở §7, khép hẳn nghi vấn hash-lệch nêu trên: `4df6d170` là mốc T27-2-chưa-có-T27-3, cây hiện
tại cả 2 bên đều `bbc0c04a`).** Đánh nốt 2 edge case còn lại bằng DATA THẬT (không chỉ tin vitest):

- **Tạo 1 ca thật MỚI** qua widget thật (gõ câu hỏi → Enter, bắt `convId` mới qua
  `localStorage['shb-embed:conv:same-origin']` sau khi CLEAR localStorage trước đó — lần đầu vô
  tình bắt lại ca CŨ do TTL 30' resume, phải xoá cache rồi tạo lại mới ra ca THẬT MỚI: `951d55bd-…`
  , xác nhận có row thật trong Postgres, `surface='embed'`).
- **Ca surface THIẾU hẳn — thử ép qua SQL, PHÁT HIỆN: cột `surface` mang ràng buộc `NOT NULL` ở
  tầng DB** (`UPDATE ... SET surface=NULL` → lỗi `null value in column "surface" violates not-null
  constraint`). Nghĩa là kịch bản "surface thiếu" trong code (`typeof surface === 'string' ? … :
  null`) là phòng vệ cho **hình dạng JSON của response** (server CŨ trả thiếu field, hoặc phiên bản
  contract khác), KHÔNG PHẢI trạng thái CÓ THỂ tồn tại trong DB hiện hành — **UNVERIFIABLE bằng dữ
  liệu thật một cách CÓ CĂN CỨ** (không phải né, là không tồn tại đường để tạo state đó qua DB
  thật). Đây đúng dạng compatibility-shim chỉ kiểm được bằng mock response giả lập server cũ —
  vitest test `"surface THIẾU hẳn (server cũ) → IM"` (đã chạy độc lập, nằm trong 445/445 ở §5) là
  cách kiểm ĐÚNG DUY NHẤT, không phải test-quá-sớm.
- **Ca surface = giá trị LẠ — KHÔNG có CHECK constraint chặn** (`\d conversations` xác nhận: chỉ
  `NOT NULL DEFAULT 'full'`, không giới hạn enum) → ép thật được: `UPDATE ... SET
  surface='mobile-app'` trên ca `951d55bd-…`, mount lại bằng `convId` → **note hiện đúng, NÊU ĐÚNG
  TÊN `mobile-app`** ("Ca này thuộc bề mặt đầy đủ (mobile-app)…"), input vẫn `disabled:false`. Sau
  đo XONG, `UPDATE ... SET surface='embed'` phục hồi về giá trị gốc — xác nhận lại bằng SELECT.

Không phát hiện lệch nào giữa hành vi THẬT và test vitest cho cả 2 edge case đo được. Edge "surface
thiếu" xác nhận UNVERIFIABLE-CÓ-CĂN-CỨ qua DB thật (không phải bỏ sót), vitest cover đủ.

## 7. Build hash — GIẢI THÍCH lệch, không phải FAIL

FE khai hash `4df6d170f66a96df`. Build lại 2 lần độc lập ở tao ra **CÙNG một hash cả 2 lần**
(`bbc0c04a5c756491`) — xác nhận build:embed DETERMINISTIC (đúng mục tiêu "đối chiếu hash" là kiểm
build ổn định, không phải kiểm 2 người ra cùng 1 số). Hash KHÔNG khớp con số FE báo — giải thích:
mã `EmbedChat.tsx` đã bị T27-3 sửa thêm (đã xác nhận ở §6) SAU khi FE tính hash cho T27-2; hash
của tao phản ánh cây làm việc HIỆN TẠI (đã có cả T27-3), không phải trạng thái tại thời điểm FE
báo DONE T27-2. Không kết luận được gì về T27-2 riêng lẻ từ số hash (nguồn đối chiếu đã trôi) —
bằng chứng quyết định vẫn là §2 (network thật) + §5 (test/typecheck độc lập), không phải hash.

## Dọn dẹp

4 trang test tạm (`t272-tester-check.html`, `t273-tester-check.html`, `t273-edge-setup.html`,
`t273-edge-mobile.html`) đã `mv` vào `frontend/.archive/` (gitignored — `rm` bị chặn máy theo
CLAUDE.md §2). Server CORS giả `:19191` đã kill sạch (`ps aux` + `ss -ltnp` xác nhận không còn
process/port). Ca test `951d55bd-…` đã phục hồi `surface='embed'` (giá trị gốc lúc tạo), xác nhận
lại bằng SELECT — DB không còn dấu vết ép bẩn. `git status` sau dọn: không còn dấu vết nào ngoài
`.archive/` (gitignored).

## VERDICT: PASS (T27-2 + T27-3)

Kiến trúc per-root đúng như khai, network thật xác nhận per-instance không giẫm nhau (3 lần lặp
nhất quán), 5 test guard cũ được re-map đúng ý định gốc (đọc code xác nhận, không chỉ tin lời
khai), single-instance/app chính không đổi hành vi, typecheck sạch, test pass (445/445, thật —
số 441 FE khai là mốc cũ bị vượt qua bởi T27-3 đã làm thêm, không phải lỗi đếm). Build hash lệch
có giải thích hợp lý (nguồn đối chiếu đã trôi sang T27-3), không phải regression.

**T27-3 (DONE chính thức, hash khớp `bbc0c04a5c756491`):** PASS đầy đủ 4/4 nhánh — full (nhắc),
embed (im), giá trị lạ (nhắc đúng tên, đo thật bằng DB-mutate), thiếu hẳn (UNVERIFIABLE-có-căn-cứ
qua DB thật do ràng buộc NOT NULL, cover đủ bằng vitest mock — đúng cách duy nhất khả thi).
Nhánh cross-origin B/C bị chặn tại client ở §2 là ĐÚNG giới hạn phase 1 đã ghi EMBED.md (widget
không biết trước server đích có CORS hay không) — không phải lỗi, mở rộng probe/handshake là việc
của phase 3b (team-lead đã ghi backlog).
