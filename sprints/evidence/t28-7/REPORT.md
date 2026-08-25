# T28-7 — verify độc lập ẩn ops-telemetry theo role (tester)

## 1. Đọc code — nguồn sự thật DUY NHẤT

`surfaceVisibility.ts::showOpsTelemetry(role) = role !== 'customer'` — default TRUE (admin/RM/mọi
role khác customer). Đúng khai "cờ duy nhất". Comment tự nói rõ: **lớp TRÌNH BÀY, không phải bảo
mật** — backend vẫn trả nguyên, DevTools vẫn thấy — không hứa quá (không claim "ẩn tuyệt đối").

**Call site đúng như khai, đọc từng chỗ:**
- `Workspace.tsx:145` — `<MessageBubble showMetrics={showOps} />`
- `Workspace.tsx:197/219/224` — Canvas + SubAgentView đều nhận `showOpsTelemetry={showOps}`
- `Workspace.tsx:125` — câu draft-header rẽ theo `showOps` (đúng deviation đã duyệt: khách
  `"Gõ câu hỏi đầu tiên để bắt đầu"`, admin giữ `"Chọn model rồi gõ câu hỏi đầu tiên"`)
- `EmbedChat.tsx:235` — `showMetrics={false}` CỨNG (đúng deviation "embed cũng ẩn")
- `MessageBubble.tsx:31` — default `showMetrics=true` (an toàn nếu có call-site nào quên truyền)
- Chỉ 2 call-site `<MessageBubble>` trong toàn repo (Workspace + EmbedChat) — không sót chỗ nào.

## 2. Test + typecheck độc lập

```
npm run typecheck → EXIT=0
npm run test → 42 file, 460/460 pass, KHÔNG còn dòng "Errors N" (trước đây luôn có 2 lỗi
  scrollIntoView giả)
```
Khớp đúng khai "460/460 + exit 0, vá luôn đỏ-giả scrollIntoView".

**Đọc fix scrollIntoView** (`src/test/setup.ts`): polyfill no-op CHỈ khi
`Element.prototype.scrollIntoView` chưa tồn tại (guard tường minh, không ghi đè hàm thật) — đúng
comment "trên Chrome thật hàm có sẵn (đã verify tay)". Đây chính là nhiễu tao từng báo ở T27-1/
T27-2 — nay được vá đúng chỗ (test infra), không đụng code sản phẩm để che lỗi.

## 3. TRỌNG TÂM — admin/RM còn NGUYÊN metrics, verify TRỰC TIẾP bằng browser thật

**Sự cố dọc đường:** tab Chrome ban đầu hang cứng (CDP timeout 45s) khi gọi fetch logout/login —
đúng loại triệu chứng frontend đã báo gặp khi họ thử. Đổi hướng: đóng tab, mở TAB MỚI — hết hang
ngay (`1+1` chạy được, fetch chạy được). Kết luận: lỗi ở trạng thái tab/CDP cũ, KHÔNG phải sản
phẩm — không đáng để backend-2/frontend tốn công sabotage nữa nếu gặp lại, chỉ cần tab mới.

**Ca thật:** đăng nhập `admin`/`admin` (password, không đụng OTP), mở ca `EVAL-Q01`
(`be623c17-…`, 6 task có cost/token thật trong DB). Đọc DOM thật (không suy từ khai):

| khối | selector thật | kết quả |
|---|---|---|
| Message-level metrics | `.msg-bubble__metrics` | **CÓ** — mẫu thật: `⚙ claude-haiku-4-5…,claude-sonnet-5 · ⏱ 8.0s · 💰 [USD]0.04 ước tính · 🔢 14K token` |
| ConvMetricsPanel (tab Công việc) | `[data-testid="conv-metrics-panel"]` | **CÓ** — tiêu đề "Chi phí & token cả ca", `conv-total-cost` có mặt |
| ToolRankBar | `[data-testid="tool-rank-bar"]` | **CÓ** — "Tool-call nhiều nhất trong ca" |
| ModelSelect | `[data-testid="model-select-btn"]` | **CÓ** |
| SubAgentView TaskMetricsChips | click `.canvas__task-row--clickable` → `.tmc` | **CÓ** — `tmc-cost` hiện (model/token chip của đúng task đó rỗng vì task không có model/token data, không phải bị ẩn — điều kiện render vốn là `task.model &&`/`totalTokens>0 &&`, data-dependent chứ không phải role-dependent) |

**Không mục nào bị ẩn nhầm cho admin.** Đây đúng chiều-hỏng-nguy-nhất team-lead nêu — đã chứng
dương trực tiếp trên browser thật, không còn phải suy từ test tích hợp nữa.

## 4. Đối chiếu phiên khách (đã verify trước đó ở T28-6, nhắc lại cho đủ bộ)

Theo báo cáo T28-6: phiên `khach-demo` trên ca có metrics thật → 0 dòng metrics, 0 `$`, 0 "token",
ModelSelect biến mất — khách vẫn tạo/gửi ca được. Kết hợp mục 3, **2 chiều đối lập đều đã tự tay
xác nhận trên browser thật**, không chỉ 1 chiều.

## VERDICT: PASS

Cơ chế 1 cờ, mọi call-site đúng khai, deviation khớp bản đã duyệt, test/typecheck sạch (kèm vá
đúng nhiễu môi trường cũ), và — quan trọng nhất — **chiều admin đã chứng dương trực tiếp bằng
browser thật** (điều frontend tự nhận chưa làm được), không phát hiện ẩn nhầm nào.
