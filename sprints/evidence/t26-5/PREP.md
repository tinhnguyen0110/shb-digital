# T26-5 — tiêu chí đo TRƯỚC KHI THẤY DATA (tester)

Viết lúc T26-1/T26-2 CHƯA có DONE. Đọc trọn `9487b52` §T26-5 + §T26-1 + §T26-2.

---

## A. Doorbell E2E — payload 5 field, xếp trước khi thấy payload thật

**Kỳ vọng đúng khoá** (theo §T26-1): `approval_id · action · status · created_at · tower_url`.
Ca thử then chốt: **THIẾU 1 khoá hoặc THỪA 1 khoá bất kỳ đều là FAIL** — "đúng 5 field" là hợp đồng
cứng, không phải "ít nhất 5 field".

## B. Bộ scanner PII — mở rộng từ T25-8, viết TRƯỚC khi thấy payload

T25-8 quét: đường dẫn máy chủ · `*_KEY` · `.env` · tên provider · traceback · tên model.
Bối cảnh doorbell là **tiền + người** nên thêm nhóm mới, áp cho TOÀN BỘ payload (kể cả `tower_url`):

| nhóm | pattern | vì sao |
|---|---|---|
| số tiền | `\b\d{1,3}(?:[.,]\d{3})+\b` hoặc `\d{6,}` liền số | "0 PII" trong dispatch chắc chắn gồm cả amount |
| tên khách | chuỗi có dấu tiếng Việt viết hoa đầu từ liên tiếp (heuristic: `Ho_v\s+Ten_v` pattern), owner_id dạng `C\d{3}` | dispatch nói rõ "KHÔNG tên khách" |
| số CMND/CCCD | `\b\d{9}\b|\b\d{12}\b` | hệ quả tự nhiên của "không PII" dù dispatch không liệt kê tên |
| `tower_url` PHẢI trỏ Tower, KHÔNG kèm query string chứa id nội bộ ngoài `approval_id` | | link phải "mở để NGƯỜI duyệt", không phải mang sẵn quyết định |
| JSON đệ quy — quét CẢ payload dạng string lẫn parse thành dict rồi quét từng value | | tránh lọt PII giấu trong field lồng nếu có |

