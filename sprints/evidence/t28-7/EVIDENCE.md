# T28-7 — ẩn số liệu vận hành ở cửa khách · bằng chứng

Ngày 2026-08-25 · người làm: frontend · dispatch: S28 phase 2, T28-7 (P1).

## 1. Ẩn những gì, ở đâu

| Thứ bị ẩn | Nơi | Cách |
|---|---|---|
| Dòng `⚙ model · ⏱ · 💰 · 🔢 token` dưới bubble | `MessageBubble` | prop `showMetrics` (default **true**) |
| Khối `Chi phí & token cả ca` + `Token theo loại` + `Tool-call nhiều nhất` | tab Công việc (`Canvas`) | prop `showOpsTelemetry` (default **true**) |
| Chip `model·⏱·💰·token` + `TOKEN CỦA SUB NÀY` | `SubAgentView` | prop `showOpsTelemetry` (default **true**) — *mở rộng, xem §4* |
| Nút chọn model | composer (`Workspace`) | không render `extras` |

Nguồn sự thật duy nhất: `frontend/src/surfaceVisibility.ts` → `showOpsTelemetry(role) = role !== 'customer'`.
Mọi default là **true** ⇒ admin/RM và mọi call-site cũ giữ nguyên hành vi, không cần sửa gì.

## 2. Đo trên trình duyệt (Chrome, phiên KHÁCH thật `khach-demo@example.test`)

Đối tượng đo: ca `Ca nhúng` (`14295053-…`) — chọn ca này **vì nó CÓ metrics thật**:

```
GET /api/conversations/14295053-… →
  messages: 2, message có meta.metrics: 1
  metrics = { model: "claude-haiku-4-5…,claude-sonnet-5", cost_usd: 0.0211472,
              duration_ms: 12617, input 2 / output 849 / cache_read 6474 / cache_create 973 }
```

Đo DOM sau khi mở ca (tab mới, code cuối cùng):

```
{ assistantBubbles: 1, metricsLines: 0, modelSelectBtn: 0, convMetricsPanel: 0,
  guarantees: true, bodyHasDollar: false, bodyHasTokenWord: false }
```

**Vì sao đây là bằng chứng chứ không phải "không có dữ liệu nên không hiện":** API TRẢ metrics
(số ở trên). `aggregateConvMetrics` bật `has_any` chỉ từ metrics của message (đọc
`traceMetrics.ts:70-73`) ⇒ trước thay đổi này, đúng ca đó SẼ hiện khối `Chi phí & token cả ca`.
Nay không hiện = do ẩn, không do thiếu số.

Ảnh chụp: cửa khách còn nguyên khối cam kết + câu trả lời + ô nhập, **không có** nút model cạnh
nút gửi, **không có** dòng metrics; tab Công việc chỉ còn empty-state.

## 3. Test

- `npm run test`: **460/460 pass, exit 0** (baseline 447 → +13 test mới của T28-7).
- `npm run typecheck`: sạch. `npm run build`: OK.
- File test: `frontend/src/surfaceVisibility.test.tsx` — mỗi ô "ẩn" đi kèm ô "hiện" ở vai khác
  trên **cùng dữ liệu** (chứng dương). Nếu vai RM không thấy metrics thì cảnh dựng hỏng, chứ không
  phải "ẩn thành công" — đây là bẫy đã ăn đội này nhiều lần (đo đúng, ĐỐI TƯỢNG sai).

### Phụ: suite hết đỏ giả (exit 1 → 0)
`npm run test` lâu nay in `Errors 7` + exit 1 **dù 100% test pass** (tester đã báo). Nguyên nhân:
jsdom không cài `Element.prototype.scrollIntoView`, code sản phẩm gọi trong `requestAnimationFrame`
→ vitest bắt như unhandled error NGOÀI test. Vá no-op trong `src/test/setup.ts`.
**Sabotage-test:** tắt miếng vá → `App.test.tsx` in lại đúng 2 errors; bật lại → 0. Tức miếng vá
là thứ dập lỗi đó, không phải trùng hợp.

## 4. Lệch so với dispatch (khai rõ)

1. **Thêm `SubAgentView`** ngoài 3 mục dispatch liệt kê. Lý do: khách bấm được hàng việc ở
   BẢNG VIỆC / lobby → mở đúng màn đó, và ở đó có `💰 · 🔢 · model` y hệt thứ vừa ẩn ở tab Công việc.
   Ẩn một chỗ để lộ chỗ kia thì việc ẩn vô nghĩa. Đảo lại = bỏ 1 prop.
2. **Đổi 1 câu ở header ca nháp cho khách**: `Chọn model rồi gõ câu hỏi đầu tiên` →
   `Gõ câu hỏi đầu tiên để bắt đầu`. Bắt buộc phải đổi: bỏ nút model rồi mà còn bảo "chọn model"
   là chỉ dẫn trỏ vào hư không. Admin/RM giữ câu cũ. **Câu chữ là thẩm quyền team-lead — nếu muốn
   câu khác, cấp câu, tao thay 1 dòng.**
3. **Widget nhúng (`EmbedChat`) cũng ẩn dòng metrics.** Widget nhúng lên web công khai của ngân
   hàng = cửa khách theo định nghĩa. Cùng luật, hai cửa.

## 5. Chưa kiểm được (không giấu)

- **Chứng dương TRÊN TRÌNH DUYỆT** (admin/RM mở cùng màn và VẪN thấy số): chưa chụp được. Đã thử
  bằng cách sabotage `showOpsTelemetry` → `true` để xem metrics hiện lại; vite phục vụ đúng bản
  sabotage (curl xác nhận) nhưng **tab Chrome bị treo/wedge liên tiếp** (CDP timeout ×4, group tab
  mất) nên không đọc được DOM. Đã revert sabotage và xác nhận bản phục vụ trở lại `role !== 'customer'`.
  Phần này hiện được khoá bằng test tích hợp (RM chạy trọn 1 lượt qua đúng `Workspace` → THẤY
  `main-metrics`), không phải bằng mắt trên Chrome. Tester nên kiểm tay ô này.
- **Không phải lớp bảo mật**: backend vẫn trả metrics trong response (dispatch chốt không đụng API).
  Mở DevTools vẫn thấy. Muốn cấm thật phải cắt ở server theo role — việc của backend.
