# Sprint 22 — Plan

<!-- Plan này VIẾT MỚI ngày kickoff (không có draft trước — S21/S20 đóng với hàng đợi build rỗng;
     backlog S22 đến qua spawn prompt của team-lead 24/8, đúng đường §A playbook architect).
     1 SOURCE OF TRUTH. Sửa IN-PLACE, không viết file thứ hai. -->

**Objective:** Dọn DRIFT giữa sổ sách/cấu hình và code thật — 3 chỗ tài liệu đang nói sai về hệ,
2 chỗ default cấu hình đang là bẫy, và 1 lỗ đo lường (chuẩn PROD áp bất đối xứng BE/FE). Kết sprint
bằng MỘT khoá máy để lớp drift "prompt gọi sai tên tham số/tool" không tái phát bằng lời dặn.

**Theme:** drift-cleanup + biến lời-dặn thành cơ chế (N2 áp cho chính đội build, không chỉ cho agent).

**Baseline test count:** BE **612 passed / 14 skipped** (626 collected) · FE **336** — architect tự
chạy 24/8 trước kickoff. end_sprint phải ≥ số này.

**Ranh giới sprint (team-lead chốt):** giữ NHỎ, không đụng vùng tiền (`gated.py`/`verdict.py`/
`disburse_guard.py`), không đụng `roles/**` (N1). PR#9 có thể được sếp chốt bất cứ lúc nào —
mọi thay đổi ở đây phải đảo được bằng 1 revert nhỏ và không tạo xung đột mới ở vùng lõi.

---

## Tasks

### T22-1 — bench/README.md: hạ 2 blocker ĐÃ CHẾT
- **Assignee:** architect
- **Mô tả:** `bench/README.md` đang liệt kê blocker "bảng `products` không tồn tại trên Postgres
  `shb`" và "`ops_disburse` không bao giờ auto-approve do mismatch key `amount`/`amount_vnd`".
  Cả hai ĐÚNG tại thời điểm viết (S17, 19/7) và SAI hôm nay: `products` có thật trong DB `shb`
  (port S12), key mismatch chính là D-90 đã vá 23-24/8. Sửa tại chỗ + ghi ngày, **không xoá lặng**
  (giữ vết "đúng lúc nào, hết đúng lúc nào" — sổ mất giá trị nếu chỉ còn trạng thái hiện tại).
- **Dependency:** none
- **Verification:** `psql …/shb -c "\dt"` có `products` (đã chạy: có, trong 30 bảng) · `verdict.py::
  disburse_decision` đọc cả `amount` lẫn `amount_vnd` (đã đọc code: có) · README sau sửa không còn
  câu nào khẳng định 2 điều trên ở thì hiện tại, và có dòng "sửa 24/8 — lý do".

### T22-2 — ROADMAP.md: bù S14→S21
- **Assignee:** architect
- **Mô tả:** `sprints/ROADMAP.md` dừng ở S13 trong khi 8 sprint đã đóng sau đó (gồm 2 thứ lõi:
  per-role routing S20, purpose-resolver S21). Chính ROADMAP tự khai "cập nhật CÙNG commit đóng mỗi
  sprint" → lời hứa đang bị vi phạm. Bù đủ S14–S21 theo khuôn có sẵn (theme · gate · commit),
  nguồn = `sprints/end_sprint_*.md` + `CURRENT.md`, KHÔNG viết lại từ trí nhớ.
- **Dependency:** none
- **Verification:** mọi sprint có `end_sprint_X.md` đều có mục tương ứng trong ROADMAP; số commit +
  số test mỗi mục khớp `CURRENT.md` (đối chiếu từng dòng, không ước lượng).

### T22-3 — MAIN_SKILL: `income_override` → `income_override_vnd`
- **Assignee:** backend
- **Mô tả:** `backend/app/orch/main_skill.py` (nhánh HOÀ GIẢI CÓ NGHI THỨC) nói `credit_assess` có
  tham số `income_override`; tên thật trong `roles/credit/functions.py` là `income_override_vnd`.
  Không chí mạng (`run_labpack_fn` chặn param lạ bằng `bad_param` 4-field có hint) nhưng là một
  round-trip lãng phí ở đúng nhánh hiếm được đo. Sửa ĐÚNG 1 token, không viết lại đoạn.
