# T29-3 — verify độc lập cắt metrics tại nguồn theo role (tester)

## 1. Đọc code — `app/api/metrics_scope.py`

- **XOÁ KHOÁ, không đặt None** — xác nhận bằng đọc: `{k:v for k,v in meta.items() if k!=
  'metrics'}` / `{k:v for k,v in task.items() if k not in _TASK_METRIC_KEYS}` — dict comprehension
  loại hẳn khoá, không phải gán `None`. Đúng khai, đúng ý PREP (field-set đo được).
- **Cắt CẢ CỤM `metrics`**, không liệt field con — field mới thêm sau tự động bị cắt. `_TASK_METRIC_KEYS`
  liệt dư (7 tên) phòng `task_to_dict` mở rộng.
- **Mặc định GIỮ** — `if role != CUSTOMER_ROLE: return detail` — chỉ đúng 1 điều kiện `==
  'customer'` mới cắt, mọi role khác/None/lạ đều giữ nguyên. Test `'CUSTOMER'` hoa kiểm đúng tính
  case-sensitive (không phải lỗ hổng — role thật trong hệ luôn lowercase từ JWT claims, xác nhận
  qua login live ở mục 3 dưới: `role: 'customer'`).
- **Wording không hứa quá:** docstring khai rõ giới hạn "CHỈ response REST conversation detail...
  KHÔNG phải bằng chứng khách không bao giờ thấy chỉ số ở SSE/endpoint khác" — đúng đề nghị của
  team-lead, không cần chấm phần SSE (T29-3b sau).

## 2. Test độc lập

```
pytest tests/test_metrics_scope_t293.py -v → 7/7 PASSED
pytest -q (toàn bộ) → 858 passed, 16 skipped, 0 failed — khớp đúng số backend-2 khai.
```

## 3. LIVE trên server thật — mẩu backend-2 khai CHƯA chứng minh, tao đóng bằng data thật có sẵn

Dùng gợi ý team-lead: `Ca nhúng` (`14295053-ec3a-4152-8998-114eec35d351`) — xác nhận thuộc
`khach-demo@example.test` (role=`customer`), có metrics THẬT (3 message + 1 task, cost/token/model
thật, không phải giả lập) — không cần bơm data giả.

**Đăng nhập THẬT bằng OTP khach-demo (222222) → gọi `GET /api/conversations/{id}` THẬT:**
```
message meta keys (khách): []          ← 'metrics' KHÔNG CÒN khoá nào, không phải null
task keys (khách): [id,conv_id,role,title,status,input,result,queued_at,started_at,ended_at]
                                        ← KHÔNG có 'cost' trong danh sách khoá
leak check (cost_usd/output_tokens/tên model/số tiền cụ thể trong toàn bộ JSON blob): []
```

**Cùng ca đó, đăng nhập admin thật → gọi lại:**
```
message meta keys (admin): [['metrics'],['metrics'],['metrics']]   ← đủ 3, đúng shape cũ
task keys (admin): [...,'cost']                                     ← có 'cost'
task cost thật (admin): {'cost_usd': 0.0201308, 'route_source': 'default'}   ← số THẬT, nguyên vẹn
```

**Đúng CHÍNH XÁC phép đo dispatch yêu cầu: CÙNG 1 ca, 2 role, so field-set — trên dữ liệu sản xuất
thật, không phải fixture test.** Admin shape-lock giữ nguyên, customer thiếu hẳn khoá (không phải
null/rỗng).

## VERDICT: PASS

Cơ chế đúng khai (xoá khoá, cắt cụm, mặc định giữ, wording không quá lời), test 7/7 + 858/16/0
khớp, và mẩu "chưa chứng minh live" backend-2 tự khai đã được đóng bằng chính data sản xuất thật
(không phải data giả lập) — field-set 2 role trên CÙNG 1 ca khớp chính xác kỳ vọng dispatch.
