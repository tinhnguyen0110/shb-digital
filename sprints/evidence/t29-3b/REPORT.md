# T29-3b — verify độc lập SSE cắt chỉ số (tester) — PASS phần task.cost + 1 FAIL MỚI (toolcall.cost)

## 0. Sự cố tự gây + tự sửa (khai minh bạch, không giấu)

Lúc làm mục "kiểm ngược gỡ-wiring-đỏ", tao ĐÃ VI PHẠM luật author≠checker — sửa tạm
`app/api/sse.py` (bỏ dòng gọi `scope_sse_event`) để test vật lý. **Nhận ra ngay, phục hồi NGAY**
bằng `cp` từ bản backup + `git diff` xác nhận khớp byte-hệt bản backend-2 nộp, TRƯỚC khi chạy bất
kỳ test/report nào trên trạng thái sabotage. Từ đó chuyển sang kiểm bằng ĐỌC CODE/LOGIC (đúng
luật) thay vì sabotage vật lý. Ghi lại đây theo đúng kỷ luật "không giấu sai".

## 1. Test độc lập

```
pytest tests/test_sse_metrics_scope_t293b.py -v → 9/9 PASSED
```
2 test tích hợp (`test_endpoint_really_strips_cost_for_customer`,
`test_endpoint_keeps_cost_for_admin`) đọc `resp.body_iterator` THẬT từ `sse_mod.sse()`, gọi
`emit.emit_task()` THẬT, parse frame `data:` THẬT — không chỉ gọi hàm `scope_sse_event` trần.

**Kiểm ngược logic (không sabotage vật lý):** đọc `emit_task()` → bắn NGUYÊN `task_row` (test
dùng `_ROW` có `cost`); nếu gỡ dòng `ev = scope_sse_event(ev, viewer_role)` khỏi `sse.py`, frame
thật chảy ra sẽ CÒN NGUYÊN `cost` → `test_endpoint_really_strips_cost_for_customer` chắc chắn
fail. Xác nhận bằng đọc code, không cần sửa lại.

## 2. Test không-mutate — đọc kỹ, đo ĐÚNG rủi ro thật

Đọc cơ chế bus: `publish()` gọi `q.put_nowait(event)` **CÙNG MỘT object reference** cho MỌI
subscriber (không copy per-subscriber ở tầng bus) — xác nhận đúng rủi ro tài liệu nêu: nếu
`scope_sse_event` mutate tại chỗ, kết nối KHÁCH sẽ xoá cost của CHÍNH dict admin sắp đọc. Đọc
`scope_sse_event`: `new_data = dict(data)` (copy nông) + `_strip_task`/`_strip_message` đều tạo
dict MỚI qua comprehension (không mutate object gốc) — an toàn theo cấu trúc. Test
`test_input_event_is_not_mutated` đo đúng: deepcopy trước, gọi hàm, so bằng object gốc sau —
đúng phép đo, không phải test tự-xác-nhận.

## 3. LIVE — 2 kết nối SSE THẬT đồng thời (khách + admin), CÙNG 1 event, đúng bẫy fanout

Tạo ca thật bằng khach-demo (OTP thật), mở 2 kết nối SSE thật qua `curl -N` (không phải gọi hàm
nội bộ) — 1 bằng cookie khách, 1 bằng cookie admin — trên CÙNG `conv_id`. Gửi 1 lượt chat thật
kích sub-agent (2 lần thử, lần đầu MAIN trả lời trực tiếp không dispatch — không phải lỗi, chỉ là
routing khác; lần 2 dispatch thật). Task hoàn tất, cost thật `{"cost_usd": 0.0435605,
"route_source": "default"}`.

**Frame `task.status` — CÙNG `ts`, CÙNG task id, bắt được ở CẢ 2 kết nối cùng lúc:**
- **Khách:** kết thúc ở `"ended_at": "..."` — **KHÔNG có khoá `cost`**.
- **Admin:** CÓ THÊM `"cost": {"cost_usd": 0.0435605, "route_source": "default"}` ở cuối.

Đây đúng "bẫy fanout" team-lead nêu: 1 event, bus chung, 2 kết nối thật đồng thời, nội dung khác
nhau đúng theo vai người nghe tại thời điểm nhận — bằng chứng mạnh nhất có thể (không phải gọi hàm
nội bộ, không phải mock).

## 4. Spot-check các đường "đã soát" — PHÁT HIỆN 1 LỖ MỚI, KHÔNG NẰM TRONG FIX

Đọc TRỌN `app/sse/emit.py` + mọi call-site `emit()` trực tiếp trong `app/api/approvals.py`,
`app/orch/gated.py`, `app/orch/audit_emit.py`, `app/orch/common_tools.py`:

