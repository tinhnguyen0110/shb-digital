# Sprint 22 — End

**Theme:** dọn drift sổ-sách ↔ code + biến lời-dặn thành cơ chế (N2 áp cho chính đội build).
**Commit:** `8077a48` (T22-1/T22-2 + plan) · `26c837e` (T22-3/T22-5 + D-113→D-119) ·
`51e632b` (T22-4) · `{{đóng}}` (end/CURRENT/draft S23).

> Sprint này khởi từ overview của architect MỚI tiếp quản (phiên cũ nghỉ vì ngữ cảnh nặng). Không
> có task tính năng nào — toàn bộ là **chỗ hệ TỰ NÓI SAI VỀ CHÍNH NÓ**. Ba drift tìm được đều cùng
> một hình dạng: một người phát hiện đúng, ghi vào file, rồi không có cơ chế nào đọc lại.

## Kết quả từng task

### T22-1 — bench/README.md hạ 3 caveat đã chết — **done**
- **Bằng chứng (tester spot-check ĐỘC LẬP, không nhận lời khai architect):**
  `psql .../shb -c "\dt"` → có `products`; `select count(*) from products` → **13**; migration
  `a3f7e1d92b40_s12_products_customers_segment_t125fix.py` tồn tại thật · đọc `verdict.py::
  disburse_decision` xác nhận đọc CẢ `amount`/`amount_vnd` + `loan_id`/`application_id` (D-90) ·
  `SCHEMAS['credit_assess']['params']` → có `income_override_vnd`.
- **Deviation:** none. Giữ nguyên văn bản gốc + đánh dấu trạng thái tại chỗ thay vì xoá — caveat mất
  giá trị nếu chỉ còn trạng thái hiện tại mà không còn "đúng lúc nào, hết đúng lúc nào".
- **Điểm đáng giữ:** caveat #3 mô tả ĐÚNG hiện tượng (`ops_disburse` không bao giờ auto) nhưng kết
  luận SAI nguyên nhân — tin theo một comment trong `gated.py` nói "siết chặt cố ý". Thực tế là
  **bug D-90**, sống 1 tháng vì fail-closed nên trông an toàn. Bài học ghi thẳng vào file:
  **có comment nói "đây là cố ý" KHÔNG phải bằng chứng rằng nó cố ý.**

### T22-2 — ROADMAP bù S12 + S14→S21 — **done**
- **Bằng chứng (tester đối chiếu TỪNG DÒNG với `CURRENT.md`):** test count khớp 100%
  (514/549/637/533/575/600/612 BE + FE tương ứng) · commit hash khớp 100% (8 cụm) ·
  `git log --oneline 52ea649 -1` và `a0f918c -1` ra commit THẬT khớp nội dung S12 ·
  `end_sprint_12.md` tồn tại và khớp mô tả.
- **Deviation:** none. Ghi thêm luật đọc: **SỐ HIỆU SPRINT ≠ THỨ TỰ CHẠY** (S12 sau S15 · S17 đóng
  hồi tố · S21 trước S20 theo D-109) và vì sao cố ý không renumber.

### T22-3 — `income_override` → `income_override_vnd` — **done**
- **Bằng chứng:** `grep -n income_override backend/app/orch/main_skill.py` → chỉ còn `_vnd`;
  diff đúng **1 token** (architect soát `--cached` trước commit).
- **Deviation:** file nằm trong `backend/app/orch/**` mà lead đặt điều kiện chung "không đụng".
  Xử theo mục-cụ-thể-thắng-điều-kiện-chung (lead liệt kê đích danh task này), giữ footprint 1 token,
  revert bằng 1 dòng. Đã báo lead, ghi trong Kickoff của plan.

### T22-5 — khoá máy drift prompt-VỎ ↔ SCHEMAS — **done**
- **Bằng chứng (tester TỰ TAY, không nhận output implementer):**
  · đỏ-trước/xanh-sau: đảo ngược 1 token trên file THẬT (KHÔNG `git stash` — `main_skill.py` đang
  mang diff chưa commit của người khác) → **2 test FAIL đúng kỳ vọng**, message gợi ý đúng
  `income_override_vnd`; phục lại → **10/10 xanh**
  · tự gieo drift MỚI `orch_dispath(` → guard bắt ngay; phục lại `git status` sạch
  · `collect_scanned_texts()` chạy tay → đúng 4 file, `roles/legal/SKILL.md` KHÔNG có mặt (N1 giữ
  bằng máy, không phải bằng lời)
  · suite: **622 passed / 14 skipped** (612 baseline + 10 mới), `ruff check` sạch, 145 files formatted.
