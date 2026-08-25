# T28-3 — PERF BASELINE (tester, 25/8, chưa tối ưu gì)

**Điều kiện đo (D-141b):** server pid 219754 (canonical, dựng lại kèm `FIXED_OTP_ACCOUNTS` ở lô
OTP-fix trước đó), cửa sổ server-yên `06:40:49 → 06:45:27` — soát mtime `backend/app/**` TRƯỚC
(newest=`1787604491`, file `auth/router.py`) và SAU (giống hệt) đo, xác nhận không ai ghi file
backend trong lúc đo. `curl /api/health` + `/api/ready` OK cả 2 đầu cửa sổ. Scale dữ liệu hiện tại:
**378 conversations, 1288 messages** (demo-scale, không phải production-scale — số p50/p95 dưới
đây phản ánh đúng ĐIỀU KIỆN NÀY, không suy rộng ra tải lớn hơn mà không đo lại).

**Auth dùng cho đo:** `admin`/`admin` (password login — KHÔNG đụng ngân sách rate-limit OTP của
`FIXED_OTP_ACCOUNTS`, vì lô đo trước đã ăn gần hết budget admin-demo).

**Phương pháp:** script Python thuần (`urllib`, `http.cookiejar` — không thư viện ngoài), gọi n≥20
lần liên tiếp mỗi endpoint qua CÙNG kết nối đã login, đo `time.perf_counter()` round-trip client-
side (bao gồm cả network loopback + xử lý server, KHÔNG tách riêng được 2 phần này ở tầng đo này).
p50/p95 tính bằng nội suy tuyến tính chuẩn (không thư viện ngoài).

## Bảng số (n=25/endpoint trừ chú thích riêng)

| endpoint | mã trả về | min | p50 | p95 | max | mean |
|---|---|---|---|---|---|---|
| GET /api/conversations (list) | 200×25 | 7.2ms | 14.2ms | 25.0ms | 28.4ms | 15.5ms |
| **GET /api/conversations/{id} (detail)** | 200×25 | 20.7ms | **65.0ms** | 93.2ms | 100.3ms | 61.8ms |
| **GET /api/agent-surface** | 200×25 | 124.0ms | **131.3ms** | 153.1ms | 159.4ms | 134.6ms |
| GET /api/stats/shadow-agreement | 200×25 | 6.2ms | 20.4ms | 30.5ms | 31.2ms | 19.3ms |
| GET /api/audit/story/APP02 | 200×25 | 7.9ms | 16.9ms | 28.0ms | 29.0ms | 16.8ms |
| GET /api/ready | 200×25 | 11.6ms | 13.0ms | 49.8ms | 62.8ms | 22.6ms |
| POST /api/auth/otp/request (email KHÔNG-fixed, n=25 email khác nhau — nhánh `otp_channel_unavailable`, KHÔNG chạm rate-limit vì key theo email) | 503×25 | 0.4ms | 0.5ms | 0.9ms | 1.3ms | 0.5ms |
| POST /api/auth/otp/request (email FIXED — nhánh thành công thật, **n=4 CHỈ** — bị chặn bởi chính rate-limit 5 lần/15′/email đang đo, không kéo thêm được) | 200×4 | 12ms | ~23ms | — | 46ms | — |

**Lưu ý số OTP:** 2 dòng trên đo **2 nhánh code KHÁC NHAU hoàn toàn** của cùng endpoint — nhánh
"email không ghim" fail sớm (kiểm rate-limit + tra dict `FIXED_OTP_ACCOUNTS` xong raise ngay,
KHÔNG chạm DB/mail vì `_smtp_configured()==False` ở môi trường dev này) nên cực rẻ; nhánh "email
ghim" đi trọn pipeline (hash code, INSERT `otp_challenges`, mở kết nối DB riêng) nên đắt hơn hẳn.
n=4 cho nhánh ghim là GIỚI HẠN THẬT của chính cơ chế đang đo (rate-limit theo thiết kế), không
phải tao lười — không thể ép n≥20 nhánh này mà không đợi nhiều cửa sổ 15 phút.

## TOP-3 chậm nhất, kèm NGHI PHẠM (đọc code, không đoán)

### #1 — GET /api/agent-surface, p50=131ms, p95=153ms (nặng nhất, đúng nghi ngờ ban đầu)