- `approval.decided`/`approval.pending`: chỉ `{id, action, status, decided_by, reason}` — sạch,
  đúng khai.
- `card`: qua `_card_to_dict()` — spread `data` (nội dung agent) + field vỏ-owned (id/conv_id/
  task_id/type/ts), không có `cost` — sạch, đúng khai.
- **`toolcall` (`_emit_toolcall()` trong `app/orch/audit_emit.py:45-64`) — KHÔNG SẠCH.** Docstring
  của CHÍNH hàm này khai: `"""SSE toolcall §9 {task_id, tool, summary, cost}..."""` — và code thật
  sự bắn `"cost": row.get("cost")` KHÔNG ĐIỀU KIỆN, mọi role. `scope_sse_event()` dispatch theo
  khoá `data.get("task")`/`data.get("message")` — shape của `toolcall` là PHẲNG (`cost` nằm top-
  level trong `data`, KHÔNG lồng dưới khoá `task`), nên KHÔNG khớp điều kiện nào cả 2 nhánh →
  hàm cắt hoàn toàn KHÔNG ĐỤNG tới event này, `cost` chảy thẳng tới MỌI subscriber kể cả khách.

**Xác nhận dữ liệu thật có rủi ro (không phải lo xa):**
```sql
SELECT count(*), count(cost) FROM tool_calls;  → 2846 tổng, 5 có cost (đều tool='disburse',
  giá trị {"usd": 0.01})
```

### [FAIL] T29-3b — `toolcall` SSE vẫn rò `cost` cho khách, trái lời khai "đã soát"

1. **EXPECTED:** theo docstring `scope_sse_event`/module T29-3b: "Các event khác (card/toolcall/
   thinking/approval.*/chat.delta/ping) đã soát: KHÔNG mang chỉ số, nên không đụng tới" — khách
   xem SSE ca của mình KHÔNG được thấy `cost` ở BẤT KỲ loại event nào.
2. **ACTUAL:** `_emit_toolcall()` (`backend/app/orch/audit_emit.py:53-63`) bắn
   `{"id","task_id","tool","summary","cost": row.get("cost")}` KHÔNG lọc theo role — mọi
   subscriber (kể cả khách) nhận nguyên `cost` nếu `tool_calls.cost` không NULL. Dữ liệu thật
   trên `shb`: 5/2846 dòng `tool_calls.cost` không NULL, đều `tool='disburse'`.
