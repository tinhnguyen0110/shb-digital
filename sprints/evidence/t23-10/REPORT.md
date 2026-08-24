# T23-10 — tester verify T23-9 (FE Audit câu chuyện) qua Chrome

Ngày 2026-08-24 · tester (author ≠ checker) · tab Chrome MỚI, reload sạch, KHÔNG dùng tab FE dàn sẵn.

## Cờ môi trường (bẫy D-74) — xác nhận bằng bằng chứng DƯƠNG

| Kiểm | Kết quả |
|---|---|
| FE proc 1661779 | `node .../vite` — env KHÔNG có `VITE_*` nào (chạy trần) |
| Port | `:5555` LISTEN (`vite.config.ts` `port:5555 strictPort:true`) |
| Proxy target | `VITE_API_PROXY_TARGET ?? 'http://localhost:8888'` → mặc định 8888 |
| Mock OFF? | **CÓ 25 resource-timing entry `/api/*` thật** (`/api/me`, `/api/conversations`, `/api/approvals`, `/api/audit`). Mock chặn trong JS, KHÔNG BAO GIỜ sinh resource entry ⇒ đang chạy API thật. |
| Request thật của view này | `read_network_requests`: `GET /api/audit/story/APP02` → **200**, `GET /api/audit/story/XX-RAC-999` → **404** |

Lưu ý bẫy đã ghi sổ: `/src/api/mock.ts` VẪN nằm trong module graph của Vite dev (static import) —
`mock_module_loaded:true` KHÔNG có nghĩa mock đang bật. Bằng chứng quyết định là resource entry + network request.

## Ground truth (curl :8888, admin OTP thật `admin-demo@example.test`)

Mọi con số dưới đây lấy TRƯỚC khi mở UI, để đối chiếu chứ không đọc UI rồi tin.

- `RC-2026-100004` → APP08 / C022, 8 steps, 1 gap, step[7] `ts=null` title "Căn cứ thẩm định"
- `APP02` → C027, 8 steps, **3 gaps**
- `XX-RAC-999` → 404 `{code,message,hint,retryable}`
- không auth → 401 `unauthorized`

## Kết quả 6 mục dispatch

| # | Mục | Verdict | Bằng chứng |
|---|---|---|---|
| 1 | RC-2026-100004: subject 1 câu + 8 bước + GAPS trước timeline + ts=null | **PASS** | DOM: `n_steps=8`, `gaps_block_before_timeline=true`, gaps = `["Không có bản thẩm định nào của khách C022."]`, step7 ts hiển thị `"(không có mốc thời gian)"` (class `asy__step-ts--none`), `invalid_date_anywhere=false`. Text 8/8 bước khớp nguyên văn BE. `01-*.jpg`, `04-*.jpg` |
| 2 | APP02 tra bằng mã hồ sơ → đủ 3 gap | **PASS** | 3 gap khớp nguyên văn BE; phím Enter cũng chạy. `02-*.jpg` |
| 3 | Id rác → message+hint 4-field từ BE thật | **PASS** | HTTP 404 thật qua proxy; UI hiện đúng `message` + `hint` nguyên văn. `03-*.jpg` |
| 4 | Ref chip copy + "Xem JSON gốc" ẩn mặc định | **PASS** | Raw JSON `raw_visible=false` lúc đầu, bấm → parse được, `steps=8/gaps=1` khớp BE, `<pre>` cuộn trong khung riêng (`overflow-x:auto`, body KHÔNG tràn ngang). Chip: MutationObserver bắt được `["✓ đã copy", "⛬ applications:APP08"]` |
| 5 | Dark mode + console 0 error mới | **PASS** | Dark render đủ subject/gaps/timeline/chip. Console sau reload sạch: **0 error**; chỉ 2 WARNING `THREE.WebGLShadowMap` (Lobby3D, có trước, không thuộc view này) |
| 6 | Timeline không đè cột | **PASS** | `.asy__step` là grid `130px 1fr gap:12px`, `min-width:0` ở body. Đo 8/8 bước: gap = 12px đều, ts không bị cắt, `doc.scrollWidth == innerWidth`. Thu hẹp container 1100/760/520/380px: gap vẫn 12px, không tràn, nút không đè input |

## PHÁT HIỆN THÊM — nhánh `gaps:[]` KHÔNG cần sổ ngoại lệ