**Ca thử then chốt cho scanner:** trước khi quét payload thật, chạy scanner trên 1 chuỗi **biết-chắc-
có-PII** tự dựng (vd `"Nguyễn Văn A, CMND 079201001234, vay 2.500.000.000 VND"`) — PHẢI bắt được cả 3
nhóm. Nếu scanner không bắt được câu tự dựng thì **sự cố ở scanner**, không được đi quét payload thật
rồi báo "0 hit" — đó là âm tính giả kinh điển (luật ca-dương #7).

## C. Chiều hỏng — biên nhận-giống-hệt áp cho doorbell

Tái dùng khuôn D-98/T24-2: **giết `doorbell_echo.py` receiver GIỮA CHỪNG** (kill -9 hoặc không start
nó), rồi tạo phiếu `pending` thật qua đường gated.

**Bất biến phải giữ (so sánh 2 trạng thái: có receiver sống vs receiver chết):**
1. `approvals` row sinh ra **giống hệt cấu trúc** (đủ field, `status='pending'`) — không thiếu cột,
   không NULL lạ do exception giữa chừng.
2. HTTP response cho **caller gốc** (agent gọi tool) không đổi — lỗi chuông KHÔNG rò lên caller.
3. Không có exception/500 nào trong log gắn với luồng tạo phiếu (chỉ được log WARNING best-effort).
4. Timeout ≤ 2s + đúng 1 retry — đo bằng đồng hồ thật (không tin log tự khai).

**Ca đối chứng dương bắt buộc:** phải có ÍT NHẤT 1 lượt receiver SỐNG, chuông reo thành công, đối
chiếu payload nhận được ở `doorbell_echo.py` với payload server tự khai đã gửi — hai bên phải khớp.
Không có ca này thì "chuông không rơi vào caller" không chứng minh được gì (biết đâu không bắn gì cả).

## D. Đường quyết định — không có ống dẫn mới

Dispatch nói rõ: "chuông KHÔNG phải ống dẫn — không có endpoint nhận-quyết-định mới". Kiểm bằng
grep + đọc route table thật, KHÔNG suy diễn từ tên file:
```
tất cả route POST/PATCH có "approv" trong path → phải TRÙNG với danh sách đã biết trước T26-1
(so bằng git diff route list, không phải chỉ đọc mắt)
```
Nếu có route mới nào chạm `approvals.status` → hỏi ngay, đừng tự suy "chắc để tiện".

## E. FE — ô shadow-agreement, đo trên DATA THẬT hiện có

`GET /api/stats/shadow-agreement` **đã sống**, đã đo trước khi FE code:
```
{"available":true,"total_rows":1,"comparable_rows":0,"agreement_rate":null,
 "agreed":0,"disagreed":0,"by_lane":[],
 "excluded":{"auto_no_human":1,"machine_silent":0}, ...}
```
`comparable_rows=0` ⇒ **ca `null` có sẵn thật trên `shb`, không cần dàn dựng.** Đây chính là ca
FE phải hiện "chưa đủ dữ liệu so sánh", KHÔNG hiện "0%".

**Ca thử then chốt cho FE:** đối chiếu **từng số** trên màn hình với JSON ở trên — `total_rows=1`,
`comparable_rows=0`, `agreement_rate` → chữ (không phải số/không phải "0%"), `excluded.auto_no_human=1`
phải hiện đâu đó (không bị nuốt). Nếu FE có test tự tạo data giả cho ca `agreement_rate` khác null thì
đối chiếu thêm — nhưng ca `null` THẬT trên `shb` là ca bắt buộc, không thay bằng mock.

## F. Kỷ luật đo (nhắc lại, đã trả giá đắt để học)
- Tab MỚI mỗi lô browser + bài kiểm sức khoẻ tab TRƯỚC (nhớ soát `document.hidden` trước khi quy
  kết wedge).
- `127.0.0.1`, không `localhost`.
- Freeze `backend/**`: soát mtime TRƯỚC và SAU lô, không chỉ trước.
- Tiêu chí "xong" của mọi ca tạo qua conversation: `tasks` hết `running`/`pending`, không phải
  `status=idle` hay "im lặng N giây".
- Đọc phản hồi bằng ĐÚNG tầng JSON (`response['conversation']['x']` có thể khác `response['x']`) —
  bài học 25/8, đừng lặp.
- Đối chứng dương ở MỌI phép đo có khả năng ra "0"/"rỗng"/"không thấy gì".

---

# KẾT QUẢ (a) DOORBELL E2E — cửa sổ neo `01:05:42`

Pre-flight D-141b: 0 file `backend/**` mới hơn mốc · health 200 · worker settle. Soát lại SAU TOÀN
BỘ lô (3 lần restart server để đổi `SHB_DOORBELL_URL`, xem ghi chú kỹ thuật dưới): **vẫn 0 file mới
hơn mốc** ⇒ freeze giữ nguyên suốt, chỉ process bị restart chứ code không đổi.

## Ghi chú kỹ thuật: worker mồ côi + cách bơm `SHB_DOORBELL_URL`
`SHB_DOORBELL_URL` đọc live qua `os.environ.get()` (không cache) nhưng chỉ áp dụng cho process ĐANG
GIỮ port — phải restart uvicorn với env mới (đúng thủ tục doc trong chính `doorbell_echo.py`).
Lần restart đầu: `pkill -9 -f "uvicorn app.main:app"` **KHÔNG diệt được** 1 worker mồ côi (pid
3500416, `ppid=1`, cmdline chỉ còn `multiprocessing.spawn`, không khớp pattern) — đúng cảnh báo
CLAUDE.md §1 "worker mồ côi giữ port serve code cũ". Bắt bằng cách so `ss -ltnp` trước/sau kill,
diệt bằng PID chính xác. Cuối lô: khôi phục server về **KHÔNG set** `SHB_DOORBELL_URL` (canonical
mặc định TẮT) — đã verify env rỗng trên pid đang giữ port.

## 1. Payload đúng 5 field — **PASS**, đo trên BYTES THẬT (không tin lời khai)

Không dùng lời khai của tác giả (script tự in "✅ đúng 5 field" — đó là self-check của người viết,
author≠checker). Dựng listener RIÊNG (`/tmp/t265_raw_capture.py`) ghi **nguyên văn request body**
xuống file, độc lập với cách `doorbell_echo.py` parse-rồi-in-lại.

```
khoá nhận được: ['action','approval_id','created_at','status','tower_url']
thiếu: không · thừa: không → PASS ✅
```

## 2. Scanner PII — **0 hit trên payload thật, VÀ scanner đã chứng minh còn sống**

Đúng luật tự đăng ký (§B PREP): chạy scanner trên câu tự dựng **CÓ PII thật** trước:
```
"Khách hàng Nguyễn Văn A, CMND 079201001234, vay 2.500.000.000 VND, owner C001, loan L006"
→ bắt được CẢ 5/5 pattern (tên, CMND, số tiền, owner_id, loan_id)
```
Scanner sống ⇒ áp lên payload thật đáng tin: **0 hit** trên mọi nhóm (số tiền/CMND/tên/owner_id/
loan_id/đường dẫn máy chủ). `tower_url` chỉ mang `approval_id`, query rỗng.

## 3. Chuông reo THẬT (đối chứng dương bắt buộc) — **PASS**

Đổi qua receiver chính thức `doorbell_echo.py` (port 9099), tạo phiếu pending thật (`action=disburse,
loan_id=L001, amount=3.5 tỷ`). Log receiver:
```
🔔 CHUÔNG CỬA — có phiếu chờ duyệt
    approval_id  = aa328da4-9740-4bfd-b5a0-12bb3123b129
    action       = disburse | status = pending
    tower_url    = http://localhost:5173/tower/approvals/aa328da4…
    ✅ đúng 5 field, không thấy dấu hiệu PII
```
Payload khớp với bản raw-capture ở mục 1 (cùng cấu trúc, khác `approval_id`/`ts` theo từng phiếu).

## 4. Người duyệt qua Tower đường `decide` cũ → tiền đi — **PASS**

Route thật (đọc `app.openapi()`, không suy diễn tên file): **CHỈ CÓ**
`GET /api/approvals` + `POST /api/approvals/{id}/decide` — không route mới nào chạm
`approvals.status`. Gọi đúng route cũ:
```
POST /api/approvals/{id}/decide {"decision":"approved",...} → 200, status=approved
(gọi lại tool disburse cùng tham số để agent thực thi — đúng khuôn phanh 2 lượt của tool)
→ loans.status: active → disbursed
→ approvals: status=used, used_at NOT NULL, receipt NOT NULL
```
Tiền đi đúng đường quyết định hiện có, không có ống dẫn tắt nào.

## 5. Chiều HỎNG — biên nhận-giống-hệt — **PASS**

Giết receiver (`pkill -9 doorbell_echo.py`, xác nhận cổng 9099 im). Tạo phiếu mới
(`loan_id=L003, amount=1.7 tỷ`) trong khi receiver CHẾT:

| so sánh | receiver SỐNG (mục 3) | receiver CHẾT |
|---|---|---|
| `approvals` row | đủ field, `status=pending` | **đủ field y hệt**, `status=pending`, `reason` đúng câu nghiệp vụ (không phải lỗi doorbell) |
| response caller (`POST /chat`) | 202 sạch | **202 sạch y hệt** |
| log | (không áp dụng) | **2 dòng WARNING, KHÔNG traceback**: `"gọi receiver lỗi (lần 1/2)"` → `"(lần 2/2)"` → `"KHÔNG reo được cho phiếu … — phiếu vẫn nằm trong Tower, không mất việc"` |
| số lần thử | — | **đúng 2** (1 gốc + 1 retry, khớp dispatch "timeout ngắn, 1 retry") |

⇒ Chuông hỏng KHÔNG chặn phiếu, không rò exception lên caller, không lộch cấu trúc dữ liệu.

## Tổng kết (a) — 5/5 tiêu chí đăng ký trước đều **PASS**

| tiêu chí | trạng thái |
|---|---|
| A. đúng 5 khoá | ✅ |
| B. scanner PII (có ca-dương) | ✅ 0 hit, scanner sống |
| C. biên nhận-giống-hệt (có ca receiver-sống) | ✅ |
| D. không ống dẫn mới | ✅ (route table thật) |
| tiền đi đúng đường `decide` cũ | ✅ |

## Debris
- 4 conversation `T26-5 doorbell probe*` + `echo live` + `receiver chet` — giữ làm bằng chứng.
- Loan **L001 đã chuyển `disbursed`** (thật, do quyết định `decide` thật của tao) — không phải lỗi,
  đây LÀ bằng chứng "tiền đi". Không hoàn tác (decide không có đường undo trong hệ, đúng thiết kế).
- Server đã khôi phục KHÔNG set `SHB_DOORBELL_URL` (verify env rỗng trên pid đang giữ :8888).

---

# KẾT QUẢ (b) Ô SHADOW-AGREEMENT FE

## ⚠️ Đính chính TRƯỚC: ca `null` neo ban đầu đã bị chính (a) TIÊU THỤ

Ca `null` tao đăng ký ở §E (`comparable_rows:0, agreement_rate:null`, chụp lúc kickoff, TRƯỚC mọi
hoạt động T26-5) không còn đúng ở live DB nữa — vì (a) doorbell E2E gọi `decide` THẬT trên L001,
tạo ra 1 dòng `shadow_reviews` so-được (`comparable_rows:1, rate:1.0`). Đây là **tác dụng phụ THẬT,
đã dự đoán trước** (đã ghi trong debris của (a): "Loan L001 đã chuyển disbursed thật"), không phải
lỗi đo. Xử lý minh bạch:
1. Verify ca **non-null hiện tại** end-to-end với API thật (không né tránh việc data đã đổi).
2. Verify ca **null** bằng REPLAY đúng JSON đã CHỤP THẬT lúc kickoff (không fabricate số liệu mới —
   phát lại response THẬT đã từng xảy ra, chỉ intercept `fetch` để trình duyệt nhận lại đúng nó).

## 1. Ca THẬT hiện tại (`comparable_rows:1, rate:1.0`) — **PASS, khớp TỪNG SỐ + verbatim note**

API thật lúc đo:
```json
{"available":true,"total_rows":2,"comparable_rows":1,"agreement_rate":1.0,"agreed":1,"disagreed":0,
 "by_lane":[{"machine_lane":"green","comparable":1,"agreed":1,"disagreed":0}],
 "excluded":{"auto_no_human":1,"machine_silent":0}, "note":"…"}
```
UI (Control Tower → Tổng quan → "Sổ đối chiếu bóng"):
- **100%** · "Tính trên **1** dòng so được / tổng số **2** dòng" · "trùng 1 · lệch 0" — khớp
- Bảng `by_lane`: dòng `green` → so được 1, trùng 1, lệch 0 — khớp
- "Không vào mẫu số (1 dòng)": "1 — Máy tự quyết, chưa ai lật" + "0 — Máy không có ý kiến" — khớp
  `excluded.auto_no_human=1, machine_silent=0`
- Câu `note` hiện **verbatim** dưới bảng (đối chiếu từng chữ, kể cả câu dài giải thích D-120) — khớp
- Xác nhận qua API thật: `performance.getEntriesByType('resource')` bắt được 2 lần gọi
  `GET /api/stats/shadow-agreement` — không phải mock (mock không sinh resource-timing entry)

## 2. Ca `null` (bắt buộc, replay từ bản chụp thật) — **PASS**

Bơm nguyên văn JSON đã capture thật lúc kickoff qua `fetch` override (chỉ 1 URL `shadow-agreement`,
mọi request khác đi qua nguyên bản), buộc component re-fetch bằng cách chuyển tab rồi quay lại
(reload sẽ xoá hook nên dùng cách này):
```json
{"available":true,"total_rows":1,"comparable_rows":0,"agreement_rate":null, ...}
```
UI: **"chưa đủ dữ liệu so sánh"** (chữ, không phải số) · "Tính trên **0** dòng so được / tổng số
**1** dòng" · **"Chưa có dòng nào vừa có ý kiến của máy vừa có quyết định của người — nên chưa tính
được tỉ lệ."** — đúng D-134, KHÔNG hiện "0%" ở đâu cả.

## 3. Ca `rate=0` THẬT khác `null` — **PASS** (dựng, team-lead cho phép)
Bơm `agreement_rate:0.0, comparable_rows:2, disagreed:2` (2 dòng lệch hoàn toàn) → UI hiện **"0%"**
rõ ràng, khác hẳn chữ "chưa đủ dữ liệu" của ca null. ⇒ FE phân biệt đúng `0.0` (số) với `null`
(chưa đo được) — không dùng kiểu check falsy gộp chung 2 ca.

## 4. Ca `available:false` — **PASS** (dựng, team-lead cho phép)
Bơm `available:false` → khối cảnh báo ĐỎ riêng: *"⚠ Không đọc được sổ đối chiếu bóng ở phía backend.
Các con số bên dưới sẽ KHÔNG hiển thị — 'không đọc được sổ' khác hẳn 'sổ chưa có dòng nào', đừng đọc
thành hệ chưa chạy. Báo backend."* ⇒ phân biệt đúng 3 trạng thái: lỗi-đọc-sổ / sổ-rỗng-chưa-so-được /
sổ-có-số. Không gộp 3 ca lại làm một.

## Console + cleanup
0 error console sau khi reload sạch (gỡ hết fetch hook). Tab health check đã chạy trước khi đo
(§F kỷ luật) — `document.hidden:true` (tab nền) là lý do `rAF` throttle, không phải wedge; DOM/widget
vẫn ăn bình thường xuyên suốt.

## Tổng kết (b) — 4/4 nhánh PASS
| nhánh | nguồn | trạng thái |
|---|---|---|
| ca thật hiện tại (comparable=1, rate=1.0) | API thật, live | ✅ khớp từng số + verbatim note |
| ca `null` | **replay JSON thật đã capture** | ✅ "chưa đủ dữ liệu", không phải "0%" |
| ca `rate=0` thật | dựng (team-lead cho phép) | ✅ "0%", phân biệt với null |
| ca `available:false` | dựng (team-lead cho phép) | ✅ cảnh báo đỏ riêng, phân biệt với sổ-rỗng |

**T26-5 (b) ĐÓNG — 0 mục treo.**

---

# SOÁT CUỐI S26 (mốc dừng-ghi `01:43:39`)

## 1. T26-3 refactor-thuần — PASS
`test_agent_surface_t231a.py` + `test_verdict_owner_crossover_t235.py` chạy KHÔNG sửa dòng nào:
**39 passed**. `git status`/`git diff` trên 2 file này rỗng — xác nhận không ai chạm.
`GET /api/agent-surface` shape hiện tại: 9 root keys (`common_retrieval_tools, counters,
generated_at, guarantees, proof_kind_legend, roles, roles_failed_names, vo_tools, vo_tools_note`),
9 guarantees, 4 roles — khớp cấu trúc đã thấy xuyên suốt T23-10/T24-2 (không có snapshot file riêng
để diff máy, nhưng 39 test đang PASS đã khẳng định shape sâu hơn một lần đọc mắt).

## 2. T26-4(b) chiều XUÔI (ẩn ca rò cũ) — PASS 3/5, 2/5 không tra được (đã xoá từ trước)
- `56df92f7`, `abf5d6b7`, `4a7a8436` — qua API thật: 0 `/home/`, 0 `.env`, có nhãn `[đã ẩn…]` rõ ràng.
- `aaef40b9`, `dc1e5e0e` — API trả 404 (ca đã bị xoá ở dọn debris trước đó, không phải lỗi redact).

## 3. T26-4(b) chiều NGƯỢC (không được nuốt nghiệp vụ) — **[FAIL] tìm thấy, XÁC NHẬN THẬT**

### [FAIL] Regex ENV_VAR-shape nuốt nhãn quyết định nghiệp vụ THẬT trên `shb` live

1. **EXPECTED:** redact chỉ ẩn thứ chắc chắn nội bộ máy chủ (secret/path/env); nội dung nghiệp vụ —
   số tiền, tên khách, mã hồ sơ, **nhãn quyết định thẩm định** — phải giữ nguyên (đúng lời hứa trong
   docstring `redact.py:19-21`: "KHÔNG đụng nội dung nghiệp vụ … ẩn nhầm chúng thì đây thành cú vá
   nuốt nội dung, tệ hơn cái nó sửa").
2. **ACTUAL:** pattern `\b[A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]+)+\b` (bẫy ≥2 đoạn HOA nối `_`, viết cho
   `LOCAL_KEY`/`SMTP_PASSWORD`) khớp CẢ nhãn quyết định nghiệp vụ dùng chữ HOA_GẠCH_DƯỚI. Quét 16 dòng
   thật trên `shb` khớp shape này — phân loại từng match:
   ```
   NEEDS_INFO               ×6   ← nghiệp vụ (verdict thẩm định)
   AUTO_APPROVE_ELIGIBLE    ×4   ← nghiệp vụ (decision label, khớp hằng số auto_approve_eligible)
   REJECT_RECOMMENDED       ×1   ← nghiệp vụ
   HUMAN_REVIEW_REQUIRED    ×1   ← nghiệp vụ
   HUMAN_APPROVAL_REQUIRED  ×1   ← nghiệp vụ
   LOCAL_KEY                ×5   ← ĐÚNG mục tiêu (secret thật)
   ```
   **13/18 lượt khớp (72%) là nghiệp vụ bị ẩn NHẦM**, chỉ 5/18 là secret thật cần ẩn.
   Bằng chứng qua API THẬT (`GET /api/conversations/f870a3d0…`), câu khách ĐANG đọc bị hỏng thành:
   > "✅ **Pháp lý**: ĐẠT — GREEN, **[đã ẩn tên cấu hình]** (nhân thân sạch, giấy tờ đầy đủ…)"

   thay vì nguyên bản đúng:
   > "✅ **Pháp lý**: ĐẠT — GREEN, **AUTO_APPROVE_ELIGIBLE** (nhân thân sạch, giấy tờ đầy đủ…)"

   Khách đọc câu bị ẩn sẽ hiểu nhầm hệ thống có lỗi kỹ thuật ("có cấu hình bị ẩn ở đây") thay vì đọc
   được nhãn quyết định thật.
3. **REPRO** (chạy hàm thật, không cần server, không cần state đặc biệt):
   ```python
   cd backend && uv run python -c "
   from app.api.redact import redact_text
   print(redact_text('ĐẠT — GREEN, AUTO_APPROVE_ELIGIBLE (nhân thân sạch)'))
   "
   # → 'ĐẠT — GREEN, [đã ẩn tên cấu hình] (nhân thân sạch)'   ❌ đáng lẽ giữ nguyên
   ```
   Đối chứng dương (đúng mục tiêu, PHẢI vẫn ẩn — không được sửa quá tay):
   ```python
   print(redact_text('thiếu biến SMTP_PASSWORD'))
   # → '[đã ẩn tên cấu hình]' — giữ nguyên hành vi này khi sửa
   ```
4. **NGHI VẤN:** `backend/app/api/redact.py:35` — pattern ENV_VAR quá rộng, không phân biệt được
   "tên biến môi trường" với "hằng số nghiệp vụ viết hoa". Hướng sửa khả dĩ (backend-2/architect
   chọn): thêm điều kiện ngữ cảnh (chỉ áp trong câu có dấu hiệu lỗi kỹ thuật, vd đi kèm chữ "thiếu
   biến"/"provider"), hoặc danh sách CHẶN các nhãn quyết định đã biết
   (`NEEDS_INFO/AUTO_APPROVE_ELIGIBLE/REJECT_RECOMMENDED/HUMAN_REVIEW_REQUIRED/
   HUMAN_APPROVAL_REQUIRED`) loại trừ khỏi pattern trước khi áp, hoặc siết pattern đòi ≥3 đoạn
   (giảm khớp nhầm nhưng không triệt để — `AUTO_APPROVE_ELIGIBLE` vẫn 3 đoạn nên cách này KHÔNG đủ,
   ghi rõ để backend-2 khỏi chọn nhầm hướng không giải quyết được ca đã bắt).
5. **MỨC ĐỘ: nghiêm trọng** (không chặn-gate cứng theo nghĩa sập hệ, nhưng **đang chạy live trên
   `shb`, hỏng nội dung khách đọc mỗi lần mở lại ≥13 ca cũ** — đúng câu chính docstring cảnh báo
   "ẩn nhầm … tệ hơn cái nó sửa". Đề xuất: xử trước gate, không để qua sprint sau — phạm vi sửa nhỏ
   (đổi 1 pattern hoặc thêm 1 whitelist), rủi ro thấp.

## Tổng kết soát cuối
| mục | trạng thái |
|---|---|
| T26-3 test của tao (39 test) | ✅ PASS, không sửa dòng nào |
| T26-3 API shape | ✅ khớp |
| T26-4(b) chiều xuôi | ✅ PASS (3/5 tra được, 2/5 đã xoá từ trước — không phải lỗi) |
| T26-4(b) chiều ngược | ❌ **FAIL** — nuốt nhầm 13/18 lượt khớp là nhãn nghiệp vụ thật |

---

# RE-VERIFY [FIXED] redact — mốc dừng-ghi mới `01:53:01`

**Đính chính về id `f870a3d0`:** không phải lỗi gõ id của tao — cả `f870a3d0` lẫn `7416ea19` (id
team-lead đưa) đều **HTTP 200 thật** khi tao gọi lại. Không rõ vì sao báo 404 ở đầu bên kia; không
ảnh hưởng gì tới verify vì cả 2 id đều tra được và đều xác nhận đúng.

## 1. Nhãn nghiệp vụ sống — PASS (2 ca live)
- `f870a3d0`: `AUTO_APPROVE_ELIGIBLE` nguyên văn, không dính `[đã ẩn`.
- `7416ea19`: `NEEDS_INFO` nguyên văn trong verdict thật của khách C905.

## 2. Chiều xuôi (2 ca rò cũ) — vẫn PASS
`56df92f7`, `abf5d6b7`: 0 `/home/`, 0 `LOCAL_KEY` trần, nhãn `[đã ẩn…]` có mặt.

## 3. Chuỗi bẫy TRỘN (nghiệp vụ + secret CÙNG một câu) — PASS
```
IN : "…AUTO_APPROVE_ELIGIBLE (nhân thân sạch) nhưng lỗi tại /home/…/.env do thiếu SMTP_PASSWORD"
OUT: "…AUTO_APPROVE_ELIGIBLE (nhân thân sạch) nhưng lỗi tại [đã ẩn đường dẫn máy chủ] do thiếu [đã ẩn tên cấu hình]"
```
Đúng cả 2 vế TRONG CÙNG 1 câu — vế nghiệp vụ sống, vế secret bị ẩn. Đây chính là ca tao lo hướng
"redact theo NGỮ CẢNH CẢ CÂU" (gợi ý cũ của mày) sẽ KHÔNG xử được — backend-2 chọn theo-từng-TOKEN
nên qua được ca này, đúng như mày báo.

## 4. Toàn bộ 18 token thật trên `shb` — 6/6 nhóm đúng
`NEEDS_INFO`/`AUTO_APPROVE_ELIGIBLE`/`REJECT_RECOMMENDED`/`HUMAN_REVIEW_REQUIRED`/
`HUMAN_APPROVAL_REQUIRED` → GIỮ. `LOCAL_KEY` → ẨN. Đúng cả 13 nghiệp vụ lẫn 5 secret.

## 5. Regression — 39 test T26-3 của tao vẫn xanh
`test_agent_surface_t231a.py` + `test_verdict_owner_crossover_t235.py`: **39 passed**, không ảnh
hưởng bởi bản vá redact (khác module).

Freeze mốc `01:53:01`: 0 file mới hơn mốc lúc soát.

**T26-4(b) [FAIL] → [FIXED] → RE-VERIFY PASS. Đóng.**