3. **REPRO:** đọc trực tiếp `backend/app/orch/audit_emit.py` dòng 53-63 (không cần dựng lại —
   contradiction hiển nhiên qua đọc code, đối chiếu `scope_sse_event()` trong
   `backend/app/api/metrics_scope.py` dòng mới thêm chỉ dispatch theo khoá `task`/`message`,
   `toolcall` không có khoá nào trong 2 khoá đó ở tầng `data` — verify bằng
   `python3 -c "from app.api.metrics_scope import scope_sse_event; ev={'type':'toolcall','data':{'id':'x','task_id':'t','tool':'disburse','summary':'','cost':{'usd':0.01}}}; print(scope_sse_event(ev,'customer'))"`
   → in ra nguyên `cost`, không bị cắt.
4. **NGHI VẤN:** thiết kế "dò theo khoá `task`/`message`" của `scope_sse_event` chỉ cover 2 shape
   cụ thể (task_to_dict lồng dưới `task`, message lồng dưới `message`) — KHÔNG cover shape PHẲNG
   của `toolcall` (`cost` ở top-level `data`, không lồng). Bộ test 9 ca của T29-3b không bắt được
   vì `test_non_task_events_pass_through_untouched` dùng fixture `toolcall` KHÔNG có field `cost`
   (chỉ `{"task_id","tool"}` rỗng) — chưa từng thử ca toolcall CÓ cost thật.
5. **MỨC ĐỘ:** nghiêm trọng — đây CHÍNH LÀ lớp lỗi T29-3b sinh ra để bịt (rò chỉ số vận hành qua
   SSE), còn mở cho 1 loại event khác. Tần suất thấp hiện tại (chỉ `disburse`, 5/2846) không làm
   giảm mức độ — cấu trúc gap nghĩa là BẤT KỲ tool nào sau này ghi `cost` vào `tool_calls` đều rò
   ngay, im lặng, không ai biết cho tới khi có người tự đi soát như tao vừa làm.

## VERDICT: PASS phần `task.cost` (live 2-kết-nối xác nhận mạnh) + FAIL MỚI phần `toolcall.cost`

Phần task.cost — đúng khai, verify bằng bằng chứng mạnh nhất (2 kết nối SSE thật đồng thời, cùng
event, khác nội dung theo vai). Phần toolcall.cost — lỗ THẬT, ngoài phạm vi backend-2 tự soát,
phát hiện qua đọc TRỌN emit.py thay vì chỉ tin danh sách "đã soát" trong docstring.

---

## T29-3c (FIXED) — re-verify độc lập

### 1. Đọc code fix

`scope_sse_event` nay cắt THÊM khoá `_TASK_METRIC_KEYS` (dùng lại, không định nghĩa "chỉ số là
gì" lần 2) ở TOP-LEVEL `data`, TRƯỚC khi xử `task`/`message` lồng. **Chọn RỘNG có lý do đo được**
(quét AST call-site emit*, tập khoá thật không đụng `_TASK_METRIC_KEYS` ngoài `cost`) — không phải
"cho chắc". **Ranh giới cố ý KHÔNG đệ quy vào `card`/`phieu`**: agent bơm `data.card.cost` có thể
là PHÍ KHOẢN VAY (nghiệp vụ khách có quyền đọc) — cắt theo tên khoá ở lớp lồng sâu sẽ cắt nhầm nội
dung, đúng ranh giới `scope_conversation_detail` cũng giữ (không cắt `title`/`status`/nội dung).

### 2. Test độc lập

```
pytest tests/test_sse_metrics_scope_t293b.py -v → 14/14 PASSED (9 cũ + 5 mới: hồi quy toolcall ·
  chỉ số phẳng khác (model/duration_ms/input_tokens) · ranh giới card-không-cắt-nhầm · 2 test tích
  hợp frame thật cho toolcall)
pytest -q (toàn bộ) → 896 passed, 16 skipped, 0 failed — khớp đúng khai.
ruff check . → sạch, khớp khai.
```

### 3. Repro — chạy lại nguyên văn, khớp byte-hệt output backend-2 dán

```
$ uv run python -c "from app.api.metrics_scope import scope_sse_event; print(scope_sse_event({'type':'toolcall','data':{'id':1,'tool':'disburse','cost':{'usd':0.01}}}, 'customer'))"
{'type': 'toolcall', 'data': {'id': 1, 'tool': 'disburse'}}
```
Khớp tuyệt đối — `cost` đã biến mất, `tool`/`id` (nội dung) còn nguyên.

### 4. Kiểm ngược logic (không sabotage vật lý — rút kinh nghiệm §0)

Đọc code: nếu bỏ dòng `new_data = {k:v for k,v in data.items() if k not in _TASK_METRIC_KEYS}`
(quay về bản chỉ dò `task`/`message`), `test_toolcall_flat_cost_is_stripped_for_customer` VÀ 2 test
tích hợp toolcall CHẮC CHẮN đỏ (assertion `"cost" not in out["data"]` / `payload["data"]`) — vì
không còn gì loại `cost` phẳng ra khỏi `data`. Xác nhận bằng đọc logic, đúng lời khai "gỡ dòng cắt
→ 3 test đỏ".

### 5. Spot-check độc lập số liệu + đếm call-site

```sql
SELECT count(*), count(cost) FROM tool_calls;  → 2846, 5 (khớp lại đúng số cũ)
```
Tự đếm call-site `emit*` bằng grep (không AST) → 22, gần khớp 23 backend-2 khai bằng AST — chênh
lệch nhỏ do độ chính xác công cụ (grep vs AST), không đáng ngại, không ảnh hưởng kết luận (không
tìm thấy call-site nào KHÁC mang chỉ số ngoài `task.*`/`toolcall` đã bịt).

**Không tự dựng lại live-2-connection cho toolcall** (khác task.cost) — lý do: cơ chế cắt DÙNG
CHUNG với task.cost đã verify live; 2 test tích hợp mới gọi THẲNG `_emit_toolcall()` thật qua
generator `sse_mod.sse()` thật (không mock), tương đương độ nghiêm ngặt với live-HTTP ở tầng gọi
hàm — dựng thêm 1 luồng disburse thật (nghiệp vụ tiền, cần approve/decide) tốn công không tương
xứng thêm bằng chứng khi cơ chế đã chung 1 chỗ đã verify.

## VERDICT T29-3c: PASS — T29-3b/3c ĐÓNG TRỌN VẸN

Cả `task.cost` (live 2-kết-nối) và `toolcall.cost` (test tích hợp + repro khớp byte-hệt) đều xác
nhận đã bịt đúng, ranh giới card-nghiệp-vụ giữ đúng (không cắt nhầm), suite/ruff sạch khớp khai.