FE khai "data thật không có ca nào, chỉ unit-test được". **Khai này SAI.** Quét toàn bộ 10 hồ sơ
qua API thật:

```
APP01=1 APP02=3 APP03=2 APP04=5 APP05=1 APP06=5 APP07=4 APP08=1 APP09=0 APPBENCH-BR01=5
```

`APP09` (khách B001) có `gaps=[]` THẬT. Đã tra trên UI: hiện đúng tông xác nhận tích cực
"✓ Không phát hiện khoảng trống nào" + "Mọi bước … đều có bằng chứng dẫn nguồn". **Nhánh này đã
verify bằng data thật ⇒ bỏ mục waiver.** (`05-*.jpg`)

Tiện thể: câu trung thực T23-8 hiện nguyên văn trên UI — "bản thẩm định được ghi theo KHÁCH (B001),
hệ thống KHÔNG neo nó vào một hồ sơ cụ thể".

## [FAIL] T23-9 + T23-1a — tiêu đề section đè lên dòng mô tả 6px

1. **EXPECTED**: 2 khối text liền nhau không chồng hộp lên nhau; dòng mô tả nằm DƯỚI tiêu đề.
2. **ACTUAL**: `.ct__section-title` bottom = **139.8px**, `.asy__meta` top = **133.8px** → **chồng 6.0px**.
   Descender tiếng Việt của tiêu đề ("ệ", "ơ", "/b") đâm vào cap-height dòng mô tả — nhìn thấy rõ
   trong `01-*.jpg`/`05-*.jpg`. Xảy ra ở CẢ light lẫn dark.
3. **REPRO** (sạch, không cần state):
   ```
   FE: cd frontend && npm run dev   (trần — đúng default T22-4)
   Chrome → localhost:5555 → Control Tower → tab "Audit câu chuyện"
   console:
     const t=document.querySelector('.asy .ct__section-title'), m=document.querySelector('.asy__meta');
     t.getBoundingClientRect().bottom - m.getBoundingClientRect().top   // → 6
   Lặp cho tab "Bảng khai quyền" với '.asf__meta' → cũng ra 6
   ```
4. **NGHI VẤN**: `frontend/src/components/AuditStoryView.css:4`
   `.asy__meta { … margin: -6px 0 14px; }` — `-6px` để kéo dòng mô tả sát tiêu đề, NHƯNG
   `.ct__section-title` (`ControlTower.css:66`) chỉ có `font-*`, **không có `margin-bottom`**, nên
   `-6px` không "ăn bớt khoảng trống" mà kéo thẳng vào hộp tiêu đề. Trong `.ct__section-head` (có
   `margin-bottom:14px`) thì thủ thuật này đúng — ở đây title đứng trần nên sai.
   **Cùng lỗi ở `AgentSurfaceView.css:4` `.asf__meta` (T23-1a)** — đã đo tại chỗ, cũng 6px.
   Sửa 1 dòng: bỏ `-6px` (dùng `margin: 2px 0 14px`) ở CẢ HAI file.
5. **MỨC ĐỘ**: **nhẹ** — chỉ hiển thị, không sai dữ liệu, không chặn thao tác. Nhưng là text ĐÈ
   NHAU (đọc bị vướng), không phải "lệch thẩm mỹ so với mock" ⇒ theo D-13 vẫn nên sửa, không xếp
   vào deviation.

## ✅ VÒNG 2 — RE-VERIFY SAU [FIXED] (18:44, cùng ngày) — **ĐÓNG LỖI**

FE sửa `margin: -6px 0 14px` → `margin: 2px 0 14px` ở CẢ HAI file (kèm comment giải thích lý do).

| Kiểm | Trước | Sau |
|---|---|---|
| `.asy__meta` (T23-9) chồng tiêu đề | **+6.0px** | **−2.0px** (tức CÁCH 2px, hết đè) · `marginTop=2px` |
| `.asf__meta` (T23-1a) chồng tiêu đề | **+6.0px** | **−2.0px** · `marginTop=2px` |

Ảnh sau sửa: `06-FIXED-audit-story-header.jpg`, `07-FIXED-bang-khai-quyen-header.jpg`.

