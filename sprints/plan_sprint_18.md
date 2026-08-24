# Sprint 18 — Plan

**Objective:** Bịt kênh trí nhớ giữa các phòng ban. Hiện MAIN là kênh DUY NHẤT chuyển kết quả
phòng trước sang phòng sau, và kênh đó thủng 2 chỗ: `_summarize` cắt cứng ở 3000 ký tự, và luật
"chép NGUYÊN VĂN verdict + số liệu, KHÔNG tóm, KHÔNG làm tròn" (D-52) chỉ là **văn bản trong
`MAIN_SKILL`** — đúng tầng lời-dặn mà đội tự đo được ~27%. Sprint này chuyển việc đó từ *lời dặn*
sang *dữ kiện*: VỎ tự bơm hồ sơ ca vào `system_prompt` của sub, đúng khuôn `_runtime_context_block`
mà D-86 đã dựng cho MAIN.

**Theme:** Trí nhớ phòng ban = SỔ CHUNG, không phải session riêng.

**Baseline test count:** 523 (sau D-98 — cập nhật tại kickoff 24/8; số gốc lúc viết plan: 516
tại `bfe8a03`) — end_sprint phải ≥ 523.

---

## Quyết định kiến trúc đứng sau sprint này (người chốt 24/8)

Ba phương án đã cân, chọn **C-đẩy**:

| | A. Giữ nguyên | B. Session resume cho sub | **C-đẩy (CHỌN)** |
|---|---|---|---|
| Trí nhớ dùng chung giữa phòng | ✗ qua MAIN, lossy | ✗ **riêng tư** — Legal vẫn không đọc được Credit | ✅ |
| Kiểm toán được | ✗ | ✗ transcript trôi | ✅ có nguồn |
| Sửa được khi kết luận sai | ✗ | ✗ niềm tin sai kẹt trong session | ✅ ghi đè |
| Sub còn tất định (eval tin được) | ✅ | ✗ | ✅ |
| Đổi tool không mất trí nhớ | — | ✗ **resume đóng băng bộ tool** | ✅ |
| Công | 0 | cao (heartbeat, 2 timeout, stale-detect) | thấp |

**Bằng chứng cho cột B** không phải suy đoán — đọc repo anh em `DevCrew/devcrew-backend`, nơi đã
chọn B thật: `app/mcp/shared/router.py` ghi *"Session is cleared on switch (MCP servers don't
reload on resume)"* → trí nhớ và năng lực bị buộc chung một sợi dây; kéo theo Redis heartbeat
`session_alive:*`, hai timeout riêng (`STALE_RETRY` vs `RESUME`), `ProcessError` → fresh.

**Vì sao ĐẨY chứ không phải TRA (tool `case_findings()`):** tool bắt agent *nhớ gọi* → lại rơi về
tầng lời-dặn ~27%. Đẩy là dữ kiện, ~100%, không thêm bề mặt MCP, không phải bàn SPEC §14
("primitive mới"), và read-scope tự bó vì vỏ dựng vỏ scope. Leo lên tool tra CHỈ khi tải trọng
phình (≥5 phòng / hồ sơ dài) — chưa phải bây giờ.

**Phạm vi cố ý HẸP:** sprint này **KHÔNG** sửa `MAIN_SKILL`. Giữ luật D-52 "chép nguyên văn" y
nguyên — thêm đường đẩy là **cộng thêm, đảo ngược được**. Chỉ khi đo thấy sub đọc được từ block
thì sprint sau mới bàn nới luật chép của MAIN.

---

## Tasks

### T18-1 — `_case_findings_block()` — dựng khối hồ sơ ca
- **Assignee:** backend
- **Mô tả:** Thêm `_case_findings_block(conv_id: str, exclude_task_id: str | None) -> str` vào
  `backend/app/orch/main_prompts.py` (cạnh `_runtime_context_block`, CÙNG khuôn). Không đụng
  `roles/**`, không đụng `MAIN_SKILL`, không đụng `mount_role`.
- **Dependency:** none

**Logic/Algorithm (architect thiết kế — implementer KHÔNG tự chế):**

1. Đọc `store.list_tasks(conv_id)` (đã có sẵn, không viết query mới).
2. Lọc: giữ task có `status` kết thúc (`done`/`failed`/`timeout`), **bỏ** `exclude_task_id`
   (task đang chạy chính là người gọi), bỏ task chưa có `result`.
3. Sắp **tăng dần theo thời gian kết thúc** — đọc như một dòng bệnh án, phòng sau thấy đúng
   thứ tự bàn giao.
