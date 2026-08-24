# Đợt EVAL 23–24/8 — Sổ đóng

> **Đây KHÔNG phải một sprint.** Không có `plan_sprint_*` tương ứng và không nên có: đợt này sinh
> ra từ **eval hành vi 20 câu** do người chạy trên hệ THẬT, mỗi finding là một dispatch riêng.
> Ghi lại theo khuôn end_sprint để không có khoảng trống trong sổ sách — nhưng gọi đúng tên nó.
> Đối chiếu: S17 (bench single-vs-multi) cũng **chưa đóng sổ** dù `bench/REPORT.md` đã có số —
> xem §Còn treo.

**Khoảng:** `05b94e1` (baseline) → `bfe8a03` · 23–24/8/2026 · 9 commit
**Quy mô:** 62 file, +3.435 / −202
**Decisions phát sinh:** D-71, D-74, D-78, D-83…D-92 (+ D-93…D-97 ghi ở đợt đóng sổ này)

---

## 1. Số liệu — architect TỰ CHẠY LẠI, không nhận lời khai

| | Trước đợt (`05b94e1`) | Sau đợt (`bfe8a03`) |
|---|---|---|
| BE test | (baseline dispatch: 500 passed) | **516 passed / 14 skipped / 0 failed** |
| BE file test | 58 | **68** (+10) |
| FE test | — | **326 passed / 33 file** |
| ruff | — | `check` + `format --check` sạch, 133 file |
| DECISIONS trùng id | 7 cặp trùng | **0** — `test_decisions_no_duplicate_ids` 3/3 |

Lệnh dùng: `TEST_DATABASE_URL=postgresql://shb:shb@localhost:5432/shb_test uv run pytest -q`
(từ `backend/`) · `npm run test` (từ `frontend/`).

**FE 2 errors (jsdom `scrollIntoView`)** — đã chứng minh **TỒN TẠI TRƯỚC** đợt này bằng
`git stash` về baseline rồi chạy lại (vẫn 2 errors trên code chưa đụng). Không do đợt này sinh ra.
→ vào sổ ngoại lệ §5.

---

## 2. Đã ship gì

**Chống bịa / truy nguồn**
- `credit_assess` tự xác minh thu nhập qua `employment_records` (Q02 FAIL: khai 45tr vs xác minh
  18tr → DSCR 3.783 vs 1.513 thật) · `cite_as` chuẩn tra-ngược (Q09)
- Card **basis badge** "⚠ Kê khai" tách khỏi trục pass/fail · **CiteTrace** — bấm chip số trên
  card → hiện `tool_call` THẬT đã sinh ra số đó

**Mặt hiển thị**
- **T-glossary** (D-71): Việt-hoá persona-aware, **giữ raw `source` cho trace** — hiển thị đổi,
  đường truy nguồn không đổi
- **entity-name-leads-id** (D-78): tên dẫn trước, ID vẫn giữ cho code (SPEC §15)
- `cust_get` đồng ngôn ngữ + cấm claim "đã cập nhật" (D-83)

**An toàn / đường tiền**
- `ops_my_applications` + **owner-injection** (D-84): vỏ ghi đè `owner_id` từ phiên — *"agent không
  truyền được id thì không thể truyền SAI id"*
- **D-90**: ma trận 3 tầng chết lặng lẽ với `ops_disburse` (key `amount_vnd`/`application_id` vs
  `amount`/`loan_id`) → sống lại
- **D-91**: owner-scope generalize cho MỌI tool gated qua bảng khai báo `OWNER_SOURCE`

**Chống drift / chống tái phát** — phần tao cho là giá trị bền nhất của đợt
- `test_decisions_no_duplicate_ids` — 7 cặp số hiệu trùng đã gỡ + **chặn máy** tái phát
- `test_owner_source_covers_gated_whitelist` — tool gated mới quên khai owner-source → đỏ ngay
- `test_lab_sync_lock_legal_retrieval` (D-92) — khoá `legal` + `_retrieval` (trước đó **không có
  khoá nào**, ai sửa tay không test nào kêu); allowlist D-68c **tự kiểm không thừa**
- MOUNT_HINTS drift-proof (D-87): hint chỉ xuất hiện nếu tool thật sự được mount
- D-74: canonical port BE:8888/FE:5555 + gỡ bẫy `npm run dev` trần mặc định bật MOCK API

**Đo lường**
- `orch.promptsize` instrument (D-85) · `<runtime_context>` + turn-signal (D-86/D-88)

---

## 3. E2E hai cửa — outcome metric ĐẦU TIÊN của hệ

Trước đợt này, cả 6 biên nhận `used` đều đến từ conv test `gated-*`. Đây là lần đầu đo **hành
trình người thật** (team-lead chạy, architect ghi lại):

| Journey | Chặng | Thời gian |
|---|---|---|
| **A — admin** (APP08, 300tr) | yêu cầu → phiếu | 78s |
| | RM 1 click → tiền đi | 15s |
| | **trọn hành trình** | **~108s** |
| **B — khách** (b001, APP09, 3 tỷ, HAI CỬA) | khách gửi → phiếu | 55.6s |
| | → hiện "chờ duyệt" | 81s |
| | RM duyệt → `used` | 97s |
| | **khách nhận biên nhận** | **126s** |

Biên nhận `RC-2026-100004` / `RC-2026-100005` — **đã query lại DB xác nhận**, không phải đọc màn hình.

**Ý nghĩa:** đây là chỉ số kết quả (outcome) chứ không phải chỉ số hoạt động (output) — "bao lâu
thì một hồ sơ đi tới quyết định, và bao nhiêu phần cần người". Nên là mỏ neo cho mọi thay đổi
sau. Quan sát kèm: **78s/lượt phần lớn là vòng dispatch + đánh thức** — dữ kiện đầu vào cho câu
hỏi "MAIN có nên trả lời thẳng ca đơn-phòng" (chưa quyết, xem §6).