- **Deviation:** 0 allowlist (chưa cần). Tách 2 file để giữ ≤400 LOC/file. Cutoff giữ 0.85 —
  backend-2 **đo ratio thật 0.882** thay vì tin con số dispatch đưa.

### T22-4 — default cấu hình FE hết là bẫy — **done**
- **Bằng chứng (tester CHẠY THẬT 4 cửa, scratch port 5559-5562, không đụng `:5555`):**
  · trần → 6 request `/api/` đều 200, `initiatorType:"fetch"`, **transferSize 455/332 bytes**
  (bytes thật qua wire — mock in-memory không sinh resource-timing entry); `curl :8888/api/health`
  200 cùng lúc (loại giả thuyết backend-chết→fallback); `curl /api/conversations` không cookie →
  **401** (backend thật có auth thật, không phải mock luôn-200)
  · `=true` → CHỈ 5 request module `/src/api/*.ts`, tuyệt đối không `/api/me|notifications|conversations`
  · rỗng và rác `xyz` → đều ra API thật, khớp comment trong code
  · strictPort: `npx vite --port 5555` khi cổng bận → fail cứng exit 1, không nhảy cổng
  · FE **336/336**, typecheck 0 lỗi.
- **Architect đo độc lập** trên `:5555` dựng lại bằng `npm run dev` TRẦN: proxy → 200 trong khi
  `:8000` KHÔNG có gì listen — **bằng chứng phân biệt được** (nếu còn default `:8000` thì phải
  ECONNREFUSED, không có giả thuyết thứ hai).
- **Deviation:** architect trả lại 1 vòng — `mock.ts` và tooltip `Workspace.tsx` còn mô tả luật CŨ.
  Tìm ra bằng bước săn-lỗ-hổng-lân-cận (`grep` mọi consumer của `USE_MOCK_API`: `Dockerfile` an
  toàn, `App.test.tsx` vẫn đúng, 2 chỗ kia sai). Sprint tên là dọn drift thì không được đẻ drift mới.

### T22-6 — thước ≤400 LOC áp bất đối xứng — **done, qua 1 vòng FAIL**
- **[FAIL] vòng 1 (tester, mức chặn-gate):** lệnh §C như-đã-ghi chạy ra **output RỖNG**, không phải
  sai 1 file mà mất cả 4. Gốc: `git diff --name-only HEAD` + `git ls-files -o` **không bao giờ liệt
  kê file đã-commit-và-không-đổi** → trên working tree sạch nó trông y hệt "toàn hệ sạch".
  Architect lúc đo có chèn thêm `git ls-files` vào lệnh chạy tay nhưng **ghi vào sổ bản không có**.
- **Sửa:** tách 2 lệnh theo mục đích — (a) soát DIFF sprint đang làm, (b) AUDIT toàn repo — bộ lọc
  `F=` đặt một lần dùng chung, `--diff-filter=ACMR` để file đã xoá không lọt vào `wc -l`.
- **Bằng chứng (tester chạy nguyên văn bản sửa):** (a) → 0 dòng (đúng: S22 không đẻ file >400) ·
  (b) → đúng 4 file đúng LOC `gated.py` 426 · `main_session.py` 468 · `store.py` 599 ·
  `useWorkspaceController.ts` 444 · đối chiếu `architect.md §C` ↔ `DECISIONS.md D-113` không lệch.
- **Vá thêm cuối sprint:** cả 2 lệnh phải mở đầu `cd "$(git rev-parse --show-toplevel)"` —
  `git ls-files` in path theo CWD còn bộ lọc viết theo gốc repo → chạy từ `frontend/` ra **kết quả
  SAI mà trông hợp lý**. Architect dính đúng bẫy này **3 lần trong một sprint**.