- **Dependency:** none (nhưng đi CÙNG commit với T22-5 — T22-5 chính là khoá máy bắt được lỗi này)
- **Verification:** `grep -n income_override backend/app/orch/main_skill.py` chỉ ra
  `income_override_vnd` · T22-5 chạy XANH trên tên mới và ĐỎ trên tên cũ (chứng minh khoá cắn thật).

### T22-4 — vite.config: default trỏ đúng cổng canonical + mock KHÔNG còn là mặc định của dev
- **Assignee:** frontend
- **Mô tả:** hai bẫy đã ăn cả team-lead lẫn architect trong 1 phiên (D-74), hiện đang được trị
  bằng một đoạn văn trong CLAUDE.md — tức LỜI DẶN, đúng thứ N2 nói là không đáng tin:
  (a) `vite.config.ts` default `VITE_API_PROXY_TARGET ?? 'http://localhost:8000'` — lệch canonical
  `:8888`; (b) `server.port: 5173` — lệch canonical `5555`; (c) `USE_MOCK_API =
  import.meta.env.VITE_USE_MOCK_API !== 'false'` → `npm run dev` TRẦN chạy mock, không bắn API thật.
- **Dependency:** none
- **Verification:** xem `## Logic/Algorithm` trong dispatch — 3 tiêu chí đo được, trong đó bắt buộc
  **FE 336/336 giữ nguyên** (đảo default mock mà làm rơi test = sai cách, không phải "test cũ hỏng").

### T22-5 — KHOÁ MÁY: drift giữa prompt VỎ và SCHEMAS thật của tool
- **Assignee:** backend
- **Mô tả:** lớp lỗi mà T22-3 là một ca cụ thể — text prompt do VỎ viết gọi tên tool/tham số lệch
  với `SCHEMAS`/`REGISTRY` thật, không test nào kêu. Dựng guard theo đúng khuôn
  `test_decisions_no_duplicate_ids.py` (khoá máy rẻ, đọc nguồn thật, fail cứng kèm gợi ý sửa).
  **Chỉ soi text VỎ SỞ HỮU** — `main_skill.py`, `main_prompts.py`, `roles/*/SKILL.present.md`
  (D-36 vỏ viết). **TUYỆT ĐỐI KHÔNG assert lên `roles/*/SKILL.md`** (LAB sở hữu — N1: test đỏ vì
  nội dung ta không có quyền sửa = khoá vô dụng, phải báo architect chứ không tự đồng bộ).
- **Dependency:** none (T22-3 là ca thử của nó)
- **Verification:** guard ĐỎ trên `main_skill.py` chưa sửa T22-3 và XANH sau khi sửa · 0 false
  positive trên toàn bộ text VỎ hiện tại · thêm ≥4 unit test cho chính guard (near-miss bắt được ·
  tên đúng không bị bắt · tool-shape không tồn tại bị bắt · `roles/*/SKILL.md` KHÔNG bị quét).

### T22-6 — Chuẩn PROD ≤400 LOC: sửa chỗ áp BẤT ĐỐI XỨNG
- **Assignee:** architect
- **Mô tả:** BE có 3 file vượt 400 đều đã vào sổ ngoại lệ đàng hoàng (`store.py` 599 ·
  `main_session.py` 468 · `gated.py` 426); FE có `api/mock.ts` 585 và
  `hooks/useWorkspaceController.ts` 444 **không có waiver nào**, và 2 file test BE (537/532) cũng
  vậy. Tức thước đang đo một bên chặt một bên lỏng — không phải vì ai lười, mà vì **lệnh đo trong
  `architect.md §C` không phân biệt production code với test/fixture**. Sửa THƯỚC (kèm lý do), rồi
  áp thước mới một lượt cho cả 2 phía; cái nào vẫn vượt sau khi sửa thước thì hoặc waiver có điều
  kiện, hoặc thành task refactor — không để trạng thái lửng.