**Regression quanh chỗ sửa** (CSS đụng 2 view ⇒ kiểm lại cả 2, không chỉ chỗ đo):
- Audit câu chuyện / RC-2026-100004: `n_steps=8`, gap timeline **12px đều 8/8**, gaps vẫn nổi TRƯỚC
  timeline, step7 = "(không có mốc thời gian)", `invalid_date=false`, raw JSON vẫn ẩn mặc định,
  subject khớp nguyên văn, `doc_overflow=false`.
- Audit câu chuyện / APP09 (nhánh `gaps:[]`): vẫn `asy__gaps--clean` + "✓ Không phát hiện khoảng
  trống nào" (`08-FIXED-app09-clean-branch.jpg`).
- Bảng khai quyền: 9 khối guarantee vẫn render, `doc_overflow=false`.
- Console sau reload sạch: **0 error** (vẫn chỉ 2 WARNING THREE.WebGLShadowMap của Lobby3D).
- `npm run test` → **373 passed (373)**, 37 file — không tụt so với baseline. `npm run typecheck`
  → **exit 0, sạch**.
- Đo lặp 2 lần (trước reload + sau reload) cho view audit story: cùng ra −2.0px, 12px gap.

**Bù nốt ô còn thiếu (18:49):** vòng 2 ở trên tao đo post-fix ở **dark** cho cả 2 view; FE khai thêm
2 ô **light** cũng −2.0. Khai của implementer không tính là bằng chứng (author ≠ checker) nên tao đo
lại 2 ô light bằng tay. Ma trận post-fix ĐẦY ĐỦ, **tất cả do tester đo**:

| view | theme | overlap sau fix | computed margin |
|---|---|---|---|
| `.asy` Audit câu chuyện | dark | **−2.0** | `2px 0px 14px` |
| `.asf` Bảng khai quyền | dark | **−2.0** | `2px 0px 14px` |
| `.asy` Audit câu chuyện | light | **−2.0** | `2px 0px 14px` |
| `.asf` Bảng khai quyền | light | **−2.0** | `2px 0px 14px` |

4/4 khớp con số FE khai. Bảng khai quyền light: 39 phần tử guarantee vẫn render, không tràn ngang
(`09-FIXED-light-mode-bang-khai-quyen.jpg`).

**Verdict vòng 2: PASS. Không còn lỗi mở. T23-9 + T23-1a-fe sẵn sàng commit.**

## Ghi chú cho architect

- **`npm run test` EXIT=1 dù 373/373 pass.** 2 "Uncaught Exception" làm vitest trả mã lỗi.
  Đã cô lập: chạy RIÊNG `npx vitest run src/App.test.tsx` → 6 passed, **2 errors, EXIT=1**.
  Nguồn: `Canvas.tsx:93` `…?.scrollIntoView is not a function` (jsdom không có `scrollIntoView`).
  `Canvas.tsx` / `Canvas.test.tsx` / `App.test.tsx` đều **không đổi so với HEAD** (`git status` rỗng),
  `Canvas.tsx` commit cuối `b416e23` (23/8). ⇒ **CÓ TRƯỚC T23-9**, không phải nợ của task này.
  Chỉ nhắc để gate đừng đo "test pass" bằng exit code mà tưởng T23-9 làm hỏng.

## UNVERIFIABLE

- **Thu hẹp cửa sổ THẬT (media query ≤900px của `ControlTower.css`)**: `resize_window` báo thành công
  nhưng `innerWidth` không đổi (cửa sổ Chrome đang `document.hidden=true` → resize là no-op). Đã thay
  bằng thu hẹp container xuống 380px và đo trực tiếp. Rủi ro còn lại ≈ 0 vì `AuditStoryView.css`
  **không có `@media` nào**, và 3 media query trong `ControlTower.css` (1440/1180/900px) không chạm
  selector `.asy__*`.

## Debris

- `sprints/evidence/t23-10/` (5 ảnh + file này) — cố ý giữ làm bằng chứng.
- 1 phiên đăng nhập admin qua OTP thật trên `:8888` → sinh vài dòng `otp_challenges`
  (side-effect bình thường của login, giống T23-8).
- KHÔNG ghi DB nghiệp vụ. KHÔNG đụng `:8888`, KHÔNG đụng FE proc 1661779. Không sửa file nào của
  `backend/**`, `frontend/**`, `roles/**`.