**Đọc `backend/app/api/agent_surface.py`:** comment chính chủ đã nói thẳng —
*"KHÔNG cache — bảng phải phản ánh CODE HIỆN TẠI"* — đây là quyết định CÓ CHỦ Ý, không phải bug.
**Đọc `backend/app/mount/surface_introspect.py::walk_call_closure`**: với MỖI tool (~17 tool theo
comment cũ), gọi `inspect.getsource(f)` + `ast.parse()` TRÊN HÀM GỐC, rồi BFS đệ quy theo TỪNG lời
gọi hàm nội bộ tới `_MAX_CALL_DEPTH=3`, **mỗi hàm resolve được lại `inspect.getsource()` +
`ast.parse()` MỘT LẦN NỮA** — không cache giữa các request, `visited` set chỉ dedupe TRONG một lần
gọi `build_agent_surface()`, không giữ qua request sau. Đây CHÍNH LÀ AST-scan-mỗi-request mà mày
nghi — xác nhận bằng đọc code, không đoán suông.

**Không phải bug — là tradeoff cố ý (tươi > nhanh) cho 1 endpoint ADMIN-only, gọi không thường
xuyên** (đúng như comment ghi). Đáng cân nhắc: cache TTL ngắn (vài giây) hoặc cache-invalidate-on-
deploy nếu endpoint này lên hot-path nào đó — hiện tại KHÔNG phải hot-path (Control Tower 1 tab,
admin xem thỉnh thoảng).

### #2 — GET /api/conversations/{id}, p50=65ms, p95=93ms (~4.6× so với list cùng dữ liệu)

**Đọc `backend/app/api/conversations.py::get_conversation`**: 4 lệnh `await` TUẦN TỰ (không
`asyncio.gather`) — `store.get_conversation` → `store.list_messages` → `store.list_tasks` →
`store.list_cards`. **Đọc `backend/app/orch/store.py`**: MỖI hàm `_..._sync` phía sau đều tự mở
`psycopg2.connect(DATABASE_URL)` RIÊNG rồi `conn.close()` — **4 kết nối DB độc lập, không pool**,
mở tuần tự trong `asyncio.to_thread`. Endpoint `list` (1 query, 1 kết nối) chỉ 14ms; endpoint
`detail` (4 kết nối tuần tự) mất 65ms — tỷ lệ ~4.6× khớp gần đúng với "4 lần trả giá connect-
overhead" (mỗi kết nối TCP+auth Postgres tốn vài-chục-ms tuỳ môi trường, cộng dồn tuần tự).

**EXPLAIN ANALYZE** query `messages WHERE conv_id=...` (1288 dòng, 0 index trên `conv_id`, Seq
Scan) → **0.373ms thực thi** — KHÔNG PHẢI thủ phạm ở scale hiện tại (query rẻ, dù thiếu index —
ghi nhận rủi ro tăng dần theo scale, không phải cấp bách hôm nay). Thủ phạm THẬT là chi phí MỞ
KẾT NỐI ×4 tuần tự, không phải chi phí truy vấn.

**Đề xuất hướng (không tự sửa — architect quyết):** gộp 4 lệnh gather song song (giảm latency
tuần tự → còn ~max của 4, không phải tổng) VÀ/HOẶC dùng 1 connection pool dùng chung thay vì
connect-per-call — 2 hướng ĐỘC LẬP, làm 1 trong 2 đã giảm đáng kể, làm CẢ 2 lợi nhất.

### #3 — GET /api/stats/shadow-agreement, p50=20.4ms