4. Mỗi task render một khối:
   ```
   ### <role> — <title>  [<outcome>]
   <result đã rút gọn>
   ```
   - `outcome` in tường minh cho `failed`/`timeout` (biết phòng trước đã thử và hỏng là THÔNG
     TIN, không phải rác — nhưng phải nhìn thấy nhãn).
   - **SPEC §15: KHÔNG in `task_id`/`conv_id`/`id` nào vào prompt.** Định danh cho model = TÊN
     phòng + tiêu đề. ID chỉ sống trong code.
5. **Cắt theo 2 tầng ngân sách** (D-85 đã đo được kích thước prompt — nay nó có việc thật):
   - mỗi task tối đa `_PER_TASK_CHARS = 1500`, cắt đuôi + dán `…[cắt bớt]`
   - tổng khối tối đa `_BLOCK_CHARS = 8000`; vượt → **bỏ task CŨ NHẤT trước** (gần nhất là liên
     quan nhất tới lượt bàn giao hiện tại), và ghi 1 dòng `[đã lược N kết quả cũ hơn]` — **cấm
     cắt im lặng**.
6. Bọc `<case_findings> … </case_findings>` (cùng kiểu thẻ với `<runtime_context>` D-86), mở đầu
   bằng đúng một câu chỉ dẫn:
   > *Kết quả các phòng ĐÃ LÀM trong chính ca này. Dùng làm ngữ cảnh và đối chiếu — KHÔNG mặc
   > nhiên tin; số nào cần chắc thì gọi tool của phòng mình kiểm lại.*
7. **Rỗng → trả `""`** (chuỗi rỗng, KHÔNG phải thẻ rỗng) — y hệt `_customer_prompt_block` khi
   không phải ca khách.
8. **Fail-open tuyệt đối:** mọi lỗi DB → `log.warning` + trả `""`. Khối này là tiện nghi, **không
   bao giờ được làm hỏng một lượt sub**.

- **Verification:**
  `uv run pytest backend/tests/test_case_findings_block.py -v` pass, tối thiểu 6 case:
  (a) conv chưa có task xong → `""` · (b) 1 task done → có tên role + nội dung result, **không có
  chuỗi task_id/uuid nào** trong output (assert bằng regex UUID) · (c) task đang chạy bị loại qua
  `exclude_task_id` · (d) task `failed` vẫn xuất hiện, có nhãn outcome · (e) result 5000 ký tự →
  bị cắt còn ≤1500 + có dấu `…[cắt bớt]` · (f) 10 task → tổng ≤8000 ký tự, **giữ task mới nhất**,
  có dòng `[đã lược N …]` · (g) `store.list_tasks` raise → trả `""` không raise.

---

### T18-2 — Ghép vào `_build_sub_options` + đo kích thước
- **Assignee:** backend
- **Mô tả:** `backend/app/orch/main_session.py:60-67` — đổi `system_prompt=skill` thành
  `skill + _case_findings_block(task.conv_id, exclude_task_id=task.id)`. Giữ nguyên `log_prompt_size`
  ở SAU khi ghép (để nó đo đúng prompt thật, không phải phần skill trần).
- **Dependency:** T18-1

**Logic/Algorithm:** đúng đối xứng với MAIN ở dòng 178
(`skill = MAIN_SKILL + _runtime_context_block(conv_id, resume)`). Không thêm nhánh điều kiện,
không thêm cờ bật/tắt — khối tự trả `""` khi chưa có gì, nên ca đầu tiên của mọi conv **giữ
nguyên hành vi cũ byte-for-byte**.

- **Verification:**
  (a) integration test: tạo conv thật → 1 task `credit` done với result chứa `"DSCR 1.513"` →
  gọi `_build_sub_options(task_legal)` → **assert `"1.513"` nằm trong `system_prompt`** (đây là
  bằng chứng máy-kiểm-được rằng Legal thấy số của Credit **mà không cần MAIN chép**) ·
  (b) conv chưa có task xong → `system_prompt` **bằng đúng** `mount_role(role)[0]` (0 đổi hành vi) ·
  (c) grep `be.log` sau 1 lượt sub thật: có dòng logger `orch.promptsize` với byte count > phần
  skill trần.

---

### T18-3 — Ngân sách prompt: đặt trần và chứng minh không vượt
- **Assignee:** tester
- **Mô tả:** Chạy chuỗi D-52 THẬT (Credit → Legal → Products/Operations) trên `:8888`, đo kích
  thước `system_prompt` của từng sub qua log `orch.promptsize` (D-85).
- **Dependency:** T18-2
- **Verification:** prompt sub ở mắt xích CUỐI (nhiều tiền sử nhất) phải **< 60KB**
  (`PROMPT_WARN_BYTES` — ngưỡng cảnh báo đã có sẵn trong `instrument.py`, nay mới có việc thật).
  Vượt → **FAIL, báo architect** để hạ `_BLOCK_CHARS`, KHÔNG tự nới ngưỡng.
  Kèm số đo trước/sau (prompt sub trước sprint vs sau sprint) để biết cái giá thật bằng byte.

