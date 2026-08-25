# T28-6 — verify độc lập CustomerGuarantees → `/api/agent-surface/customer` (tester)

## 1. Wording — so khớp BYTE-EXACT (script Python, không đọc mắt)

```python
title == 'Cam kết an toàn của trợ lý'                         → True
err   == 'Chưa tải được nội dung cam kết. ... vẫn được hệ thống thi hành bình thường.'  → True
```
2 chuỗi khớp tuyệt đối với nguyên văn team-lead gửi, kể cả dấu gạch dài "—". PASS.

## 2. Endpoint đúng — verify bằng network THẬT (Chrome, phiên khach-demo)

`read_network_requests` sau reload: **2 lần gọi `GET http://127.0.0.1:5555/api/agent-surface/customer`
→ 200×2** (double-call = React StrictMode dev, vô hại). **0 lần** gọi `/api/agent-surface` (bản
admin). Đọc code xác nhận thêm: `client.ts` — `getCustomerGuarantees()` → đúng path
`/api/agent-surface/customer`, tách biệt hẳn `getAgentSurface()` → `/api/agent-surface`.

## 3. Nội dung THẬT trên server (không chỉ tin fixture test)

```js
fetch('/api/agent-surface/customer') → {status:200, wording_status:'approved', n_guarantees:6, leaked:[]}
```
6 câu cam kết thật, `wording_status='approved'` hiện tại, **0 chuỗi nội bộ bị lộ** (`ops_disburse`,
`GATED_WHITELIST`, `test_`, `.py`, `read_scope`, `proof_kind` — check trên RESPONSE THẬT, không
chỉ trên fixture mock trong test).

## 4. `WORDING-PENDING` — xác nhận đã sạch khỏi UI/code sống

`grep -rn WORDING-PENDING src/` → đúng 1 chỗ, nằm trong COMMENT giải thích lịch sử bug cũ
(`CustomerGuarantees.tsx:5`), KHÔNG phải chuỗi UI/logic sống. PASS.

## 5. typecheck + test độc lập

```
npm run typecheck → EXIT=0
npm run test → 41 file, 447/447 pass (2 lỗi jsdom scrollIntoView pre-existing, đã xác nhận từ T27-1)
```
Khớp đúng số FE khai.

## 6. Mức bằng chứng nhánh lỗi — CHẤP NHẬN mức TEST (đã trao đổi với team-lead)

Không thể ép lỗi network THẬT qua browser mà không đụng backend chung (backend-2 đang chạy T28-5
trên cùng server) — team-lead đã đồng ý mức bằng chứng này TRƯỚC. Đánh giá thêm để bù mức:
- Nhánh lỗi và nhánh "danh sách rỗng" là **CÙNG MỘT NHÁNH CODE** (đọc source:
  `if (error || !claims || claims.length === 0)`) — verify 1 cái coi như verify cấu trúc chung
  của cả 2, giảm rủi ro "test lỗi riêng, thực tế khác".
- Check CSS: `.cg__error { color: var(--fail); }` — SELECTOR CÓ THẬT, style thật (không phải class
  chết/rỗng) — nhánh lỗi khi xảy ra thật sẽ không hiện thành khối không style.
- 6 test vitest cho nhánh lỗi/rỗng đều mock qua `conversationApi.getCustomerGuarantees` (tầng gọi
  THẬT của component, không mock DOM) — mức tin cậy hợp lý dù không phải network-level thật.

**Kết luận mức bằng chứng:** TEST-LEVEL cho nhánh lỗi/rỗng (đã trao đổi trước, chấp nhận được) +
BROWSER-LEVEL THẬT cho nhánh thành công (endpoint, network, wording, nội dung — mục 1-4 trên).

## 7. AMENDMENT `wording_status !== 'approved'` — [FIXED], verify ĐỘC LẬP bằng browser thật (không tin unit test)

Đọc diff: so sánh CHẶT `d.wording_status !== 'approved'` → `setClaims(null); setError(LOAD_ERROR)`
— đúng khai, mặc định ĐÓNG (fail-closed), không phải danh sách-đen theo `'draft'`.

**Unit test độc lập:** `npx vitest run CustomerGuarantees.test.tsx` → 9/9 pass, gồm ca đối kháng
tốt (`'APPROVED'` hoa — bắt lỗi case-sensitivity nếu có; `''`/`undefined`/`'pending_review'`), và
1 chứng dương (`'approved'` vẫn hiện đủ).

**KHÔNG dừng ở test — tự dựng ca THẬT trên browser** (chặn/thay `window.fetch` CHỈ cho đúng path
`/api/agent-surface/customer`, mọi request khác đi qua server thật): trả `wording_status:'draft'`
KÈM 2 câu THẬT (1 câu cam kết thật + 1 câu bẫy `"CÂU THỬ RÒ RỈ — nếu thấy câu này trên màn hình là
FAIL thật sự"`) → đăng nhập khach-demo thật qua UI (SPA, không reload, giữ patch sống) → **0 câu
nào lộ ra DOM, kể cả câu bẫy** (query trực tiếp `.textContent` của khối UI, không chỉ
`body.innerText` quét lướt).

**Phát hiện giữa chừng: T28-11 ĐÃ LANDING lúc tao đang verify** (frontend báo trước sẽ vào ngay
sau [FIXED]) — component đổi từ `.cg` sang `.cgbar`+modal. Verify LUÔN gộp cả 2 (đúng gợi ý
frontend "gộp vào lượt T28-11 khỏi làm 2 lần") — xem báo cáo riêng `sprints/evidence/t28-11/`.

**Rủi ro tự khai của frontend (so CHẶT với `'approved'`, giá trị lạ như `'published'` sẽ đóng
im):** đã có trong unit test (`'pending_review'` case) và xác nhận qua đọc code — đây là ĐÚNG
THIẾT KẾ theo lệnh team-lead (fail-closed, mặc định đóng), KHÔNG phải bug. Rủi ro vận hành THẬT là
"BE đổi status-string mà không ai biết FE đang đóng im" — đây là rủi ro QUY TRÌNH (giao tiếp BE/FE
khi đổi enum), không sửa được bằng code phía FE mà không đổi triết lý an toàn — khuyến nghị: nếu
BE có kế hoạch đổi giá trị `wording_status`, cần đồng bộ với FE, không phải việc FE tự nới so sánh.

## VERDICT: PASS 7/7 mục — T28-6 ĐÓNG

Mọi mục PREP đã đăng ký đều PASS bằng đo thật (network browser thật cho nhánh chính, byte-exact
wording, response thật không lộ nội bộ, fail-closed xác nhận bằng ca thật với câu bẫy không lộ).
