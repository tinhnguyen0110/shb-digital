# T28-5 — verify độc lập conv-detail bỏ 4-connect-tuần-tự (tester, author≠checker)

## 1. Đọc code xác nhận cơ chế — KHÔNG tin lời khai

`app/orch/store.py::_conversation_detail_sync` — **1 `psycopg2.connect()` duy nhất**, 4
`cur.execute()` tuần tự TRÊN CÙNG connection/cursor. So khớp 4 câu SQL với 4 hàm cũ
(`_get_conversation_sync`/`_list_messages_sync`/`_list_tasks_sync`/`_list_cards_sync`) — **byte-
giống hệt cả 4 câu** (đọc trực tiếp, không diff tool, dán cạnh nhau so từng ký tự):
- conversations: `SELECT id, user_id, title, status, sdk_session_id, provider, model, surface, created_at FROM conversations WHERE id::text=%s` — giống.
- messages: `SELECT id, conv_id, ts, sender, content, meta FROM messages WHERE conv_id=%s ORDER BY ts` — giống.
- tasks: `SELECT id, conv_id, role, title, status, input, result, queued_at, started_at, ended_at, cost FROM tasks WHERE conv_id=%s ORDER BY queued_at` — giống.
- cards: `SELECT id, conv_id, task_id, type, data, ts FROM cards WHERE conv_id=%s ORDER BY ts` — giống.

Serializer dùng lại ĐÚNG tên hàm cũ (`_conv_to_dict`, `_msg_to_dict`, `task_to_dict(_row_to_task(...))`,
`_card_to_dict`) — không viết lại logic map field, chỉ đổi cách mở connection. PASS mục đọc-code.

## 2. Test suite — độc lập, không tin số backend-2

```
pytest -k conversation → 18 passed (bao gồm shape-lock D-149)
pytest -q (toàn bộ)   → 840 passed, 16 skipped, 0 failed
```
Khớp đúng baseline T28-4 (không hồi quy gì thêm).

## 3. Shape response — field-set so với CONTRACT đã biết

```json
top-level: ["cards", "conversation", "messages", "tasks"]
conversation: ["created_at","id","model","provider","sdk_session_id","status","surface","title","user_id"]
message[0]: ["content","conv_id","id","meta","sender","ts"]
```
Đúng 4 khoá top-level như bản cũ, đúng field CONTRACT §3 đã biết từ trước (T27-x). Không field nào
mất/thêm ngoài dự kiến. PASS.

## 4. Đo lại ĐỘC LẬP — 3 lô (chọn 3 vì lô đầu p50 lệch median5 khá xa trong-lô, đáng nghi ngờ thêm)

Baseline cũ (PERF-BASELINE.md): **p50=65.0ms** (n=25).

| lô | p50 | p95 | median5 | min |
|---|---|---|---|---|
| 1 | 20.0ms | 31.3ms | 7.6ms | 6.5ms |
| 2 | 10.1ms | 28.8ms | 7.3ms | 6.5ms |
| 3 | 14.2ms | 30.6ms | 7.0ms | 6.7ms |

**Cả 3 lô đều NGOÀI HẲN dải nhiễu ±50%** — 65.0ms×0.5=32.5ms là sàn dưới nếu chỉ là nhiễu, mà p50
lô CAO NHẤT (20.0ms) đã thấp hơn sàn đó. `median5` (đúng phương pháp backend-2 tự đo) ổn định
~7.0-7.6ms qua cả 3 lô, khớp cùng bậc độ lớn với số backend-2 khai (~10.2ms) — chênh lệch nhỏ hợp
lý do môi trường máy đo khác nhau giữa 2 lần chạy.

**3 endpoint đối chứng KHÔNG sửa (đo trong lô 1):**
| endpoint | baseline p50 | đo lại p50 | lệch |
|---|---|---|---|
| conversations list | 14.2ms | 15.4ms | +8% (trong nhiễu) |
| audit/story | 16.9ms | 18.5ms | +9% (trong nhiễu) |
| shadow-agreement | 20.4ms | 11.9ms | -42% (trong dải ±50% backend-2 đã khai) |

Không endpoint đối chứng nào lệch HỆ THỐNG theo 1 hướng — khớp đúng mô tả "nhiễu ngẫu nhiên 2
chiều" của backend-2, không phải máy đo lúc nhanh lúc chậm do lỗi đo của tao.

## 5. Con số cho deck

Đồng ý cách đọc team-lead chốt: **"p50 ~65ms → ~10ms ở demo-scale (378 conv, 1288 msg)"** —
KHÔNG trích "6.4×" làm hằng số (tỷ lệ này chỉ đúng ở scale nhỏ hiện tại, dominant cost là connect-
overhead cố định ~15-20ms/lần, không tỷ lệ theo data — scale lớn hơn tỷ lệ cải thiện sẽ khác).

## VERDICT: PASS

Cơ chế đúng như khai (1 connection, SQL+serializer nguyên văn — đọc code xác nhận, không tin lời
khai), shape không đổi (test D-149 + field-set thật khớp), cải thiện đo lại ĐỘC LẬP qua 3 lô đều
ngoài hẳn dải nhiễu backend-2 tự khai, 3 endpoint đối chứng dao động ngẫu nhiên đúng như mô tả
(không hệ thống). Sẵn sàng lên deck với con số đã thống nhất cách đọc.