---

### T18-4 — Bằng chứng hành vi: Legal có THẬT SỰ dùng số của Credit không
- **Assignee:** tester
- **Mô tả:** Đây là task quyết định sprint này có giá trị hay chỉ tốn token. Chạy ca vay thật
  2 lượt, so sánh có/không có khối (tắt bằng cách revert T18-2 tại chỗ hoặc dựng 1 conv đối chứng).
- **Dependency:** T18-2
- **Verification:** trong ca CÓ khối, brief mà MAIN gửi Legal **cố tình KHÔNG chứa số DSCR** (sửa
  brief tay khi dispatch thử), mà Legal **vẫn dẫn đúng số của Credit** trong kết luận/card.
  → chứng minh đường đẩy hoạt động độc lập với việc MAIN có nhớ chép hay không.
  Không đạt → sprint này **KHÔNG được đóng là thành công**, ghi thẳng vào `end_sprint_18.md`.
  **BẮT BUỘC KÈM SỐ (team-lead, kickoff 24/8): tối thiểu 5 mẫu**, báo cáo dạng
  "Legal dẫn đúng DSCR X/5 lần" — dù đạt hay không. Một run may mắn không đóng được sprint;
  bài học đo lường 23/8: **n nhỏ nói dối**.

---

## Không làm trong sprint này (ranh giới cứng)

- ❌ **Không** sửa `MAIN_SKILL` / nới luật D-52 "chép nguyên văn" — chỉ cộng thêm đường, chờ số
  đo của T18-4 rồi sprint sau mới bàn.
- ❌ **Không** thêm tool `case_findings()` — đẩy trước, tra sau, và chỉ khi tải trọng phình.
- ❌ **Không** cho sub `resume` session (phương án B đã loại — xem bảng trên).
- ❌ **Không** đụng `roles/**` (N1) — khối do vỏ dựng, ghép ở tầng vỏ.
- ❌ **Không** bơm `messages` của ca vào khối. Đó là hội thoại MAIN↔người dùng, không phải kết
  luận nghiệp vụ của phòng ban. Trộn vào là mở cửa cho sub đọc lời người dùng ngoài brief.

## Rủi ro đã biết + cách chặn

| Rủi ro | Chặn bằng |
|---|---|
| Prompt phình → tốn tiền/chậm | T18-3 đo bằng D-85, trần cứng 60KB, cắt có ngân sách 2 tầng |
| Phòng sau **neo vào cái sai** của phòng trước | Câu chỉ dẫn "đối chiếu, KHÔNG mặc nhiên tin" + in nhãn outcome `failed`/`timeout` |
| Cắt im lặng làm mất thông tin quan trọng | Bắt buộc in `[đã lược N …]` — mất thông tin phải NHÌN THẤY |
| Rò ID vào mặt model (SPEC §15) | Test (b) của T18-1 assert bằng regex UUID |
| Khối lỗi làm hỏng lượt sub | Fail-open tuyệt đối, mọi lỗi → `""` |

---

<!-- ↓ ARCHITECT append lúc kickoff. -->

## Kickoff — 2026-08-24

**Drift since plan:** Plan viết cùng ngày kickoff nên drift ~0. Hai thay đổi ngữ cảnh: (1) D-98
(bịt fail-open tầng-2) đã land TRƯỚC khi S18 khởi động — backend-2 vào T18-1 với tay sạch, không
còn nợ đường-tiền treo; (2) baseline test từ 516 → **523** (D-98 +7) — sửa lại dòng Baseline ở
đầu plan theo số mới (end_sprint phải ≥ 523).

**Plan revisions:** T18-4 thêm yêu cầu ĐO LƯỜNG tối thiểu 5 mẫu (team-lead) — sửa in-place vào
verification của T18-4. Không đổi task nào khác.

**Final task list (chốt dispatch):**
- T18-1 → backend-2 — `_case_findings_block()` 7 case test pass, KHÔNG rò ID (regex UUID), fail-open `""`
- T18-2 → backend-2 (dep T18-1) — Legal thấy `"1.513"` trong system_prompt; conv trống = 0 đổi hành vi
- T18-3 → tester (spawn khi T18-2 gần xong) — prompt mắt xích cuối < 60KB, cấm tự nới ngưỡng
- T18-4 → tester — ≥5 mẫu "Legal dẫn đúng DSCR X/5" với brief KHÔNG chứa số; task định giá sprint

**Thứ tự cưỡng chế (team-lead):** backend-2 chỉ vào T18-1 SAU khi D-98 đóng (đã thoả — D-98
committed trước kickoff này). FE không có việc S18 — giữ idle, không giao vặt.