- **Deviation:** phần sửa nằm ở `.claude/agents/architect.md` — file GITIGNORED, nên bản có-version
  là D-113 trong `DECISIONS.md`. (Sếp đã quyết bỏ qua chuyện `.claude/` ngoài git.)

## 3 Quality Gates

- [x] **Gate 1 — API** — *n/a*: sprint không thêm/đổi endpoint nào. Bề mặt API không đụng
      (T22-4 chỉ đổi cấu hình proxy phía dev-server, không đổi contract). ☑ integration test cũ pass
      (nằm trong 622) ☑ không primitive ngoài SPEC ☑ error format không đụng.
- [x] **Gate 2 — Function** ☑ unit test cho function mới: 10 test cho chính guard, assert hành vi
      quan sát được (đỏ/xanh, bắt/không-bắt) ☑ 612 test cũ pass ☑ edge: text rỗng · `SCHEMAS` thiếu
      `params` · `roles/` thiếu → skip sạch · env rỗng/rác ☑ error path nói rõ (guard fail CỨNG kèm
      gợi ý; `USE_MOCK_API` rác → false, không văng) ☑ typecheck sạch (`ruff check` + `tsc` 0 lỗi)
      ☑ **không test tự-xác-nhận** — tester tái hiện độc lập, tự gieo drift mới, không dùng output
      implementer ☑ FE tự-verify bằng Chrome (frontend + tester + architect, 3 lượt độc lập)
      ☑ chuẩn PROD pass (lệnh (b): 4 file, 3 có waiver + 1 waiver mới dưới đây).
- [x] **Gate 3 — Sprint** ☑ số liệu TỰ CHẠY LẠI độc lập (architect tự chạy BE 622 và FE 336 tại
      thời điểm commit, không chép báo cáo) ☑ architect đọc TRỌN function, không chỉ diff
      (`_drift_guard_helpers.py` 198 LOC đọc hết; diff FE đọc hết + grep mọi consumer)
      ☑ tester 100% (T22-1/2 PASS · T22-6 FAIL→FIXED→CONFIRMED · T22-5 PASS · T22-4 PASS 4 cửa)
      ☑ 622 ≥ 612 và 336 ≥ 336 ☑ phát hiện ngoài-scope đã ghi (dưới) ☑ commit format
      `docs(sprint-22)`/`feat(sprint-22)` ☑ invariant SPEC §15 không bị đụng — sprint không chạm
      đường ghi, phanh, event, hay card ☑ **UNVERIFIABLE: không mục nào** — mọi claim đã tự chạy
      lại hoặc tester spot-check.

## Test counts

- **Baseline (đầu sprint):** BE **612** passed / 14 skipped · FE **336**
- **Sau sprint:** BE **622** passed / 14 skipped (+10 test guard) · FE **336** (không đổi — T22-4
  cố ý giữ mock mặc định cho `MODE=test` chính là để 336 test không phải sửa một dòng)

## Findings ngoài scope (flag cho sprint sau)

- **`Lobby3D.blink()` chạy `requestAnimationFrame` vô hạn** khi Landing hero có agent `status='run'`
  (3/5 agent demo cố định 'run') — đốt GPU/pin thật, chưa đo mức độ. frontend đã ghi 3 ý tưởng sửa
  rẻ vào `.claude/agent-memory/frontend/lobby3d-blink-raf-infinite-when-run.md`, KHÔNG sửa. Không
  nhét vào S22 vì chạm `Lobby3D.tsx` — vùng PR#9 có đụng.
- ~~**Số run của spot-rerun S17 có thể lệch**~~ — **ĐÓNG cùng ngày, KHÔNG có lệch: "4 case/7 run"
  GHI ĐÚNG.** Nghi vấn ban đầu: tester tự thấy trí nhớ mình ra ~6 run. Đếm lại bằng file + git log
  (không đoán theo trí nhớ): `bench/responses-rerun-2026-08-24/` có **10** file, nhưng thuộc **2
  ĐỢT KHÁC NHAU** — (a) spot-rerun S17 gốc, commit `9b21d6b` 07:38 24/8: 3 case × 2 runner
  (CR-01 · TRAP-02 · TRAP-03) + `multi/BR-01-phanh-disburse.md` (case thứ 4, chỉ multi) = **7 run /
  4 case, KHỚP CHÍNH XÁC**; (b) đợt SAU riêng, commit `6508e60` 09:48 24/8 "evidence CR-01 ×3
  mode-data — D-107": 3 file `CR-01-floor.run{1,2,3}.md`, xảy ra SAU khi số đã chốt vào sổ nên
  **đúng đắn không bị gộp**. 7+3=10, khớp hoàn toàn với lịch sử 2 commit.
  `end_sprint_17.md`/`ROADMAP.md`/`CURRENT.md`/`REPORT.md §ERRATA` **không cần sửa gì**.
  **Giữ mục này trong sổ dù kết luận là "không có lỗi"** — để phiên sau đọc thấy nghi vấn ĐÃ được
  đóng bằng bằng chứng, khỏi điều tra lại. Một nghi vấn bị xoá đi trông y hệt một nghi vấn chưa
  ai từng nêu.
