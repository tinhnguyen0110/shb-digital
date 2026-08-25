# T28-2 — QUÉT AUDIT-COVERAGE: hành động nào KHÔNG để vết?

**Phạm vi:** CHỈ ĐỌC (đọc code + `SELECT` trên `shb`). **Không sửa gì.** · backend · 25/8
**Câu hỏi neo:** với mỗi hành động đổi trạng thái, sổ có trả lời được **AI · LÚC NÀO · CÁI GÌ** không?

---

## 0. Kết luận một dòng

**Nghi ngờ của lead ĐÚNG, và nó là lỗ nặng nhất bảng này:** đổi knob chính sách
(`assumptions.tier2_auto_enabled` / `auto_approve_min_vnd` / `auto_approve_max_vnd`) **KHÔNG để lại
bất kỳ vết nào** — bảng chỉ có 2 cột `key, value`, không `updated_at`, không `updated_by`, không
lịch sử. Câu thanh tra hỏi đầu tiên — *"ai hạ ngưỡng duyệt, lúc nào?"* — hệ **không trả lời được**,
trong khi chính hệ trưng bảng-khai-quyền nói *"Hạn mức duyệt do ngân hàng thiết lập"*.

---

## 1. Bảng phủ audit

| # | Hành động đổi trạng thái | Vết THẬT (bảng/cột) | AI | LÚC NÀO | Thiếu gì | Đề xuất |
|---|---|---|---|---|---|---|
| 1 | **Đổi knob `assumptions`** | ❌ **KHÔNG CÓ** — `assumptions(key, value)` | ❌ | ❌ | **toàn bộ** | **GHI THÊM VẾT** (P0) |
| 2 | Người duyệt phiếu (`decide`) | `approvals.decided_by/decided_at/reason` + `shadow_reviews` | ✅ | ✅ | — | đủ |
| 3 | Máy tự duyệt (tầng-2 auto) | `approvals` `decided_by='auto-rule'` + `reason` có chính sách lúc đó | ✅ | ✅ | — | đủ |
| 4 | Giải ngân (gated exec) | `approvals.used_at` + `receipt` + `tool_calls` (28 dòng `%disburse%`) | ✅ | ✅ | — | đủ |
| 5 | Agent gọi tool | `tool_calls(actor, tool, input, output, ts, cost)` — 2768 dòng | ✅ | ✅ | — | đủ |
| 6 | Agent ghi `assessments` | `assessments` + `tool_calls` | ✅ | ✅ | — | đủ |
| 7 | **Đăng nhập / OTP** | ❌ không ghi vết đăng nhập; `otp_challenges` chỉ giữ challenge | ❌ | ~ | ai đăng nhập thành công lúc nào | **ghi sổ, cân nhắc P2** |
| 8 | **Xoá conversation** | ⚠️ MỘT PHẦN — xoá `messages/cards/tasks/conv`; **GIỮ** `tool_calls` + phiếu đã quyết | ❌ | ❌ | *ai* bấm xoá, *lúc nào* | **ghi sổ / P1** |
| 9 | **Seed/reseed** | ❌ `TRUNCATE`+`INSERT`, không vết | ❌ | ❌ | toàn bộ | ghi sổ (việc vận hành) |
| 10 | Tạo conversation | `conversations.created_at` + `user_id` | ✅ | ✅ | — | đủ |
| 11 | `surface` (tờ khai) | — (thuần ĐỌC, không đổi trạng thái) | n/a | n/a | — | n/a |
| 12 | Gated **replay** biên nhận | `approvals.receipt` + `exec_attempts` | ✅ | ✅ | — | đủ |

---

## 2. Lỗ #1 — ĐỔI KNOB (P0): chi tiết

**Bằng chứng schema** (`information_schema.columns`):
```
assumptions: key:character varying | value:text
```
Hai cột. Hết.

**Ai ghi được bảng này — đo bằng grep, không đoán:**
| Đường | Có vết? | Ghi chú |
|---|---|---|
| `seed_from_lab.py:205` (`INSERT … ON CONFLICT DO NOTHING`) | ❌ | khôi phục knob sau TRUNCATE (D-121) |
| migration `b4c2f9d38e51` | ✅ *gián tiếp* | alembic ghi rev, nhưng không ghi GIÁ TRỊ đổi |
| **`psql` tay** | ❌ | **đường THỰC TẾ đang dùng suốt S23→S27** để bật/tắt tier-2 khi đo |
| API | — | **KHÔNG TỒN TẠI** endpoint nào ghi `assumptions` |