**Đọc `backend/app/orch/shadow_reviews.py::agreement_stats`**: 1 kết nối DB (tốt hơn #2), nhưng
**4 lệnh `cur.execute()` COUNT tuần tự trên CÙNG connection** (không gộp thành 1 query
CASE/FILTER). Nhẹ hơn hẳn #2 (không trả giá connect-overhead ×4, chỉ trả giá round-trip-query ×4)
— cùng HỌ vấn đề (tuần tự hoá cái gộp được) nhưng ở mức độ nhẹ, KHÔNG khẩn cấp.

*(Ghi nhận phụ, không vào top-3 vì p50 thấp nhưng p95 LỆCH XA p50 — `/api/ready` p50=13.0ms vs
p95=49.8ms (~3.8×), biến thiên cao nhất trong bảng. Đọc `app/api/ready.py`: mở 2 kết nối DB riêng
(`_check_db` + `_check_migration`) — cùng họ "connect-per-call" như #2 nhưng ít hơn, khả năng là
nguồn gây biến thiên khi có nhiễu I/O.)*

## 1 lượt chat end-to-end (LƯỢT GHI DUY NHẤT, chạy CUỐI cùng)

**Tự bắt lỗi đo của chính mình trước khi báo số:** lần đo đầu tiên dùng tiêu chí "tasks hết
running/pending" NGAY SAU KHI POST /chat trả 202 → đọc nhầm **54.3ms "xong"** vì poll đầu tiên
chạy NGAY LẬP TỨC, bắt đúng khoảnh khắc orchestrator CHƯA KỊP chuyển status khỏi `idle` (positive-
control: kiểm DB thật ngay sau đó thấy `status='running'`, tin nhắn assistant CHƯA có — số 54.3ms
là SAI, không phải thời gian xử lý thật). Sửa tiêu chí: đợi tới khi CÓ tin nhắn `sender='assistant'`
THẬT trong `messages` (không chỉ dựa vào status) — không gửi thêm gì (không thêm lượt ghi), chỉ
poll tiếp CA ĐÃ TẠO.

**Số thật:** user gửi `23:44:50.507` → assistant trả lời (2 sub-agent: Pháp lý + 1 khác) persist
`23:45:05.987` → **15.48 giây** trọn 1 lượt (dispatch → chạy → tổng hợp → ghi DB). `POST
/conversations` (tạo ca) = 6.9ms, `POST /chat` (202 accepted, KHÔNG đợi xử lý xong) = 12.9ms — cả
2 đều nhanh, đúng kỳ vọng (fire-and-forget, xử lý thật chạy nền).

## FE bundle + build time

- **Widget nhúng** (`build:embed`): 387.56 kB (gzip 120.55 kB), build **116ms**. Deterministic —
  build lại xác nhận cùng kích thước (đã verify ở T27-2/3, xem `sprints/evidence/t27-2/`).
- **App chính** (`npm run build`): **KHÔNG ĐO ĐƯỢC — BUILD VỠ THẬT**, đã báo `[STATUS]` riêng cho
  team-lead ngay lúc phát hiện (không đợi gộp báo cáo này vì tính khẩn — nghi blocker deploy
  Vercel, thấy `vercel.json` mới). Nghi phạm: `frontend/src/components/CustomerGuarantees.css:2`
  — comment CSS chứa chuỗi `*/` giữa câu (`"...ct__*/pill (khác ngữ cảnh...)"`), tự đóng comment
  sớm, để lộ text thành CSS syntax lỗi. Xác nhận qua `git log`: nằm nguyên từ commit `71368cc`
  (sprint-23), KHÔNG phải sprint này gây ra — nghĩa là `npm run build` app chính đã vỡ ÂM THẦM từ
  lâu, không ai chạy lại lệnh này để bắt (mọi canonical command CLAUDE.md dùng `dev`/`build:embed`/
  `test`/`typecheck`, không dùng `build` trần). Bundle size app chính: UNVERIFIABLE cho tới khi
  fix xong dòng comment này (1 dòng, không phải việc của tester).

## DB — EXPLAIN các query nóng (rẻ, đã làm 1 cái ở §2 trên)

`messages WHERE conv_id=...` (dùng bởi endpoint #2 chậm nhì): Seq Scan, 1288 dòng, **KHÔNG có
index trên `conv_id`**, 0.373ms thực thi ở scale hiện tại — rẻ HÔM NAY, nhưng tuyến tính theo số
dòng (sẽ chậm dần khi bảng lớn lên, không có gì chặn). Không phải nghi phạm của #2 (connect-
overhead mới là thủ phạm), nhưng đáng ghi sổ backlog "thêm index `messages(conv_id)`" — rẻ để làm,
không rẻ để quên khi bảng lớn lên.

## Đề xuất metric "case/phút" (ý PR-9) — 1 dòng

**Đo được từ data sẵn có, KHÔNG cần thêm cột/instrument mới**: `conversations.created_at` (mốc bắt
đầu) + `MAX(messages.ts) WHERE sender='assistant'` theo từng `conv_id` (mốc kết thúc gần đúng) đủ
để tính throughput case/phút theo cửa sổ thời gian bất kỳ bằng 1 câu SQL GROUP BY — không cần
migration, không cần cột `completed_at` mới (dù có cột đó sẽ CHÍNH XÁC hơn "tin nhắn assistant
cuối", vì 1 lượt có thể gồm nhiều lần assistant trả lời qua nhiều turn — cần làm rõ định nghĩa
"case" = 1 conversation hay 1 turn trước khi implement thật, đây chỉ là câu trả lời khả-thi-tính-
được, không phải spec đầy đủ).

## VERDICT: Baseline đo xong, TOP-3 có nghi phạm cụ thể từ code, sẵn cho Phase 2 (lead chấm ưu tiên)

Không FAIL nào ở lô đo (đây là đo, không phải verify pass/fail) — nhưng có **1 finding khẩn phát
hiện phụ** (build app chính vỡ, đã báo riêng ngay lúc phát hiện) ngoài phạm vi trực tiếp T28-3
nhưng liên quan tới mục "bundle size app chính" trong dispatch.