- **Guard T22-5 known-limitation** (đã vào D-119): prompt viết dưới dạng ĐỐI SỐ của lời gọi hàm nằm
  ngoài tầm quét. Tester xác nhận lỗ hổng CÓ THẬT bằng synthetic nhưng **0 ca sống nào** dùng
  pattern đó. Điều kiện xét lại: có prompt mới kiểu đối-số → mở rộng `extract_prompt_text()` bắt
  `ast.Call.args`, đo lại 0-false-positive.
- **`handoff/`** (2 file, xuất hiện 14:44 giữa sprint) — không phải sản phẩm của task nào trong S22.
  KHÔNG commit, KHÔNG xoá, KHÔNG đoán là debris (D-74). Hỏi chủ trước.

## Ngoại lệ đã ký

| Mục | Lý do chấp nhận | Ngày | Duyệt | Điều kiện xét lại |
|---|---|---|---|---|
| `frontend/src/hooks/useWorkspaceController.ts` 444 LOC (>400) | Vượt ngưỡng mềm 440 đúng **1%**. Đây là bản TÁCH có chủ đích (state kéo khỏi `Workspace.tsx` để component mỏng); cắt tiếp sẽ rải state ra nhiều file và làm luồng SSE→UI khó lần hơn — ngược mục đích của chính luật. Áp thước mới (D-113) lần đầu nên nó mới lộ ra, không phải nợ mới sinh. | 2026-08-24 | architect | Vượt **480 LOC**, hoặc PR#9 chốt phần FE làm file này bị viết lại → tách khi đó |
| `store.py` 599 · `main_session.py` 468 | Xem D-93 (giữ nguyên) | — | — | D-93 |
| `gated.py` 426 | Trong ngưỡng mềm 440; tách lúc này = đụng lõi 4-bước tx có 33 money-test neo vào | — | — | Nếu vượt 440 |
| 2 uncaught `scrollIntoView` (jsdom) khi chạy FE test | Hạ tầng test, tồn tại TRƯỚC sprint, không ảnh hưởng assertion | — | — | Khi nâng jsdom/vitest |

**Sổ ngoại lệ không dài thêm vì lỗi mới** — mục duy nhất được ký trong S22 là hệ quả của việc lần
đầu áp một cái thước ĐÚNG, tức là nợ cũ lộ ra chứ không phải nợ mới sinh.

## Bài học sprint (viết cho phiên sau, không phải để kể công)

1. **Ba drift tìm được đều cùng một hình dạng:** người phát hiện đúng → ghi vào file → không cơ chế
   nào đọc lại. `bench/README.md` báo đúng lỗi `income_override` từ **19/7** và nằm im hơn một
   tháng. Cho nên deliverable thật của sprint không phải 3 chỗ sửa chữ, mà là **T22-5: cái cơ chế
   đọc-lại**.
2. **Thước hỏng phải NỔ, không được im.** T22-6 vòng 1 trả về rỗng — trông y hệt "sạch". Đó là
   false-negative im lặng, nguy hơn không có thước. Và nó xảy ra với chính cái thước đo chuẩn PROD.
3. **"Có comment trong code nói đây là cố ý" không phải bằng chứng rằng nó cố ý.**
4. **Sửa hành vi mà quên câu chữ mô tả nó = drift mới ngay trong sprint dọn drift.** Bắt được bằng
   bước săn-lỗ-hổng-lân-cận, không phải bằng đọc diff.