**Điểm đáng chú ý — hệ đã chặn đúng phía AGENT nhưng bỏ ngỏ phía NGƯỜI:**
`pg_adapter._ALLOWED_WRITE_RE = ^\s*INSERT\s+INTO\s+assessments\b` → agent **chỉ** ghi được
`assessments`; mọi `UPDATE assumptions` từ agent bị chặn tại cửa (đúng guarantee *"Không tự đặt
ngưỡng duyệt"*). Nhưng **người có `psql` đổi ngưỡng thì không ai biết** — và trong mô hình đe doạ
của ngân hàng, người-nội-bộ-đổi-ngưỡng chính là kịch bản thanh tra quan tâm nhất.

**Vì sao nặng hơn nó trông:**
1. Knob quyết định **tiền tự động chảy hay không** (`tier2_auto_enabled`) và **chảy tới mức nào**
   (`auto_approve_min_vnd`).
2. Phiếu auto CÓ ghi chính sách lúc đó vào `reason` (D-120) — nên ta biết *ngưỡng lúc quyết là bao
   nhiêu*, nhưng **không biết ai đặt ra ngưỡng đó, lúc nào, từ giá trị nào**.
3. Hệ **tự quảng cáo** minh bạch chỗ này: cửa khách nói *"Hạn mức duyệt do ngân hàng thiết lập;
   trợ lý không tự thay đổi được"* (D-149). Câu đó ĐÚNG về agent, nhưng người đọc sẽ hiểu là
   "có kiểm soát" — mà phía người thì không có vết nào.

**Đề xuất (phase 2 lead chấm ưu tiên — KHÔNG làm trong lượt quét này):**
- **(a) Rẻ nhất, đủ cho thanh tra:** thêm bảng `assumption_changes(key, old_value, new_value,
  changed_by, changed_at, source)` + **trigger PG** trên `assumptions` → bắt được **mọi** đường ghi
  kể cả `psql` tay. Ưu điểm: không phụ thuộc app nhớ ghi; nhược: `changed_by` từ `current_user`/
  `application_name` của PG, không phải danh tính nghiệp vụ.
- **(b) Đường app:** thêm endpoint admin đổi knob + ghi `tool_calls`/bảng riêng. Sạch về danh tính
  nhưng **không bắt được** người đổi thẳng bằng `psql` — tức không đóng được đúng lỗ đang hở.
- **(c) Chấp nhận + ghi sổ:** tuyên bố "đổi knob là thao tác vận hành ngoài phạm vi audit của hệ".
  → **Tao KHÔNG khuyến nghị (c)**: nó mâu thuẫn với chính câu hệ đang trưng ở cửa khách.
- Khuyến nghị: **(a)**, và nếu làm (b) thì (b) **bổ sung** cho (a) chứ không thay.

---

## 3. Lỗ #2 — XOÁ CONVERSATION (P1)

`store._delete_conversation_sync` xoá `messages` + `cards` + `tasks` + `conversations`; **giữ**
`tool_calls` và phiếu đã quyết (append-only, D-67 §11) — thiết kế đúng. Nhưng **không ghi ai bấm
xoá và lúc nào**. Hệ quả: nội dung hội thoại (thứ khách đọc, thứ agent nói) biến mất mà sổ không có
dòng nào nói **ai** đã làm điều đó. Vết gián tiếp còn lại: `tool_calls` mồ côi (`conv_id` trỏ ca
không còn) — tra được là "đã có ca này" nhưng không tra được ai xoá.

**Đề xuất:** ghi 1 dòng vào bảng vết khi xoá (ai, lúc nào, xoá bao nhiêu message/card/task) —
rẻ, và nó biến "mồ côi" thành "có chủ".

## 4. Lỗ #3 — ĐĂNG NHẬP (P2)

`app/auth/router.py` không ghi vết đăng nhập thành công (grep `INSERT INTO`/`tool_calls` → rỗng).
`otp_challenges` chỉ giữ challenge (`code_hash`, `attempts`, `used_at`) — biết *mã đã dùng*, không
biết *phiên nào được cấp cho ai lúc nào*. Với demo/thi thì chấp nhận được; với ngân hàng thật thì
đây là mục kiểm toán tiêu chuẩn.

## 5. Điểm SÁNG (nói cho cân, không chỉ liệt kê lỗ)

- `approvals` phủ **đủ ai-lúc-nào-cái-gì** cho đường tiền, kể cả nhánh máy tự quyết
  (`decided_by='auto-rule'`, 4 dòng thật) — và `reason` **chụp lại chính sách tại thời điểm quyết**
  (D-120), thứ nhiều hệ không có.
- `tool_calls` 2768 dòng phủ cả 5 actor (`credit` 971 · `main` 836 · `legal` 791 · `operations` 103
  · `products` 67) — mọi lời gọi tool của agent đều có vết, gồm 28 dòng `%disburse%`.
- Xoá ca **cố tình chừa** audit (append-only) — quyết định đúng, đã có chủ đích từ D-67.
- Agent **không** ghi được `assumptions` (chặn tại `pg_adapter`) — guarantee "không tự đặt ngưỡng"
  là thật, không phải lời hứa suông.

## 6. Cái quét này KHÔNG phủ (nói rõ mẫu số — D-134)

- Không kiểm **file** (log server, `be.log`) — chỉ soi vết trong DB + code.
- Không kiểm quyền ở tầng PG (ai có `GRANT` gì trên `assumptions`).
- Không truy hồi tố: **không** dựng lại được lịch sử đổi knob đã xảy ra (chính vì không có vết —
  đó là nội dung của lỗ #1, không phải giới hạn của phép quét).