---

## 4. Sai đã mắc trong đợt — ghi lại vì đắt hơn cái đã ship

Cả bốn đều **cùng một bệnh: luật sống trong văn bản thay vì trong máy.**

1. **7 cặp số hiệu DECISIONS trùng** — nhiều agent tự đọc file rồi tự chọn "số kế tiếp". Sổ mất
   đúng công dụng của nó (user nói "lật D-70" mà D-70 trỏ 2 nghĩa). → Sửa: số do **người commit**
   cấp + test chặn.
2. **`ops_disburse` không có owner-scope suốt 1 tháng** — vì "tool gated phải khai owner đến từ
   đâu" là **thoả thuận giữa người viết code**. Sống sót được chỉ vì một bug KHÁC (D-90) vô tình
   ép mọi ca đi làn người. **Hai bug che nhau.**
3. **Comment hứa một guard chưa tồn tại** — `disburse_guard.py` ghi 2 lần rằng test chống tái
   phát sẽ đỏ; test đó chưa được viết. Architect chặn commit. Bài học: comment sai **nguy hơn**
   không có comment, vì nó làm người sau NGỪNG kiểm tra.
4. **Chính playbook architect dạy `git add -N .`** ở bước review → đánh dấu 11MB mp4 thành
   intent-to-add, `git commit -a` là vào lịch sử vĩnh viễn. Người giữ luật "cấm `add -A`" tự mở
   cửa hậu cùng hậu quả bằng một lệnh khác tên. → Sửa `architect.md §C` sang
   `git diff --no-index` (không đụng index), ⛔ cấm `-N`, kèm cách gỡ.
   **Cái chặn được lần này là team-lead soát `git status` — tức vẫn là NGƯỜI, chưa phải cơ chế.**

---

## 5. Sổ ngoại lệ (§6b — architect duyệt)

| Mục | Lý do chấp nhận | Ngày | Điều kiện xét lại |
|---|---|---|---|
| FE 2 errors `scrollIntoView` (jsdom) | Hạ tầng test, tồn tại TRƯỚC đợt (chứng minh bằng stash-baseline), không ảnh hưởng assertion | 24/8 | Khi nâng jsdom/vitest |
| `orch.promptsize` `.info()` không ghi ra | Root logger mặc định WARNING nuốt `.info()`. **Nhánh `.warning()` (dây bảo hiểm >60KB) VẪN chạy** — chỉ mất telemetry xu hướng | 24/8 | Khi cấu hình logging tập trung |
| `gated.py` 420 LOC > 400 | Trong ngưỡng mềm ±10% (440). Tách lúc này = đụng lõi 4-bước tx có 33 money-test neo vào | 24/8 | Nếu vượt 440 |
| `store.py` 589 · `main_session.py` 454 LOC | Xem D-93 | 24/8 | D-93 |

---

## 6. Còn treo — KHÔNG mục nào bị bỏ quên

**Cần người quyết (không phải việc kỹ thuật):**
- ~~`latest_verdict` bỏ qua `loan_amount_vnd`/`loan_type`~~ → **ĐÃ XỬ ngay sau khi đóng đợt**
  (D-98, 24/8, lead decide-and-log): tầng-2 auto giờ đòi verdict PHỦ ĐỦ số tiền + loại vay của
  chính ca đang giải ngân. Còn treo từ D-96: **staleness** (tuổi assessment — verdict cũ bao lâu
  vẫn dùng được) + **`reason` cho nhánh human** (người duyệt vẫn nhận phiếu mù) — chờ người chốt.
- **Hai sổ không nối:** `loans` vs `applications`, cửa khách chỉ thấy `applications`. Xem D-97.
- **MAIN trả thẳng ca đơn-phòng?** `bench/REPORT.md` cho 5 thắng / 5 thua / 5 hoà, single **nhanh
  + rẻ hơn rõ** ở ca đơn-phòng; cộng với 78s/lượt phần lớn là dispatch+wake. Nhưng nó đổi **câu
  chuyện sản phẩm**, không phải quyết định kỹ thuật.

**Nợ kỹ thuật đã ghi nhận, chưa làm:**
- **S17 (bench) chưa đóng sổ** — `bench/REPORT.md` + 30 grade + 15×2 response đã có thật
  (architect xác minh sự tồn tại), nhưng **không có `end_sprint_17.md`**. Architect KHÔNG tự viết
  hộ vì không tự chạy lại được số của nó → team-lead quyết ai đóng.
- `end_sprint_10.md` cũng không có (S9+10 gộp, ghi trong CURRENT.md).
- Legal ask-before-lookup mới ở tầng SKILL · biên nhận double-disbursement chưa chặn xuyên-ca ·
  APP05 seed tự mâu thuẫn · Control Tower chậm chưa đo · `bench/run_multi.py` hardcode `:8000`.

---

## 7. Trạng thái cuối

- Cây git sạch; còn đúng 3 file `??` **cố ý không commit**: `demo/demo-film.mp4` (8.3M),
  `demo/demo-film-2x.mp4` (3.1M), `frontend/vercel.json` — chờ người quyết.
- **Chưa push.** 16 commit ahead `origin`. `origin` đang khoá push theo lệnh người dùng;
  remote `private` = `github.com/tinhnguyen0110/shb-digital-private`. Push chờ lệnh.
- `CLAUDE.md` + `.claude/` bị `.gitignore` (bảo vệ repo public — `.mcp.json` chứa key thật) →
  mọi sửa playbook/luật trong đợt này **chỉ sống trên đĩa**. Chờ người quyết hướng xử lý.