- **Dependency:** T22-4 (mock.ts chỉ thực sự là test-support SAU khi dev không còn mặc định dùng mock)
- **Verification:** lệnh §C mới chạy ra danh sách vượt ngưỡng; MỌI mục trong danh sách đó có đúng
  một trong hai: dòng waiver (lý do + ngày + điều kiện xét lại) hoặc task refactor có id. Không mục
  nào không được nhắc tới.

---

## Không làm trong sprint này

- Không đụng `gated.py` / `verdict.py` / `disburse_guard.py` (vùng tiền — PR#9 đang treo ở đúng đó).
- Không refactor `store.py` / `main_session.py` (waiver D-93 còn hiệu lực; refactor = task riêng
  khi user muốn).
- Không đụng `roles/**` (N1).
- Không bật `role_models` cho `m1` (đánh đổi baseline bench — quyết định của sếp, D-112).
- Không commit `demo/*.mp4` / `frontend/vercel.json` (file của sếp — chờ sếp).

---

## Kickoff — 2026-08-24

**Drift since plan:** không áp dụng theo nghĩa thường — plan này VIẾT MỚI trong ngày kickoff, sau
khi architect (phiên mới, tiếp quản 24/8) tự chạy lại baseline và tự đọc code 7 trụ thay vì tin sổ.
Backlog đến từ spawn prompt team-lead, không suy từ SPEC. Ba dữ kiện của hiện trạng đã được KIỂM
bằng lệnh chứ không giả định:
- BE 612/14-skip + ruff sạch + FE 336 + typecheck 0 — số trong `CURRENT.md` ĐÚNG.
- 4 khoá đồng bộ LAB chạy THẬT (LAB sibling có trên máy) → **20/20 pass**, N1 đang được giữ bằng máy.
- 2 blocker trong `bench/README.md` đã chết (query DB + đọc `verdict.py`) — đây là T22-1.

**Plan revisions:** none (bản đầu). Ghi nhận MỘT căng thẳng trong chỉ thị và cách architect xử:
team-lead vừa liệt kê T22-3 (sửa `MAIN_SKILL`) vào danh sách duyệt, vừa đặt điều kiện chung
"không đụng `backend/app/orch/**`". `main_skill.py` NẰM TRONG `orch/`. Xử theo nguyên tắc mục-cụ-thể
thắng-điều-kiện-chung, VÀ vì lý do đằng sau điều kiện chung (tránh đụng độ khi sếp chốt PR#9) không
bị vi phạm: T22-3 sửa đúng 1 token trong file prompt 76 LOC, không có logic, revert bằng 1 dòng.
T22-5 cũng chạm `orch/` nhưng chỉ ĐỌC (file test nằm ở `backend/tests/`). Đã báo lại team-lead.

**Final task list (chốt dispatch):**
- T22-1 → architect — `bench/README.md` không còn khẳng định 2 điều đã sai, có dòng ghi ngày+lý do.
- T22-2 → architect — ROADMAP có đủ S14–S21, số khớp `CURRENT.md` từng dòng.
- T22-3 → backend — `main_skill.py` chỉ còn `income_override_vnd`; T22-5 đỏ-trước/xanh-sau.
- T22-4 → frontend — 3 default đúng canonical, `npm run dev` trần bắn API thật, FE 336/336 giữ.
- T22-5 → backend — guard drift SKILL↔SCHEMAS sống, ≥4 test cho chính guard, 0 false positive.
- T22-6 → architect — thước §C phân biệt prod/test; mọi file vượt ngưỡng có waiver hoặc task, không lửng.

**Thứ tự thi hành:** T22-3 + T22-5 (backend, cùng người, T22-5 là khoá của T22-3) ∥ T22-4 (frontend)
chạy SONG SONG ngay — không task nào gating task nào. T22-1/T22-2 architect làm cùng lúc. T22-6 chốt
SAU T22-4 (phụ thuộc kết quả mock.ts). Tester vào sau khi backend+frontend nộp.
