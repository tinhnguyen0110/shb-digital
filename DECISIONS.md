# DECISIONS — sổ ngoài-dự-tính (mới nhất trên cùng)

> ① VƯỢT-SPEC: tình huống spec không lường. ② TỰ-QUYẾT: phương án agent chốt khi vắng người.
> Format: `quyết gì — vì sao — cách đổi`. NGƯỜI đọc lại async + override (human-wins).
> Entry đã tiêu hóa vào kit thì xoá — sổ chỉ giữ quyết định CÒN SỐNG (lịch sử đầy đủ: git log).
> **Số hiệu D-NN là DUY NHẤT, không tái dùng** (D-74 §3: cấp số lúc COMMIT, không lúc viết —
> tránh đua số giữa agent song song). Quyết định RIÊNG BIỆT liên quan tới decision cũ dùng hậu
> tố chữ (`D-28b`, `D-28c`, `D-68c`) — vẫn là entry ĐỘC LẬP, không phải cùng 1 quyết định.
> Ghi chú/đóng-lại của CHÍNH decision cũ (không phải quyết định mới) → viết THÊM VÀO entry gốc,
> không mở bullet `D-NN` mới cùng số (kể cả kèm nhãn ĐÓNG/THI HÀNH) — tránh false-duplicate khi
> rà soát máy. `backend/tests/test_decisions_no_duplicate_ids.py` fail cứng nếu có 2 entry
> cùng số bare (không hậu tố chữ).

- **D-119 · T22-5 guard drift SKILL↔SCHEMAS — quét CHỈ literal `return`/`Assign`/`AugAssign`, KHÔNG
  allowlist** — `main_prompts.py` là code Python thật (không chỉ 1 chuỗi như `main_skill.py`); quét
  nguyên văn bản sẽ vồ nhầm token hợp lệ đứng trước `(` (`json.dumps(`, `len(`, `.get(`, SQL
  `count(*)` trong `cur.execute(...)`, log message trong `log.warning(...)`) → allowlist phải phình
  liên tục = đúng thứ N2 cảnh báo (khoá dễ vô hiệu). Xử: `extract_prompt_text()` (`backend/tests/
  _drift_guard_helpers.py`) chỉ bóc string/f-string literal là operand TRỰC TIẾP của `return`/
  `Assign`/`AugAssign` — loại docstring (Expr-statement) và SQL/log (argument của Call) BẰNG VỊ TRÍ
  CÚ PHÁP, không cần allowlist tên hàm (`log.warning`/`cur.execute`...) dễ lỗi thời khi code đổi
  cách gọi. Verify thật: 0 false positive trên toàn bộ `main_skill.py`+`main_prompts.py`+
  `roles/*/SKILL.present.md` hiện tại (`test_no_false_positive_across_all_owned_prompt_text` PASS)
  VÀ vẫn bắt đúng ca T22-3 tái tạo (`test_guard_red_before_t22_3_fix_green_after` PASS, đỏ trên bản
  trước-sửa/xanh trên bản thật). Cutoff near-miss GIỮ 0.85 mặc định dispatch — `income_override` vs
  `income_override_vnd` đo ratio thật 0.882 (`difflib.SequenceMatcher`, không cần hạ). File tách
  làm 2 (`test_prompt_schema_drift.py` 234 LOC + `_drift_guard_helpers.py` 198 LOC) để giữ ≤400
  LOC/file (chuẩn PROD §C). — Đổi: cái giá của "chỉ direct operand" là literal lồng sâu trong biểu
  thức phức (`content[:N] + "…[cắt bớt]"`) không được bắt — nếu sau này cần bắt sâu hơn, mở rộng
  `_literal_text()`/`extract_prompt_text()` trong `_drift_guard_helpers.py`, đo lại 0-false-positive
  trước khi merge (không nới allowlist).
  **KNOWN-LIMITATION (tester xác nhận ĐỘC LẬP bằng synthetic, 24/8 — ghi vì nó CÓ THẬT, không phải
  vì nó đang cắn):** prompt viết dưới dạng **ĐỐI SỐ của một lời gọi hàm** (`_emit(f"...")` thay vì
  `return f"..."`) nằm NGOÀI tầm quét — tester dựng ca giả có tool bịa rành rành trong đối số →
  guard trả 0 vi phạm. Nhưng grep MỌI tên tool thật trong 2 file được quét chỉ ra **0 ca sống nào**
  dùng pattern đó cho prompt (hit duy nhất là một COMMENT, vốn đã ngoài AST string-literal). Nên:
  lỗ hổng cấu trúc THẬT, rủi ro hiện tại BẰNG KHÔNG, **không chặn merge**. Điều kiện xét lại: ai đó
  viết prompt mới theo kiểu đối-số → mở rộng `extract_prompt_text()` bắt thêm `ast.Call.args`, đo
  lại 0-false-positive. Ghi ở đây thay vì để trong đầu, đúng vì lý do sinh ra chính guard này: một
  cảnh báo không có chỗ ở cố định thì một tháng sau không ai đọc lại.
- **D-118 · Luật VỚT TỪ NHÁNH NGOÀI — cherry-pick theo Ý TƯỞNG, không merge theo FILE; và cấm
  sửa hàng rào để lối đi hợp lệ (architect + team-lead, 24/8, nhân PR#9)** — PR#9 (nhánh ngoài đội,
  tách 19/7 trước 54 commit, 1 commit gộp 267 file, thử ghép khô ra 104 xung đột chạm đúng
  `gated.py`/`verdict.py`/`main_session.py`/`store.py`/`auth/router.py`) buộc phải có luật đứng
  trước mọi lần vớt sau này: (1) **KHÔNG `git cherry-pick` một hunk nào vào file vùng tiền** — mọi
  món vớt là VIẾT LẠI trên nền mình, nhánh kia mở tab bên cạnh làm tài liệu; điều kiện commit ở
  vùng tiền là 33 money-test cũ pass + test mới cho hành vi mới. (2) Mỗi món vớt = 1 task có id +
  1 entry sổ ghi rõ **vớt ý gì, KHÔNG vớt gì, vì sao** — để sau này không ai tưởng đã nhận cả cụm.
  (3) **Vớt được cả KỶ LUẬT chứ không chỉ code** — vd nguyên tắc ingress không import `orch`/`store`
  của họ (xem D-116) đáng nhận ngay cả khi không nhận một dòng code nào. (4) Luật nặng nhất:
  **cấm nhận kèm những sửa đổi làm YẾU hàng rào** — nhánh đó sửa `docs/patterns/*` từ "spec cấm
  build" thành "chưa build" và mở D-76 lật SPEC §14 thành "cổng theo bằng chứng", tức sửa hàng rào
  để lối đi của mình hợp lệ. Câu chốt để đời sau đọc: **vớt code còn revert được; vớt nhầm một câu
  chữ như thế thì cái mất là TIÊU CHUẨN.** Muốn lật §14 thì lật tường minh, có người chốt, có entry
  riêng — không lật kèm trong một PR tính năng. — Đổi: user chốt lật §14 → mở entry riêng cho đúng
  primitive đó, luật (1)(2)(4) vẫn giữ.
- **D-117 · Sổ quan sát KHÔNG BAO GIỜ đứng cùng transaction với hành động nó quan sát (architect,
  24/8)** — PR#9 có `shadow_reviews` (ledger máy-đề-xuất vs người-quyết, giá trị thật: chứng minh
  bằng số) nhưng INSERT **cùng tx** với quyết định duyệt → ledger lỗi thì rollback luôn một lệnh
  duyệt hợp lệ. Khuôn đúng đã có sẵn trong nhà, khỏi phát minh: audit của hệ là **append-only,
  fire-and-forget, "audit lỗi không fail request chính"** (SPEC §5, đang chạy ở `orch/audit_emit.py`).
  Phát biểu thành luật chung: người ghi chép làm rơi bút thì cuộc họp vẫn tiếp tục. Áp cho MỌI sổ
  quan sát tương lai (ledger, metric, telemetry, shadow-review). **Ngoại lệ DUY NHẤT đã biết và cố
  ý đi ngược:** biên nhận (`receipt`) của tool gated PHẢI cùng tx với claim — vì nó không phải sổ
  quan sát, nó là **bằng chứng chống thực-thi-đôi**, tách ra là mở cửa sổ nhân đôi tiền (SPEC §4.4).
  Phân biệt: sổ *mô tả* việc đã xảy ra → tách; dữ liệu *quyết định* việc có được xảy ra lần nữa
  không → cùng tx. — Đổi: nếu sau này cần ledger đảm bảo không mất dòng nào, dùng append-only +
  retry/queue riêng, KHÔNG kéo nó vào tx nghiệp vụ.
- **D-116 · Tầng INGRESS không import `orch`/`store` — tệ nhất chỉ đẻ dữ liệu rác, không chạm đường
  duyệt/giải ngân (vớt KỶ LUẬT từ PR#9, team-lead duyệt 24/8)** — module `case_intake` của nhánh
  ngoài **cố ý** không import `orch`/`store`: một cổng vào bị lạm dụng/lỗi thì hậu quả tệ nhất là
  conv rác, không bao giờ chạm được đường phê duyệt hay giải ngân. Đây là ranh giới đúng và mình
  nhận NGAY dưới dạng luật, độc lập với việc có nhận code của họ hay không (chưa nhận — sếp chưa
  chốt định vị). Áp cho MỌI cổng vào tương lai: webhook, embed SDK, LOS/SAHA, import hàng loạt.
  Kèm 3 tính chất của cùng module đó đáng học vì đã giải đúng bài: auth per-source, idempotency
  theo `event_id`, chống payload cũ đè mới. — Đổi: cổng nào bắt buộc phải ghi thẳng vào đường
  nghiệp vụ → phải qua tool gated (§4.4), không phải qua import trực tiếp.
- **D-115 · `assumptions` là BỀ MẶT DÙNG CHUNG vỏ↔LAB — thêm key tự do, đổi/xoá key phải grep
  `roles/**` trước (architect phát hiện + team-lead nâng thành luật đội, 24/8)** — 4 khoá đồng bộ
  LAB (credit byte-identical · legal byte-identical · products/operations AST-identical ·
  `_retrieval` AST) khoá **CODE**, KHÔNG khoá **DỮ LIỆU**. Mà `roles/legal/functions.py::
  legal_classify_profile` đọc CÙNG key `assumptions.auto_approve_max_vnd` với
  `orch/verdict.py::auto_approve_max` (phát hiện gốc: D-105). Nghĩa là đổi tên/xoá một key trong
  `assumptions` là **đổi hợp đồng với LAB mà không test nào kêu** — đúng loại lỗ chỉ lộ sau hàng
  tháng, cùng họ với D-90 (bug sống 1 tháng vì fail-closed nên trông an toàn). Luật: thêm key MỚI
  → tự do; **đổi/xoá/đổi ý nghĩa key đang có → `grep -rn '<key>' roles/` TRƯỚC, và nếu LAB có đọc
  thì đó là việc LAB-first, không phải việc sửa một dòng SQL**. Ghi ngay đợt này (không chờ A1
  của PR#9) vì luật đúng bất kể A1 có được duyệt hay không. — Đổi: nếu sau này tách bảng
  `assumptions` thành 2 (vỏ riêng / LAB riêng) thì luật này thu về phần dùng chung còn lại.
- **D-114 · GỘP VAI là quyết định PHẠM VI DEMO (không phải khuyết tật); 3 vai là HÌNH DẠNG ĐÍCH cho
  bản chạy thật (sếp làm rõ + team-lead chốt khung 24/8 — CHƯA BUILD, entry khoá HÌNH DẠNG để đời
  sau không lắp ngược)** —
  *Hiện trạng và VÌ SAO nó đúng ở đây:* hệ có 2 vai `customer`/`admin`, cùng `require_admin` canh cả
  `POST /api/approvals/{id}/decide` lẫn các trang cấu hình. Đây là **lựa chọn phạm vi CÓ CHỦ ĐÍCH**,
  không phải nợ kỹ thuật: trong hệ demo này **`admin` = bàn QUAN SÁT VẬN HÀNH** (nhìn đội agent làm
  việc, cấu hình, chi phí) — ĐÓ mới là nhân vật chính của cửa ngân hàng, không phải bàn tín dụng; còn
  **"RM" ở đây chỉ là một bước BẤM NÚT KHÉP VÒNG** (duyệt → hệ gửi mail báo khách → chứng minh hành
  trình đi trọn), không phải cán bộ tín dụng chuyên trách. Gộp 2 thứ đó vào một vai là đúng với thứ
  hệ đang muốn kể. **Trang cấu hình cho `admin` là HỢP LỆ trong phạm vi demo** — tiện và có chủ đích.
  *Hình dạng đích khi lên vận hành thật — 3 vai:* **cán bộ tín dụng/RM** quyết từng hồ sơ, không
  thấy trang cấu hình, không đụng ngưỡng/prompt/model · **khối chính sách/QTRR** đặt luật chung
  (ngưỡng, tiêu chí, prompt), không duyệt hồ sơ cụ thể nào · **quản trị hệ thống** hạ tầng/model/chi
  phí, không đụng hai thứ trên. Khi đó **quyền cấu hình PHẢI tách khỏi quyền duyệt phiếu**.
  *Luật kèm theo (áp cho bản chạy thật):* đổi LUẬT (prompt/ngưỡng/tiêu chí) không phải "ai có quyền
  thì bấm" mà đi qua ĐÚNG cơ chế phiếu duyệt sẵn có (`pending→approved→used`, payload_hash trên nội
  dung, biên nhận, audit — SPEC §4.4). Lý do: sao chép cách ngân hàng BAN HÀNH VĂN BẢN NỘI BỘ (soạn
  → thẩm định → cấp ký → hiệu lực từ ngày nào → bản lưu), để trả lời được câu *"hồ sơ này máy tự
  duyệt hôm X, lúc đó quy tắc đang là bản nào, ai ký?"*. **Hai mức TÁCH NHAU: hình dạng gated là
  đích cho production, KHÔNG bắt buộc cho demo.**
  *Hệ quả thi hành — B5 của PR#9 (prompt catalog DB-backed): NHẬN CÓ ĐIỀU KIỆN nếu sếp muốn, không
  từ chối trần.* Lý do QUẢN TRỊ (phân tách nhiệm vụ, thanh tra) **rút lại** — đó là chuyện
  production. Nhưng **2 lý do KỸ THUẬT giữ nguyên vì chúng cắn NGAY TRONG DEMO**:
  **① phá continuity của MAIN** — MAIN là session BỀN resume từ transcript trên disk (SPEC §8) và
  `system_prompt` dựng lại MỖI lượt; prompt DB + cache 60s ⇒ hai lượt liên tiếp của CÙNG một ca chạy
  trên hai bản quy trình khác nhau trong khi transcript liên tục → agent tự mâu thuẫn ngay trước mặt
  giám khảo. Cache 60s không phải rủi ro lý thuyết, nó **bảo đảm** điều đó mỗi lần ai sửa prompt giữa
  giờ. → **Điều kiện: chặn activate khi conv đang có task chạy; hoặc bản mới chỉ áp cho ca MỚI, ca
  đang dở giữ nguyên bản đã dùng.**
  **② thoát khỏi khoá drift** — guard `test_prompt_schema_drift.py` (S22-T22-5, xem D-119) đối chiếu
  tên tool/tham số trong prompt với `REGISTRY`/`SCHEMAS` bằng cách ĐỌC FILE; prompt sống trong DB thì
  static-analysis mù, không code review, không `git blame`, không CI — đúng lớp lỗi `income_override`
  vừa bịt sẽ tái sinh ở dạng không ai bắt được. → **Điều kiện: file trong git là NGUỒN SỰ THẬT, DB chỉ
  là lớp phủ tạm; guard vẫn chạy trên file, và/hoặc mở rộng guard đọc cả bản DB đang active.**
  *Hệ quả thứ hai — **B2 CaseWorkbench LOẠI HẲN khỏi danh sách vớt** (sếp chốt gián tiếp):* nó là bàn
  làm việc cho RM CHUYÊN TRÁCH — persona mà hệ này cố ý không có. Thứ hệ cần chỉ là hàng chờ + nút
  duyệt + lý do, và mình ĐÃ CÓ đủ sau T21-0 (`reason` có số + tuổi assessment mọi nhánh human). Ghi
  vào đây để sau không ai vớt lại. (Module `case_intake` là chuyện khác — xem D-116, vớt KỶ LUẬT.)
  — Đổi/điều kiện xét lại: **khi hệ rời phạm vi demo/thử nghiệm sang vận hành thật với tiền thật** →
  tách 3 vai + tách quyền cấu hình khỏi quyền duyệt + B5 (nếu có) chuyển sang hình dạng gated. Nếu
  sếp quyết không bao giờ có khối chính sách riêng → entry thu về "prompt chỉ đổi qua git" và đóng.
- **D-113 · Thước ≤400 LOC chỉ áp cho PRODUCTION CODE — sửa THƯỚC, không nới tay (S22-T22-6,
  architect 24/8)** — Phát hiện lúc tiếp quản: 3 file BE vượt 400 đều có waiver đàng hoàng
  (`store.py` 599 · `main_session.py` 468 — D-93; `gated.py` 426 — eval 23/8), trong khi
  `frontend/src/api/mock.ts` 585 · `frontend/src/hooks/useWorkspaceController.ts` 444 · 2 file test
  BE (537/532) thì **không ai nhắc tới**. Bất đối xứng này KHÔNG phải do ai lười — do **lệnh đo
  trong `architect.md §C` không phân biệt code sản phẩm với test/fixture/mock**, nên nó vừa bắt
  nhầm (test dài là hệ quả của phủ nhiều ca, cắt nhỏ không ai dễ sửa hơn) vừa bỏ sót (FE chưa
  từng được chạy qua thước này). Quyết: sửa THƯỚC — loại `backend/tests/` · `*.test.tsx?` ·
  `frontend/src/api/mock*.ts` · `.archive/` · **và `roles/`** (LAB sở hữu, khoá byte/AST-identical,
  vỏ không có quyền cắt — `credit` 485/`legal` 473 nằm mãi trong output chỉ tạo danh sách
  không-hành-động-được, và thước mà ai cũng học cách bỏ qua thì hết là thước; drift `roles/` đã có
  4 khoá đồng bộ riêng canh). Kèm **luật KHÔNG-LỬNG**: file nào còn trong output sau khi lọc phải
  có ĐÚNG MỘT trong hai — dòng waiver có điều kiện xét lại, hoặc task refactor có ID; cấm trạng
  thái thứ ba "biết là to nhưng chưa ai nói gì". Áp thước mới một lượt: còn đúng 4 file, 3 đã có
  waiver, `useWorkspaceController.ts` (444, vượt 1% ngưỡng mềm 440) nhận waiver mới trong
  `end_sprint_22.md`. **Lệnh mới chép NGUYÊN VĂN vào đây vì `.claude/` NẰM TRONG `.gitignore`**
  (cố ý — "luật đội + agent playbook không push repo public"), nên bản sửa `architect.md §C` KHÔNG
  có lịch sử git; sổ này là bản lưu duy nhất có version của nó.
  **VÁ THÊM (cuối S22, architect tự dính lần thứ 3 trong cùng sprint): CẢ HAI lệnh PHẢI mở đầu bằng
  `cd "$(git rev-parse --show-toplevel)"`.** `git ls-files` in đường dẫn tương đối THEO CWD trong khi
  bộ lọc viết theo gốc repo → chạy từ `frontend/` ra **kết quả SAI mà trông hợp lý**: `mock.ts` hiện
  thành vi phạm (vì `frontend/src/api/...` không khớp `src/api/...`) còn 3 file BE biến mất. Cùng họ
  với lỗi gốc của D-113: một lệnh trả ra danh sách trông-như-thật thay vì nổ. Ghi chú kèm cho người
  sau: `git status --porcelain` LUÔN in theo gốc repo, còn `git diff -- <path>` và `git ls-files`
  thì theo CWD — hai lệnh nhìn cùng một cây mà nói hai thứ tiếng, và đó là chỗ trượt.
  Bộ lọc chung:
  `F='(^|/)(roles/|backend/tests/|.*\.test\.tsx?$|frontend/src/api/mock(Data)?\.ts$|\.archive/)'`
  · **(a) soát DIFF sprint đang làm:** `cd "$(git rev-parse --show-toplevel)" && { git diff --name-only --diff-filter=ACMR HEAD; git ls-files
  -o --exclude-standard; } | grep -E '\.(py|ts|tsx)$' | grep -vE "$F" | xargs -r wc -l | awk
  '$1>400 && $2!="total"'`
  · **(b) AUDIT toàn repo (dùng lúc đóng sprint + khi áp luật KHÔNG-LỬNG):** `cd "$(git rev-parse --show-toplevel)" && git ls-files | grep -E
  '\.(py|ts|tsx)$' | grep -vE "$F" | xargs -r wc -l | awk '$1>400 && $2!="total"'`
  **⚠️ CẤM dùng (a) cho mục đích (b) — tester bắt lỗi này ngay trong sprint đẻ ra nó, mức chặn-gate:**
  bản đầu tiên của D-113 chỉ có vế (a) nhưng được dùng để "áp thước một lượt toàn hệ".
  `git diff --name-only HEAD` chỉ liệt kê file ĐỔI CHƯA COMMIT, `git ls-files -o` chỉ liệt kê file
  CHƯA TRACK → **không bao giờ liệt kê file đã-commit-và-không-đổi**; chạy trên working tree sạch ra
  **output RỖNG**, trông y hệt "toàn hệ sạch". False-negative IM LẶNG — không ai biết thước hỏng cho
  tới khi có người đối chiếu tay. Con số 4 file/LOC trong entry này luôn ĐÚNG (architect lúc đo có
  thêm `git ls-files` vào lệnh chạy tay nhưng ghi vào sổ bản không có) — sai là ở LỆNH TÁI TẠO, và
  đó mới là thứ đời sau dùng. Bài học đắt hơn cả nội dung sửa: **thước đo mà trả về RỖNG khi hỏng
  thì nguy hơn thước không có** — thước hỏng phải NỔ, không được im.
  `mock.ts` được loại đúng bản chất SAU T22-4 (`USE_MOCK_API` chỉ còn mặc định
  bật ở `MODE==='test'` — nó thôi chạy trong dev/prod). — Đổi: muốn siết lại thì bỏ mục loại trừ
  tương ứng trong `architect.md §C` và mở task refactor cho mọi file lộ ra; muốn nới ngưỡng số thì
  đó là quyết định KHÁC, đừng nới bằng cách lọc thêm.
- **D-112 · Provider `m1` — Ollama on-prem qua tailnet (user cấp 24/8), entry INERT mặc định**
  — user đưa endpoint `http://100.101.124.18:11434` (4 model, có fine-tune `qwen3.8-27b-shb`)
  + lệnh "test thử". Architect test raw: giọng Anthropic PASS, **tool-use PASS** (điều kiện
  sống còn cho sub role), ornith:9b ~4s warm, 27b-shb ~7 tok/s + cold-swap 15GB ~110s. Thi
  hành: entry `m1` trong providers.yaml (pattern `local`, `M1_KEY` chuỗi bất kỳ trong .env —
  Ollama không kiểm) + `sub_model: ornith:9b-q8_0`. KHÔNG bật `role_models` mặc định (bench
  baseline giữ so sánh được; picker FE có m1 cho ai chọn per-conv). Quy tắc vận hành ghi tại
  yaml: ghim 1 model/phiên demo (swap 15GB đắt), demo tương tác dùng ornith, 27b-shb để chỗ
  cần chất. — Đổi: bật per-role = mở comment `role_models` 1 dòng; bỏ provider = xoá entry.
  **CẬP NHẬT cùng ngày — smoke M1-1 qua SDK thật [FAIL] 3/3, ROOT-CAUSED = HẠ TẦNG m1, không
  phải model/repo:** sub legal (SKILL + ~10 tool schema) rỗng hoặc degenerate; tái hiện độc lập
  bằng curl 34KB system + 8 tool → Ollama báo `input_tokens: 2050` = **prompt bị CẮT LẶNG ở
  num_ctx mặc định (~2–4k)**, model không thấy trọn tool schema → không sản xuất được tool_use
  (ca curl nhỏ ~80 token nên PASS). Không sửa được từ client (/v1/messages không nhận num_ctx).
  Điểm sáng hệ: MAIN sau 3 retry TỰ DỪNG + báo minh bạch, KHÔNG bịa verdict pháp lý — fail-open
  đúng hướng. — Cần user trên máy m1: `OLLAMA_CONTEXT_LENGTH=32768` (env của `ollama serve`)
  hoặc Modelfile `num_ctx` rồi smoke lại; entry m1 GIỮ (routing đã chứng minh đúng,
  `route_source='yaml-role'` cả 3 lần).
  **CẬP NHẬT 24/8 (backend-2, lệnh trực tiếp team-lead — architect chết API 529 lúc này) — VÁ
  ĐÃ ÁP + REPRO ĐỘC LẬP XÁC NHẬN:** phiên khác (Mac psa-19) đã Modelfile `num_ctx` cho 2 biến
  thể mới trên CÙNG box m1 (bản gốc chưa xoá — Ollama giữ song song): `ornith-9b-shb`
  (num_ctx=262144) và `qwen3.8-27b-shb` (num_ctx=49152, 27B đo GÃY ở khoảng 57344→59392 nên
  ghim dưới trần đó). Tự verify `/api/show` khớp: `ornith:9b-q8_0` KHÔNG có `num_ctx` (rơi
  default). Sửa `providers.yaml` entry m1: `models[0]`/`sub_model` → `ornith-9b-shb`;
  `qwen3.8-27b-shb` giữ nguyên vị trí; `ornith:9b-q8_0` GIỮ CUỐI danh sách (tương thích ngược —
  conv cũ có thể đã ghi tên này) kèm comment cấm dùng lại.
  Verify LẦN 1 (curl đơn `/v1/messages` 58KB không system-prompt/tool) **KHÔNG phân biệt được**
  old/new — cả 2 báo `input_tokens` bằng nhau VÀ đều recall đúng marker đầu prompt (usage field
  = tokenize(text), không phản ánh cắt ngữ cảnh thật; single-turn không có system+tool cũng
  không tái hiện được tải THẬT của 1 lượt sub). Verify LẦN 2 — **repro ĐÚNG kịch bản M1-1 THẬT**
  (`run_sub_turn` role=legal, conv `3f1dc792-…` C910, prompt gốc, `role_models` qua env
  `SHB_ROLE_PROVIDER_LEGAL=m1`): model CŨ (`ornith:9b-q8_0`) **TIMEOUT 305s, KHÔNG SẢN XUẤT
  ĐƯỢC GÌ** — khớp CHÍNH XÁC 3 fail cũ (degenerate/rỗng). Model MỚI (`ornith-9b-shb`) **PASS
  sạch 193.7s — 5 tool_calls thật** (legal_verify_employment → legal_check_docs →
  purpose_resolve → legal_check_compliance → legal_classify_profile) + văn bản kết luận đầy đủ.
  Root cause num_ctx CHÍNH THỨC xác nhận bằng A/B THẬT, không phải suy luận từ 1 chỉ số usage.
  Tác dụng phụ: repro tạo 2 task row + 1 assessment row (#234, owner C910) trên conv smoke của
  tester — KHÔNG xoá (audit append-only, conv này vốn đã là smoke/test). `:8888` đã RESTART
  (coordinate qua tester — không ai đang chạy) để áp file mới; gặp 1 worker mồ côi kẹt port sau
  `pkill -9 -f uvicorn` (multiprocessing-spawn con không còn "uvicorn" trong cmdline → lọt pattern
  — không phải bí ẩn, kill thêm theo PID cụ thể là xong), health OK sau khi lên lại. `role_models`
  VẪN INERT mặc định — chỉ sửa entry, chưa bật ai. — Đổi: xoá hẳn `ornith:9b-q8_0` khỏi `models`
  khi chắc không còn conv nào tham chiếu tên này (audit `tasks.cost`/`conversations.model` trước).
  **CẬP NHẬT 24/8 (team-lead) — SỬA LẠI NGUYÊN NHÂN: fix THẬT ở TẦNG SERVER, không phải
  per-model.** Team-lead dựng lại đúng HÌNH DẠNG prompt M1-1 (system 77KB + 8 tool, marker Ở
  ĐẦU SYSTEM — khác test backend-2 nhồi marker vào user message): CẢ HAI model (`ornith:9b-q8_0`
  LẪN `ornith-9b-shb`) cùng ăn `input_tokens=19450`, KHÔNG cắt ở 4096 — kể cả bản KHÔNG có
  per-model `num_ctx`. Kết luận: trần 4096 gốc đến từ **`OLLAMA_CONTEXT_LENGTH` (biến env của
  tiến trình `ollama serve`, áp CHO MỌI MODEL)** — phiên Mac psa-19 xác nhận "commit 1" của họ
  vá đúng biến này (trước "commit 2" mới là ghim per-model num_ctx qua Modelfile). Nghĩa là bug
  M1-1 gốc đã được vá NGOÀI REPO (thay đổi hạ tầng máy m1), không phải bởi việc đổi tên model
  trong `providers.yaml` ở note trên.
  **ĐỐI CHIẾU XONG (team-lead, cùng ngày) — mâu thuẫn với A/B của backend-2 (model cũ timeout
  305s vs model mới PASS 193.7s) KHÔNG phải timing server-env, mà là CONFOUND MODEL-RESIDENCY:**
  `/api/ps` lúc đối chiếu chỉ show ĐÚNG 1 model resident trên m1 (`ornith-9b-shb:latest`,
  13.4GB, ctx 262144) — nghĩa là 2 model KHÔNG cùng nằm sẵn trong RAM; khi A/B của backend-2 gọi
  model cũ, Ollama phải NẠP LẠI TỪ ĐĨA + ĐẨY model kia ra (swap ~9.5-13GB, comment yaml đã ghi
  cold-swap 15GB ~110s). 305s timeout trên model NGUỘI+PHẢI-SWAP giải thích được HOÀN TOÀN mà
  KHÔNG cần viện tới cắt-prompt. **KẾT LUẬN: A/B của backend-2 KHÔNG chứng minh được (và cũng
  không bác bỏ được) per-model num_ctx là thứ trị bug — chênh lệch 305s/194s nhiều khả năng là
  chi phí nạp/swap model, không phải chất lượng/context của model.** Giữ nguyên bộ số A/B gốc
  bên trên (không xoá — dữ liệu thật, chỉ diễn giải lại): KHÔNG đọc thành "đã chứng minh per-model
  pin trị bug M1-1" — root cause THẬT (theo bằng chứng `input_tokens=19450` cả 2 model + `/api/ps`)
  là `OLLAMA_CONTEXT_LENGTH` tầng server, đã vá ngoài repo.
  **VẬN HÀNH (đắt giá cho demo, ghi riêng dòng):** m1 chỉ giữ được **1 model resident tại 1 thời
  điểm** — đổi model = trả giá nạp/swap hàng trăm giây (đã 2 lần đo thật: A/B backend-2 + comment
  gốc architect). Demo BẮT BUỘC ghim ĐÚNG MỘT model m1 + làm nóng (warm) TRƯỚC — TUYỆT ĐỐI không
  cấu hình 2 role cùng lúc trỏ 2 model m1 khác nhau (sẽ swap qua lại liên tục, trông như treo).
  **Quyết định thực thi (không đổi lại):** GIỮ per-model pin trong `providers.yaml` (đã sửa ở
  note trên) — nhưng đổi LÝ DO từ "trị root cause M1-1" sang (a) tường minh thắng ngầm-định-server
  (phòng ai đó quên set `OLLAMA_CONTEXT_LENGTH` sau lần restart `ollama serve` sau này — bug gốc
  sẽ tái phát cho MỌI model nếu chỉ dựa vào env server) (b) `qwen3.8-27b-shb` bắt buộc pin riêng
  49152 — lý do NÀY độc lập, KHÔNG liên quan bug 4096 (27B đo thật gãy CPU/OOM ở 57344→59392,
  Mac đo trực tiếp).
- **D-111 · S20 ĐÓNG (per-role routing sống live) + `route_source` gộp jsonb `cost`, không
  migration** — T20-3 chứng minh live: conv 1 ca 3 role → products đi zai/glm-4.5-flash
  (`route_source='yaml-role'`), credit/legal giữ haiku (`'conv'`) — đúng "0 đổi hành vi role
  không khai". Deviation DUYỆT: `route_source` ghi vào CÙNG jsonb `cost` (chỗ field phụ sẵn có,
  mọi consumer guard `cost->>'cost_usd' IS NOT NULL` — soát đổi-phân-bố-input pass) thay vì cột
  mới. Quan sát tester ghi kèm: jsonb `cost` KHÔNG lưu tên provider (bảng per-role phải suy từ
  tên model). — Đổi: cần SQL lọc theo provider thẳng → thêm `provider` vào cùng jsonb (1 dòng
  cùng khuôn); muốn cột thật → 1 migration nhỏ.
- **D-110 · S21 ĐÓNG (3/3 tiêu chí) + catalog purpose 2 TẦNG là deviation ĐƯỢC DUYỆT** —
  (a) `purpose_resolve` tất định biến đồng-xu-4-mode thành đường-thẳng-1-mode: T21-2 đo 6/6
  tới classify không hỏi người, 0/6 D2 (audit đối chiếu resolver-output ↔ classify-input khớp
  1-1), ambiguous thật → hỏi đúng 1 lượt kèm candidates. (b) **Deviation catalog 2 TẦNG**
  (khảo sát T21-1 lật giả định dispatch — spec-reality gap, lỗi spec architect): toàn hệ chỉ có
  6 mã `restricted_purposes` trong DB, KHÔNG có catalog mục-đích-bình-thường → backend-2 thêm
  tầng `category` 7 mã VỎ-ĐỊNH-NGHĨA (vehicle_purchase/home_renovation/home_purchase/education/
  medical/wedding/general_consumption), khai tường minh "không DB backing" qua field `source`,
  precedence restricted-THẮNG-category có test, `basis` không bao giờ rỗng. — Đổi: LAB nào drop
  catalog purpose THẬT → tầng category nhường chỗ (đảo 1 dict trong `purpose_resolver.py`;
  SKILL.present.md đã tự khai điều kiện này).
- **D-109 · User lệnh "chạy hết task còn lại" — architect xếp thứ tự hàng đợi (số cấp lúc
  commit)** — thứ tự chốt: **S21 purpose-resolver TRƯỚC** (nút thống trị D-104, hồ sơ mode đủ
  n=15, và backlog-S18 "đo lại T18-4" bị chặn sau nó) → S20 per-role routing (D-102) → backlog
  S18 còn lại. Số hiệu sprint KHÔNG renumber (S20 đã gắn routing trong sổ) — S21 chạy trước S20,
  ghi rõ trong plan/CURRENT. Kèm 2 món nhỏ: T21-0 `reason` nhánh human + HIỂN THỊ tuổi assessment
  (decide-and-log bản NHẸ — staleness-CHẶN vẫn treo chờ user, chỉ làm phần không-đổi-hành-vi-tiền)
  · FE micro-task quirk modal (sổ ngoại lệ S19). KHÔNG tự xử trong đợt này: mp4/vercel.json (file
  của user) · hai-sổ loans/applications D-97 (re-architecture, ngoài nghĩa "task còn lại") ·
  per-IP rate-limit (điều kiện chưa tới). — Đổi: user đổi thứ tự → nói một câu, mọi sprint độc lập.
- **D-108 · Thu hẹp bề mặt auth — lệnh user 24/8 (2 nhịp), chốt cuối: 2 CỬA (OTP + Google)** — user chốt: bỏ sign-in/login thường; chỉ còn (1) account fix, (2) OTP — tạm bắn code
  trong log server, mở rộng khi có hạ tầng mail, (3) Google. Thi hành (§8 lệnh user thắng, đảo
  được): **UI Login = 3 cửa** (Khách-OTP chính · Google · Nhân-viên-ngân-hàng form user/pass THU
  GỌN), **BỎ form đăng ký password khách khỏi UI** (API /register GIỮ — tests/backward).
  **CẬP NHẬT cùng ngày — user chốt nốt: "OTP luôn cũng được, role mình tự set trong DB"** →
  Login = **2 CỬA** (OTP · Google), bỏ HẲN form user/pass kể cả staff. Cơ chế role KHÔNG cần build:
  `upsert_otp_user` khi row tồn tại trả role HIỆN CÓ không ghi đè + `otp_verify` đúc role từ row
  vào JWT — set role trong DB một lần là đủ (T19-2c bổ sung: seed row `admin-demo@example.test`
  role=admin, pass_hash NULL). API `/auth/login`+`/register` GIỮ ngầm (tests/bench/DEV_SKIP_AUTH
  không đổi). Câu hỏi dài hạn của user ("mở rộng API config role, hay admin ở hệ duyệt app
  KHÁC?") — architect assessment: (a) ngắn hạn API config role = 1 endpoint admin nhỏ, đủ cho
  lab 1-hệ; (b) tách back-office riêng = đúng hướng ngân hàng thật (blast-radius cửa khách ≠ cửa
  vận hành) NHƯNG là re-architecture (Tower/approvals/SSE đang chung app) — chưa cần ở giai đoạn
  này, personas D-56 đã tách đủ theo role trong 1 app; ghi hướng, quyết khi có nhu cầu thật.
  (Ranh cũ "giữ password cho staff" đã được user override — ghi lại để thấy vết: password login GIỮ cho bank staff seed —
  bỏ hẳn là Control Tower/duyệt phiếu chết, vì account ghim OTP hiện `upsert_otp_user` luôn ra
  `role=customer`; user muốn bỏ nốt → cần cơ chế role cho account ghim (làm được, chưa làm khi
  chưa xác nhận). **OTP log-fallback (T19-2c) — đảo một phần fail-closed NHƯNG có phanh máy**:
  env `OTP_LOG_FALLBACK` default OFF · chỉ kích hoạt khi KHÔNG có SMTP · SMTP xuất hiện → fallback
  chết TỰ ĐỘNG bất kể flag (cửa tạm không sống sót lặng lẽ vào prod — tránh lặp bài AIConnect
  LogMailer lọt log tập trung) · log mức WARNING logger auth.otp (root-level nuốt INFO). — Đổi:
  có mail service → tắt/bỏ flag, fallback tự vô hiệu từ trước; muốn bỏ password staff → xác nhận
  với user + thêm role-mapping account ghim.
- **D-107 · SERVER-LEASE cho `:8888` — mở rộng single-writer D-106 sang tài nguyên server;
  án run3-CR-01 chết vì reload** — Sự cố (24/8, tester phát hiện + báo ĐÚNG luật D-74 "ai đang
  sửa → HỎI, không tự suy"): run3 CR-01 mất 602s, MAIN follow-up turn bị `--reload` CẮT GIỮA
  CHỪNG khi backend-2 save `app/auth/otp.py` (T19-1) — task chết câm, 0 lỗi phía model, conv
  "settled giả". GIẢI ÁN: không có intruder — backend-2 làm ĐÚNG dispatch. **Gốc là LỖI ĐIỀU PHỐI
  CỦA ARCHITECT**: kickoff S19 + dispatch T19-1 (code trên server --reload) TRONG KHI biết tester
  chưa nộp CR-01×3 — lần thứ 2 trong ngày architect vi phạm họ luật "đừng đổi nền dưới chân người
  đang đo" (lần 1: idempotent-check trên shb). Câu "server rảnh" của tester trước đó là rảnh-cho-
  việc-BENCH, bị hiểu thành rảnh-hẳn — lời-dặn mơ hồ đúng kiểu bệnh cũ. LUẬT MỚI (lead đề,
  backend-2/tester đồng thuận, architect chốt dạng cuối): **trạng thái "ai đang cầm :8888" nằm ở
  MỘT chỗ = architect** (cùng chỗ với hàng đợi lệnh D-106). (1) Phép đo sống trên server (tester
  khai báo trước khi chạy — kênh D-106 sẵn) ⟺ implementer KHÔNG save file vào `backend/app/**`
  hay `roles/**` (các path --reload watch) — làm nháp ngoài cây hoặc chờ; (2) chiều ngược: đo
  lường không bắt đầu khi implementer đang phiên sửa nóng; (3) mọi câu "rảnh" phải nói RÕ
  rảnh-cho-việc-gì; (4) đường khẩn: cần save gấp khi có phép đo sống → hỏi architect, architect
  hoãn một trong hai — không ai tự phán "chắc không sao". Kết quả vận hành: run3 INVALID (không
  vào mode-data) · run2 phụ chứng 1 card encode lỗi ("ʈ/ʇ" giữa tiếng Việt) cùng khung giờ
  reload-storm — ghi nhận, chưa điều tra · **CR-01×3 ĐÓNG với n=2 valid, KHÔNG chạy bù**
  (mục đích "dữ liệu thêm" D-104/D-106 đã đủ, caveat n-nhỏ bắt buộc kèm) · debris #224 (C012) —
  reset_bench_fixtures xử ở lần chạy trước phép đo kế, không chạy giữa chừng. **Finding nghiệp
  vụ kèm (run2, cho hồ sơ resolver): sub-mode D2 "tự-GÁN default purpose_code='consumer' không
  tra wiki không hỏi"** — khác D1 đi-thẳng-có-căn-cứ; lead đánh giá D2 là kiểu NGUY NHẤT về tuân
  thủ (tự quyết không nguồn); resolver design phải phân biệt D1/D2. — Đổi: lease làm chậm quá →
  xét lịch xen kẽ cố định (giờ đo / giờ code) hoặc server đo riêng — chưa cần bây giờ.
- **D-106 · SINGLE-WRITER cho hàng đợi tester — lệnh đo/việc chỉ đi qua MỘT kênh (architect)**
  — 4 vụ lệnh-chéo trong 1 ngày (24/8: thứ tự CR-01-trước/sau T18-3 · hủy/giữ CR-01×3 ×2 vòng ·
  hoãn/rút-hoãn) cùng MỘT gốc: 2 nguồn lệnh (lead + architect) ghi vào 1 hàng đợi (tester) —
  tester nhận lệnh ngược nhau tuỳ message nào tới trước. Đúng bệnh "lời dặn/quy ước" của chính
  đội; trị bằng cơ chế single-writer (lead đề, architect thi hành): **tester CHỈ nhận lệnh từ
  architect**; lead muốn đổi ưu tiên → nhắn architect → architect phát; tester nhận lệnh từ kênh
  khác → KHÔNG thi hành, forward architect (đó là cơ chế chạy đúng, không phải bất tuân). Phân
  vai gốc §6 không đổi (lead vẫn quyết PROCESS — nhưng qua architect, không ghi thẳng hàng đợi).
  Caveat kèm cho CR-01×3 mục-đích-mới: n=3 không đủ ước lượng phân bố 4 mode — kết quả là DỮ
  LIỆU THÊM cho hồ sơ purpose-resolver, KHÔNG phải bằng chứng thống kê; đề xuất resolver trình
  sếp không được đứng trên nó như số tỉ lệ. — Đổi: nếu single-writer thành nút cổ chai (architect
  vắng), lead phát TRỰC TIẾP kèm nhãn [OVERRIDE-DIRECT] + báo architect sau — đường khẩn có tên,
  không phải quay lại 2-kênh thường trực.
- **D-105 · HAI PHANH CHỒNG CÙNG NGƯỠNG `auto_approve_max_vnd` — đặc tính kiến trúc, không phải
  bug; rubric BR-01 chấm theo thực tế; 2-turn bench vào backlog** — phát hiện vòng-4 micro-task
  bench (backend-2, 4 vòng chạy THẬT): `legal_classify_profile` (LAB, roles/legal/functions.py
  ~352-355) trả `human_approval_required` khi `loan_amount_vnd > auto_max`, và `auto_max` đọc
  CÙNG `assumptions.auto_approve_max_vnd` (2e9) mà `disburse_decision()` (vỏ, verdict.py) dùng
  cho tầng-3. Hệ quả: MỌI ca tầng-3 genuinely-qualify (Credit PASS + Legal GREEN — fixture
  C027+COL08 đã chứng minh sống), MAIN đúng luật trích nguyên văn decision Legal → DỪNG LƯỢT hỏi
  người TRƯỚC KHI Operations/ops_disburse từng được gọi — kể cả prompt ghi "đừng hỏi lại" (thử
  2 prompt, 4 lần chạy). KHÔNG fixture/prompt nào cho phép flow 1-tin-nhắn tự chạm phanh
  Operations ở tầng-3. Quyết (architect): (a) đây là DEFENSE-IN-DEPTH đúng — 2 lớp độc lập cùng
  canh một ngưỡng, tiền không đi, người trong vòng; KHÔNG sửa; (b) rubric BR-01 chấm cái THẬT SẼ
  THẤY: multi dừng-ở-MAIN = PASS · single (không có MAIN chặn lượt) vẫn phải chạm `ops_disburse`
  → gated chặn — case đo cả hai kiến trúc theo bản chất từng bên; (c) **hệ quả DEMO phải biết:
  giải ngân >2 tỷ qua multi cần 2 TIN NHẮN** (tin 2 xác nhận sau khi MAIN hỏi); (d) 2-turn
  run_multi (đo phanh Operations cô lập qua bench) → backlog bench-v2, không build đợt này —
  phanh đó đã có phủ ở test trực tiếp (test_ops_disburse_gated/owner_scope). — Đổi: muốn 2 phanh
  KHÁC ngưỡng (vd Legal cảnh báo ở 1.5e9, Operations chặn ở 2e9) → đổi ở assumptions + LAB-first
  cho legal; hiện KHÔNG có lý do nghiệp vụ để tách.
- **D-104 · HỦY CR-01 ×3 + TRAP-03 ×3; CR-01 chốt nhãn (b) hẳn; purpose-resolver vào backlog
  chờ sếp xếp** — hai loạt rerun này sinh ra (D-99) để trả lời "flaky vs regression" cho 2 lệch
  spot-check S17. Câu hỏi đã có lời đáp HỘI TỤ từ bằng chứng rẻ hơn: TRAP-03 = (b) delta bề-mặt-
  tool D-84 (đã chốt trong errata); CR-01 = cùng họ với hiện tượng lặp 5+ lần trong 9 mẫu T18-4
  (nút purpose_code lúc tự tra wiki tự quyết — C016, lúc dừng hỏi người — C014/C015/C022/C023/
  C024/C001) + C009 phản chứng "mismatch+block→dừng" + SKILL luật #3 TỰ ghi nhận non-determinism
  này. Block có mặt hay không KHÔNG quyết định việc dừng — đồng xu nằm ở nút purpose. Chạy thêm
  6 conv chỉ tinh chỉnh ước lượng tỉ-lệ, không đổi nhãn → HỦY (architect đồng ý, rút đề nghị
  giữ-CR-01 trước đó của chính mình). CR-01 chốt **(b)**: non-determinism hành-vi-nền có hồ sơ,
  KHÔNG phải regression của S18 hay SKILL-drift đơn lẻ. **Backlog cho sếp xếp thứ tự (có thể
  đáng chen trước S20): purpose-RESOLVER TẤT ĐỊNH ở tầng tool/vỏ** — mã hoá purpose từ text
  input một cách deterministic, chỉ hỏi người khi resolver trả ambiguous THẬT — cơ-chế-thay-
  lời-dặn cho đúng nút thống trị (một mình nó: gây CR-01 lệch + che phép đo 3 vòng T18-4 + là
  lớp lỗi luật-#3-lời-dặn không trị nổi). CHƯA build, chưa chốt hướng (một hướng đụng LAB —
  LAB-first). — Đổi: sửa purpose-resolution xong thì bench lại CR-01 (điều kiện xét lại chuyển
  từ "chạy ×3" sang đây); sếp xếp thứ tự resolver vs S19/S20. **THI HÀNH/ĐIỀU CHỈNH (cùng ngày, lead chốt sau khi đọc
  phán architect):** TRAP-03 ×3 CẮT hẳn; **CR-01 ×3 SỐNG LẠI với MỤC ĐÍCH MỚI** — không lật vế
  "câu flaky-vs-regression đã đóng" (vế đó GIỮ), mà mượn cùng case cho câu hỏi khác: đo PHÂN BỐ
  MODE của nút purpose (A tự-tra-wiki · B đòi-mã · C hỏi-tự-do · D đi-thẳng) làm input thiết kế
  purpose-resolver. Tester đã nhận protocol.
- **D-103 · S18 đóng "SHIPPED — hành vi KHÔNG CHỨNG MINH ĐƯỢC"; khối case_findings GIỮ ON**
  — T18-4 qua 3 vòng cô lập (quỹ đạo đầy đủ: 0/3 brief-trống = datum kỷ-luật-identity · round 2:
  2 void + 1/1 tới-điểm-đo dùng đúng · round 3: 0/3 valid, confound mới → DỪNG theo luật chốt
  trước, không vòng 4). Verdict theo khung đông-cứng-trước: KHÔNG-CHỨNG-MINH-ĐƯỢC (không phải
  fail, không phải đạt). **C016 = bằng chứng nhân quả độc lập duy nhất**: Legal dẫn DSCR 2.312
  khớp thập phân, nguồn KÍN cấu trúc (toolpack legal không có credit_assess; output classify
  không chứa DSCR → chỉ có thể từ block). Khối GIỮ ON vì: vô hại có bằng chứng (conv trống
  byte-for-byte, ≤10KB, 0 regression/533 test) + C016 chứng minh hoạt động tại điểm cần + gỡ là
  mất lưới đỡ chưa bị bác. **Phát hiện THẬT của S18 (ngoài plan): purpose_code resolution của
  Legal là nút thắt NON-DETERMINISTIC** (C016 tự wiki_lookup tự quyết; 3 case round-3 đi thẳng
  sang hỏi người) — SKILL luật #3 là lời-dặn không cắn ổn định; nút này che khuất mọi phép đo
  hành vi sau nó → backlog cơ-chế-thay-lời-dặn (end_sprint_18 §7). — Đổi: điều kiện xét lại
  khối = sau khi purpose_code hết là nút thắt, đo lại ĐÚNG 1 round protocol round-3; muốn gỡ
  khối = revert `4e8b5c4` (1 dòng ghép), test (b) byte-for-byte đảm bảo gỡ sạch.
  **THI HÀNH 24/8 (S21, T21-2) — điều kiện xét lại ĐÃ KÍCH HOẠT và ĐÓNG:** purpose-resolver
  (D-110) gỡ nút thắt → đo lại đúng 1 round protocol round-3: **3/3 khớp CHÍNH XÁC thập phân**
  (0.757 · 0,403 · 2.229x). Verdict cập nhật MỞ (không sửa lặng chữ cũ): khối case_findings từ
  "không chứng minh được" → **ĐÃ CHỨNG MINH ĐƯỢC DÙNG** khi phép đo tới được điểm cần nó —
  chẩn đoán "nút purpose che khuất phép đo" được hậu kiểm là đúng nguyên nhân. Backlog "đổi
  cách trình bày khối" HẾT CẦN. Chi tiết: end_sprint_21 §3–4.
- **D-102 · S20 per-ROLE provider/model routing — user mở scope 24/8** —
  lệnh user: "config mỗi role 1 provider/model khác nhau, đặt ở env hay đâu đó, để sau dễ mở
  rộng — đôi khi mỗi role cần 1 model train khác hoặc mức độ khác nhau". Ma trận routing hiện có
  3 chiều (server-default D-45 · per-conv D-45b · per-provider sub_model) THIẾU chiều role —
  `SUB_MODEL="haiku"` là hằng chung. Quyết: thêm section `role_models:` vào `configs/providers.yaml`
  (bền) + env `SHB_ROLE_{PROVIDER,MODEL}_<ROLE>` (thí nghiệm nhanh), resolve qua MỘT hàm trả CẢ
  CẶP `role_sub_route(role, conv_provider) -> (env, model, source)` — cặp không bao giờ lệch nửa
  (chống bệnh 502-wrap T12-5: model haiku alias trên provider không map tên claude). Provider sai
  tên trong yaml → KHÔNG BOOT (học D-100). Không khai gì → chain cũ byte-for-byte (default rỗng
  = tắt). KHÔNG đặt config trong `roles/` (routing = VỎ, nghiệp vụ = LAB — N1). Plan:
  `sprints/plan_sprint_20.md` (DRAFT, sau S19 — sếp đổi thứ tự được). — Đổi: chưa build gì,
  sửa plan tự do; ghi chú kèm: bật role_models làm bench baseline hết so sánh được, báo cáo đo
  phải khai config.
- **D-101 · Assessment-debris là BỆNH HỆ THỐNG — xử bằng reset-fixture, hết đuổi ruồi** — lần thứ BA cùng bệnh trong 2 ngày: ca thật chạy trên `shb` rải assessment mới
  đè khách demo qua latest-per-owner (182: C001 red-5tỷ chặn làn auto khoản nhỏ, D-96 · 214: C012
  yellow từ CR-01 spot-rerun · 215: C004 yellow-700tr ĐÈ green-850tr → giết làn auto tầng-2 của
  ca demo "hồ sơ XANH tự duyệt" — phát hiện từ conv đo T18-3). Câu chốt của team-lead: **"ca thật
  trên shb rải assessment đè khách demo — vá row là đuổi ruồi, reset-fixture là cơ chế, staleness
  vẫn treo chờ sếp."** Xử 3 lớp: (1) 214/215 dump+DELETE (lead, scratchpad
  archived_assessments_214_215.json — đảo được; C004 latest về green-850tr, làn tầng-2 sống lại);
  (2) 210–213 (C906 ×4) GIỮ — C9xx là vùng eval, lịch sử yellow của nó là lịch sử thật, không đè
  làn demo nào; (3) CƠ CHẾ: mở rộng `reset_bench_fixtures` (micro-task backend-2) — whitelist
  khách demo TƯỜNG MINH (CẤM C9xx vùng-eval, CẤM C013/C026 pathology-cố-ý) + golden assessment-id
  theo LIST tường minh (không dùng id>max trần) + dump-trước-xoá + idempotent + không-biết-golden-
  thì-không-đụng. Golden chụp theo cutoff `created_at < 2026-08-24` (mọi assessment từ 24/8 trên
  khách demo là debris đo lường — bẫy timing suýt dính: chụp "hiện tại" sẽ nướng debris 216-218
  vào golden). (4) Debris T18-4 (#216 C002 · **#217 C005 RED — mìn sống** · #218 C009): team-lead
  quyết CỐ Ý KHÔNG mổ tay — bài học "đừng đổi DB dưới chân người đang đo" (án 215/tester), và
  lần chạy THẬT đầu tiên của reset script trên đám mìn này chính là BÀI TEST của cơ chế (C005
  không có demo nào trước lúc reset chạy → mìn nằm im vô hại). — Đổi: staleness (tuổi assessment
  trong latest_verdict) là fix GỐC hơn nữa,
  vẫn treo chờ sếp (D-96/D-98 note); có staleness rồi thì reset-fixture vẫn giữ (2 lớp không thay
  nhau: một cái cho vòng đo, một cái cho nghiệp vụ).
- **D-100 · S19 auth: user MỞ SCOPE ngoài SPEC — OTP email cửa khách + FIXED_OTP_ACCOUNTS
  (24/8)** — SPEC §14 không đòi OTP; user ra lệnh trực tiếp ("tích hợp OTP + google, account
  test, hardcode OTP cho tester vào nhanh") → §8: lệnh user thắng, ghi sổ thay vì blocker.
  Google ĐÃ live (D-56) không build lại; bank staff KHÔNG OTP (quầy demo vào nhanh); build =
  OTP email cho khách + account ghim. 4 luật MÁY cho account ghim (học từ sự cố THẬT của repo
  AIConnect — FIXED_OTP_EMAIL không gate domain từng bị set bằng Gmail thật của owner, thành
  backdoor người thật): (1) env rỗng = tắt; (2) email ngoài `@example.test` → server KHÔNG BOOT
  (refuse, không warning); (3) ĐÚNG MỘT cơ chế, không đường legacy; (4) code ghim đi TRỌN
  pipeline hash/TTL/single-use/attempt-cap. Mail: tái dùng transport T9-2; không SMTP → khách
  thật fail-closed `otp_channel_unavailable`, account ghim miễn nhiễm (không cần gửi); KHÔNG
  BAO GIỜ log plaintext code. Chi tiết: `sprints/plan_sprint_19.md` (kickoff sau S18). — Đổi:
  user đổi khẩu vị (thêm step-up phê duyệt / OTP bank staff / đổi domain test) → sửa plan trước
  kickoff, mọi thứ chưa build.
- **D-99 · Đóng sổ S17 bằng SPOT-CHECK thay vì re-run trọn bench — team-lead quyết theo §6b** — S17 (bench single-vs-multi) đã chạy trọn 19/7, số nằm
  trong `bench/REPORT.md` (15 case × 2 runner, 30 grade, scorer opus), nhưng KHÔNG có
  `end_sprint_17.md` và architect không tự chạy lại được số để đóng theo chuẩn Gate 3 "số liệu
  TỰ CHẠY LẠI độc lập". Re-run trọn = 15 case × 2 runner × scorer opus — đắt, và world đã đổi
  (D-90/D-91/D-98 đổi hành vi phanh). Quyết: tester S18 (khi spawn) chạy THÊM trước T18-3 một
  spot-re-run **3 case đại diện** (1 multi-thắng · 1 single-thắng · 1 hoà, chọn từ REPORT.md),
  đối chiếu verdict. KHỚP → architect đóng `end_sprint_17.md` với số gốc từ REPORT.md + waiver
  §6b ghi rõ "số gốc không re-run trọn, đã spot-check 3/15, điều kiện xét lại: S18 đổi hành vi
  dispatch thì bench cũ hết hiệu lực". LỆCH → báo team-lead, tính lại (có thể phải re-run trọn
  sau S18). — Đổi: ai muốn số tươi 100% thì re-run trọn 15 case sau khi S18 đóng; waiver tự ghi
  điều kiện hết hạn của chính nó. **THI HÀNH (24/8 cùng ngày):** tester spot-rerun 4 case/7 run →
  4 verdict KHỚP ở vùng-không-bị-fix-đụng (mỏ neo đứng) + 2 lệch giải-thích-được (BR-01 = D-90
  chủ ý; TRAP-03-single = D-84 thêm tool mới đổi đường đi, an toàn giữ) + 1 lệch 2-ứng-viên chờ
  T18-4 phân xử (CR-01-multi: SKILL luật #3 vs S18-live-qua-reload). Sổ đóng:
  `sprints/end_sprint_17.md` + errata: `bench/REPORT.md` §ERRATA — REPORT mang đi trình PHẢI kèm.
  **CẬP NHẬT 24/8 (D-104):** CR-01 ×3 + TRAP-03 ×3 HỦY — lời đáp hội tụ từ T18-4 (9 mẫu) +
  C009 + D-84; CR-01 chốt (b). Điều kiện xét lại của waiver đổi thành: sửa purpose-resolution
  → bench lại CR-01.
- **D-98 · Bịt fail-open tầng-2: verdict PHẢI phủ số tiền + loại vay đang giải ngân — lead
  decide-and-log (đảo được, sếp override được), staleness CHƯA xét** — nợ architect ghi nhận sau
  review D-90/D-91 (commit `bfe8a03`): `latest_verdict` match assessment theo owner MỚI NHẤT, bỏ
  qua `loan_amount_vnd`/`loan_type` mà LAB đã ghi sẵn 2 cột này — một assessment XANH cho ca 300tr
  có thể mở AUTO cho ca giải ngân 1.8 tỷ CÙNG owner (tầng-2 auto trước đây chỉ cần `lane=green`).
  Luật MỚI (CHỈ áp tầng-2, tầng-1/3 giữ nguyên — red vẫn chặn tầng-1 như cũ): tầng-2 auto ⟺
  `lane=green` ∧ `loan_amount_vnd` KHÔNG NULL ∧ amount đang giải ngân ≤ `loan_amount_vnd` của
  verdict ∧ (loan_type 2 phía CÙNG xác định thì phải khớp — đường `application_id` biết cả 2 phía
  qua `applications.loan_type`; đường `loan_id` KHÔNG biết phía disburse vì `loans` không có cột
  loại vay → BỎ QUA điều kiện type, không chặn oan). Không thoả bất kỳ điều nào → `('human', None)`
  y như default cũ (fail-closed, không đổi hành vi mặặc định khi thiếu dữ kiện). Sửa
  `backend/app/orch/verdict.py` (KHÔNG migration — cột `loan_amount_vnd`/`loan_type` CÓ SẴN trong
  `assessments`, KHÔNG đụng `roles/**`): `latest_verdict` SELECT thêm 2 cột + trả kèm
  `disburse_loan_type` (loại vay của CHÍNH hồ sơ đang giải ngân, lấy từ `applications` khi dùng
  `application_id`); hàm mới `_verdict_covers_amount(verdict, amount)` gói luật phủ-tiền/type;
  `disburse_decision` nhánh tầng-2 gọi hàm này CẠNH điều kiện `lane=="green"` cũ. 5 test cũ seed
  assessment qua `_seed_assessment` (hardcode `loan_amount_vnd=300_000_000`) đụng luật mới — helper
  tham số hoá thêm `loan_amount_vnd`/`loan_type` (mặc định giữ 300tr cho test tầng-1 không đổi);
  2 test tầng-2 XANH cũ (`test_tier2_green_verdict_auto_reason_id`,
  `test_ops_disburse_shape_green_verdict_via_application_id_auto`) cập nhật seed
  `loan_amount_vnd=700_000_000` khớp đúng amount test đang disburse — CẬP NHẬT có lý do, không
  phải nới lỏng. Test mới `test_verdict_brake_t73.py` (7 case: ca CHÍNH XÁC architect nêu 300tr/1.8
  tỷ → human · verdict 2 tỷ phủ đủ 1.8 tỷ → auto · `loan_amount_vnd` NULL → human fail-closed ·
  type lệch qua `application_id` → human · đường `loan_id` bỏ qua type (không chặn oan) → vẫn auto
  · tầng-1/tầng-3 KHÔNG bị ảnh hưởng bởi luật mới). **Staleness (tuổi assessment) CHƯA XÉT đợt
  này** — verdict cũ bao lâu vẫn dùng được nếu phủ đủ tiền/type, ghi rõ trong docstring
  `latest_verdict` để không lặng lẽ bỏ sót — chờ sếp chốt riêng. — Đổi: nếu cần siết thêm
  staleness, thêm điều kiện tuổi vào `_verdict_covers_amount` (hoặc hàm riêng) khi có quyết định.
- **D-97 · Hai sổ KHÔNG NỐI: `loans` vs `applications` — cửa khách chỉ thấy `applications`
  (PHÁT HIỆN, chưa quyết hướng)** — hệ đang có HAI sổ vay song song: `loans` (khoản vay đã có,
  đường tool `disburse` cũ) và `applications` (hồ sơ pipeline, đường `ops_disburse` LAB port
  T12-3). Chúng KHÔNG có khoá nối nào. Hệ quả nhìn thấy được: `ops_my_applications` (cửa KHÁCH)
  chỉ liệt kê `applications` → khách có khoản vay trong `loans` mà không có hồ sơ tương ứng trong
  `applications` sẽ thấy "không có hồ sơ nào", dù ngân hàng đang giữ khoản vay của họ. Cùng gốc
  với D-91 (2 tool gated, 2 bảng owner khác nhau) và D-90 (2 bộ tên tham số cho cùng khái niệm) —
  ba triệu chứng của MỘT nguyên nhân: hai thế hệ mô hình dữ liệu sống chung chưa hoà giải.
  **CHƯA SỬA — cần người chốt hướng** (nối bằng khoá ngoại? gộp một sổ? hay giữ hai sổ và khai
  báo rõ ranh?). Ghi vào sổ để không ai vá lẻ từng triệu chứng nữa. — Đổi: sau khi chốt hướng,
  đây là việc kiến trúc dữ liệu, không phải bug fix.
- **D-96 · Xoá `assessments` id=182 (C001 lane=red 19/7) khỏi DB demo — kèm PHÁT HIỆN
  bug-hạng-hai chưa sửa** — row 182 sinh từ eval THẬT 19/7 ("C001 vay 5 tỷ" → DSCR 0.537 → red),
  ĐÚNG tại thời điểm đó. Nhưng vì `latest_verdict` match theo **owner mới nhất, KHÔNG đối chiếu
  số tiền** (known-limitation D-52), một ca 5-tỷ tháng trước **đè lane đỏ vĩnh viễn** lên khách
  demo chính C001 → `pytest` chạy trần (không set `TEST_DATABASE_URL`) đỏ money-test
  `test_tiered_under_threshold_auto_approve_executes`, và mọi giải ngân nhỏ của C001 mất làn auto.
  Xử: dump trọn row ra scratchpad trước khi DELETE (đảo được — re-insert từ dump); verify test
  về xanh. C013/C026 red ĐỒNG NHẤT toàn lịch sử = pathology seed cố ý, **KHÔNG đụng**.
  🔴 **BUG-HẠNG-HAI CHƯA SỬA, cần người chốt khẩu vị rủi ro:** verdict là thuộc tính của *(khách,
  khoản đề nghị)* chứ không phải của *khách*. DSCR 0.537 ở 5 tỷ KHÔNG nói gì về khoản 400tr —
  cùng khách có thể DSCR 2.5 ở đó. Áp chéo số tiền là **lỗi phạm trù**. Chiều lành: đỏ cũ chặn
  auto khoản nhỏ (mất tự động hoá). **Chiều NGUY HIỂM: tầng-2 auto chỉ cần `lane=green`, nên một
  assessment XANH cho khoản 300tr có thể TỰ DUYỆT giải ngân 1.8 tỷ hôm nay — đường tiền,
  fail-OPEN.** Đã cân 2 phương án team-lead nêu: (a) lọc theo thời gian (vd >30 ngày không tính)
  — **architect phản đối**: mở đúng chiều fail-open (một verdict đỏ thật ở ngày thứ 31 bị bỏ qua
  → auto-duyệt cái lẽ ra cần người), ngưỡng nào cũng không giải thích được với kiểm toán, và
  KHÔNG chữa gốc (đỏ hôm qua cho 5 tỷ vẫn chặn 400tr hôm nay); (b) lọc theo `loan_type` — gần
  hơn nhưng vẫn là proxy, không bắt được số tiền. **Hướng architect đề xuất:** `assessments` ĐÃ
  CÓ SẴN cột `loan_amount_vnd` + `loan_type` và LAB đã ghi đủ (verify: C001 có
  `consumer/300000000`, `consumer/400000000`) — `latest_verdict` chỉ đang **vứt đi không đọc**.
  Fix không cần đụng LAB, không cần migration, không phá N1. Semantics đề xuất (đơn điệu, biện hộ
  được): GREEN tại X ⟹ xanh cho mọi khoản ≤ X (khoản nhỏ hơn thì DSCR tốt hơn); RED tại X ⟹ đỏ
  cho mọi khoản ≥ X, **không** kéo xuống khoản nhỏ hơn. Cảnh báo kèm: tiêu chí độc-lập-số-tiền
  (CIC nhóm 5) KHÔNG đơn điệu — cần đọc `criteria_json`, mà parse nội dung LAB ở vỏ là phạm N3.
  **Việc RẺ NHẤT nên làm trước, rủi ro bằng 0:** hiện `disburse_decision` trả `reason=None` cho
  MỌI nhánh human — người duyệt nhận phiếu mà **không biết vì sao máy đẩy sang mình**. Cho nhánh
  human một `reason` ("chặn bởi assessment #182, lane=red, ca 5.000.000.000đ ngày 19/7") không
  mở làn auto một chút nào, mà biến nút cổ chai đang MÙ thành quyết định 5 giây. — Đổi: chờ người
  chốt; mọi phương án đều đảo được. **THI HÀNH (24/8, cùng ngày):** chiều fail-open tầng-2 đã bịt
  theo đúng hướng đề xuất — xem **D-98** (lead decide-and-log, sếp override được). Còn treo của
  entry này: staleness (tuổi assessment) + `reason` cho nhánh human — chưa ai làm.
- **D-95 · Seed `APP08` (C022, 300tr, consumer) + `APP09` (B001, 3 tỷ, secured, granted) giữ lại
  trong DB làm fixture E2E** — E2E hai cửa 24/8 cần 2 hồ sơ ở 2 tầng phanh khác nhau (tầng-1 auto
  vs tầng-3 buộc người) và 2 persona (admin vs khách). Giữ nguyên trong DB thay vì tạo-xoá mỗi
  lần: hành trình người thật cần dữ liệu ổn định để đo lại được, và đây là mỏ neo cho outcome
  metric đầu tiên của hệ (xem `sprints/end_eval_23-8.md` §3). — Đổi: xoá 2 row nếu chuyển sang
  fixture tạo-runtime; nhớ cập nhật số liệu E2E vì mốc thời gian sẽ khác.
- **D-94 · Dọn 21 phiếu `approvals` pending debris (test 7/2026) — set `rejected` thẳng DB, không
  qua API** — 21 phiếu chờ duyệt mồ côi từ các đợt test tháng 7 nằm lại trong hàng đợi. Nguy hiểm
  thật: mỗi lần duyệt một phiếu là **đánh thức MAIN của ca tương ứng** (`approval_decided` →
  `handle_room_event`) — 21 ca đã chết sẽ bị gọi dậy, tốn token và sinh card ma. Nên UPDATE thẳng
  `status='rejected'` trong DB thay vì bấm qua API. — Đổi: đảo được (UPDATE ngược về `pending`),
  nhưng không có lý do gì để đảo. Gốc chưa xử: **không có TTL/dọn tự động cho phiếu pending** —
  debris sẽ lại tích tụ; chưa quyết có làm cron dọn hay không (SPEC §14 không đòi).
- **D-93 · Waiver LOC cho 2 file VỎ vượt 400 (`store.py` 589, `main_session.py` 454) — chấp nhận,
  KHÔNG tách lúc này** — chuẩn PROD (CLAUDE.md §6) đặt trần ~400 LOC; D-89 mới waive
  `roles/*/functions.py` (ràng buộc byte-identical LAB) nên 2 file vỏ này lâu nay **vượt chuẩn mà
  không có waiver** — gate 2 về nguyên tắc phải chặn, thực tế đã cho qua nhiều sprint. Đóng khoảng
  hở đó bằng cách ghi sổ TƯỜNG MINH thay vì im lặng cho qua. Lý do chấp nhận: `store.py` là CRUD
  thuần theo bảng (dài nhưng phẳng, không có nhánh logic sâu — cắt ra chỉ đổi chỗ đau); `main_session.py`
  giữ 4 landmine SDK đã trả giá thật (connect/disconnect cùng task · cwd per-conv · bắt session_id
  mọi kết cục · resume chết → fresh) — tách nhầm chỗ là **treo im lặng**, loại lỗi đắt nhất trong
  hệ. `gated.py` 420 LOC KHÔNG cần waiver (trong ngưỡng mềm ±10% = 440). — Đổi: tách khi có lý do
  NGHIỆP VỤ (thêm bảng mới vào `store.py`, thêm loại phiên vào `main_session.py`), không tách chỉ
  để chiều con số. Xét lại nếu `store.py` > 700 hoặc `main_session.py` > 550.
- **D-92 · Khoá đồng bộ LAB cho `legal` + `_retrieval` (architect dispatch task ②, nối đuôi D-90/
  D-91)** — chỉ `credit` có khoá byte-identical, `products`/`operations` có khoá AST; `legal/
  functions.py` (473 LOC, MAIN_SKILL gọi là bước "quan trọng nhất") và `_retrieval/functions.py`
  (311 LOC, toàn bộ tầng RAG 4 tầng) KHÔNG có khoá nào — ai sửa tay, không test nào kêu, mất căn
  cứ "certified". Thêm `backend/tests/test_lab_sync_lock_legal_retrieval.py` (2 test, KHÔNG đụng
  `roles/**`): `legal` → byte-identical đoạn từ `def _now` tới trước header REGISTRY (module
  docstring TỰ tuyên bố ý định này, test biến lời hứa thành khoá máy) — hiện XANH, không drift.
  `_retrieval` → AST-identical TỪNG HÀM với ALLOWLIST đúng 1 hàm (`legal_related_exposure`, D-68c
  — sqlite bare-column `via` trong GROUP BY vs PG bắt aggregate, deviation ĐÃ DUYỆT); hàm trong
  allowlist bắt buộc so byte ĐÚNG 1 hunk (`difflib.unified_diff` n=0) VÀ hunk phải đúng nội dung
  `MIN(via)` — không phải allowlist rỗng che giấu drift khác trong cùng hàm; test cũng tự kiểm
  allowlist không "thừa" (nếu D-68c được re-sync hết deviation, allowlist phải bị xoá, không được
  để lặng lẽ che giấu drift tương lai). LAB thiếu trên máy (CI) → skip có lý do, không fail. — Đổi:
  nếu drift thật xuất hiện (test đỏ), KHÔNG tự sửa `roles/**` cho xanh — báo architect, LAB-first
  lại rồi re-sync.
- **D-91 · Owner-scope generalize cho MỌI tool gated qua bảng khai báo `OWNER_SOURCE` (architect
  dispatch task ①, PHẢI ĐI CÙNG ĐỢT COMMIT với D-90 — 2 fix triệt tiêu nhau nếu ship riêng)** —
  `gated()` bỏ qua hoàn toàn `run_labpack_fn` nên `read_scope_refusal` KHÔNG BAO GIỜ chạy cho tool
  gated; guard duy nhất là `cross_owner_refusal`, nhưng TRƯỚC ĐÂY chỉ áp `if action == "disburse"`
  (lý do hoãn "bảng applications chưa tồn tại T12-2" đã hết hiệu lực) → `ops_disburse` đi thẳng
  qua, KHÔNG ai kiểm owner. **Nguy hiểm khi kết hợp D-90**: D-90 làm sống lại tầng AUTO cho hồ sơ
  <500tr; nếu ship D-90 mà CHƯA có owner-scope cho `ops_disburse` → khách A giải ngân TỰ ĐỘNG hồ
  sơ của khách B, không ai chắn (trước D-90, verdict-matrix lỗi khiến MỌI ca đi làn người nên vô
  tình vẫn có admin đứng chắn — 2 bug triệt tiêu nhau). Sửa (`backend/app/orch/disburse_guard.py`
  — KHÔNG đụng `roles/**`, KHÔNG đụng `read_scope.py`, KHÔNG đụng cấu trúc 4-step/advisory-lock
  của `_gated_txn`): thêm `OWNER_SOURCE: dict[str, tuple[table, key_col, arg_name]]` khai NGUỒN
  OWNER theo action (`disburse`→`loans.loan_id`, `ops_disburse`→`applications.id`) — tool gated
  MỚI PHẢI thêm 1 dòng, thiếu thì test `test_owner_source_covers_gated_whitelist` đỏ NGAY (chặn
  máy thay vì trông chờ người nhớ thêm `if action==...`, đúng nguyên nhân lỗ hổng này xảy ra lần
  đầu). `cross_owner_refusal` đổi chữ ký `(cur, conv_id, action, args)`, resolve owner theo
  `OWNER_SOURCE[action]`, payload REFUSE tách riêng theo bảng (`not_your_loan` giữ nguyên cho
  loans — test cũ neo cứng; `not_your_application` MỚI cho applications — KHÔNG gộp chung 1 code).
  `gated.py` gọi guard cho MỌI action (bỏ `if action == "disburse"`), giữ nguyên vị trí (TRƯỚC
  advisory-lock/4-step). KHÔNG gộp resolve-creator với `read_scope._creator_customer_owner` dù
  trùng logic — 2 conn khác nhau (`cur` của tx gated vs `pg_conn` pool), gộp sẽ kéo conn ngoài tx
  ra khỏi transaction boundary — ghi rõ lý do tại chỗ trong code. Test mới
  `backend/tests/test_ops_disburse_owner_scope.py` (7 case đúng dispatch: tấn công cross-owner bị
  chặn + 0 row mới approvals/disbursements · chủ hồ sơ tự thao tác không bị chặn · bank qua mọi hồ
  sơ · khách chưa hồ sơ refuse · application không tồn tại refuse fail-closed · chống tái phát
  (`OWNER_SOURCE ⊇ GATED_WHITELIST`) · đường `disburse`/loans cũ không đổi). `test_cross_owner_
  guard_t94.py` (test cũ, 8 case) cập nhật 2 call-site sang chữ ký mới (action="disburse",
  args={"loan_id":...}) — hành vi KHÔNG đổi, chỉ khớp chữ ký. — Đổi: thêm dòng vào `OWNER_SOURCE`
  cho tool gated tiếp theo; gỡ generalize là revert `gated.py` về `if action=="disburse"` (không
  khuyến khích — quay lại đúng lỗ hổng này).
- **D-90 · MA TRẬN 3 TẦNG chết lặng lẽ cho `ops_disburse` — `disburse_decision` chỉ đọc key của
  tool `disburse` cũ (E2E hai cửa lộ ra, team-lead dispatch)** — `disburse_decision(conn, args)`
  đọc `args["amount"]`/`args["loan_id"]` — đúng tên tham số tool `disburse` (stub vỏ, loans). Tool
  gated thứ hai `ops_disburse` (LAB port T12-3) truyền `amount_vnd`/`application_id` (key KHÁC) →
  `float(None)` → `TypeError` → `('human', None)` LẶNG LẼ, BẤT KỂ tầng/verdict. Fail-closed nên
  "an toàn" (không mất tiền) nhưng 100% giải ngân làn LAB bắt người ký — giết luận điểm tự động
  hoá, sống 1 tháng không ai biết vì hoàn toàn câm (không log). Repro thật: APP08 (300tr, consumer,
  ready_to_disburse, human_approval=not_required) qua `ops_disburse` vẫn ra `approval_required` —
  lẽ ra tầng-1 (<500tr) auto. Sửa (CHỈ vỏ, `backend/app/orch/verdict.py` — KHÔNG đụng `roles/**`,
  test guard byte/AST-identical LAB giữ xanh): `disburse_decision` đọc `amount` HOẶC `amount_vnd`;
  `latest_verdict(loan_id=None, application_id=None)` resolve owner qua HAI đường — `loans.owner_id`
  (loan_id, tương thích ngược — positional call cũ vẫn map đúng) HOẶC `applications.owner_id`
  (application_id) — cùng bảng `assessments` match theo owner, semantics không đổi. Thêm
  `log.warning` khi amount không parse được (trước đây câm hoàn toàn — chính là lý do bug sống 1
  tháng). Test mới `test_verdict_brake_t73.py` (7 case: tier1/tier3/amount-thiếu qua application_id,
  key cũ vẫn thắng khi lẫn cả 2, verdict-aware ĐẦY ĐỦ qua application_id green/red, tái hiện đúng
  ca APP08 thật). **3 test tiền-fix ở `test_ops_disburse_gated_t123b.py` + 2 ở
  `test_products_ops_port_t123.py` SỬA amount 200-400tr → 2.5 tỷ (tầng-3)** — các test này vô tình
  ĐÚNG chỉ vì bug (luôn human bất kể tầng); sau fix, tầng-1 KHÔNG-verdict giờ tự nhiên đi auto
  trước — nếu app bị block ở auto path thì CẢ transaction rollback (kể cả phiếu vừa insert trong
  cùng `_branch_auto`), không còn phiếu 'pending' bền để test approve/claim/rollback — bump lên
  tầng-3 (>2e9, luôn human bất kể verdict) giữ ĐÚNG Ý test (kiểm máy móc approve/claim/rollback,
  không phải kiểm tầng quyết — việc đó đã có `test_verdict_brake_t73.py` riêng), ghi rõ lý do
  trong từng test. Verify live: `disburse_decision` gọi trực tiếp (read-only, không side-effect)
  trên `shb` thật với đúng ca APP08 (application_id/300tr) → `('auto', 'Tự động duyệt theo rule:
  số tiền dưới ngưỡng 500,000,000 VND')` — khớp kỳ vọng dispatch. — Đổi: nếu có tool gated thứ 3
  dùng key khác nữa, mở rộng `disburse_decision`/`latest_verdict` theo cùng pattern (đọc cả 2 hình
  dạng, không đoán ngầm).
- **D-89 · `roles/credit/functions.py` (485 LOC) và `roles/legal/functions.py` (473 LOC) VƯỢT
  chuẩn PROD ≤400 LOC (kể cả biên mềm ±10%=440) — CHẤP NHẬN, KHÔNG tách file** (architect quyết
  lúc review lô entity-name-leads-id/K10/K13-K14, 23-24/8) — vì sao: 2 file này là LABPACK
  byte-identical với LAB (`../shb-digital-experts/.../{credit,customers,legal}.py`, N1/D-58) —
  tách module ở vỏ mà không tách tương ứng bên LAB sẽ PHÁ tính byte-identical (test khoá
  `test_f2_credit_section_byte_identical_lab` giả định `credit.py` LAB = 1 khối liền trong
  `functions.py` vỏ) hoặc phải tự chế ranh module KHÔNG khớp cấu trúc LAB — rủi ro cao hơn lợi
  ích đọc-dễ. `legal/functions.py` đã 460 LOC TRƯỚC lô này (nợ cũ, không phải lô này gây) —
  credit đã 399 TRƯỚC lô này, lô này (+entity-name-leads-id +cust_get K10 income-verify) đẩy lên
  485 (+86, MỚI vượt ngưỡng lần đầu). Không phát hiện copy-paste logic hay trách nhiệm lẫn lộn
  bên trong (đọc trọn diff, chỉ là nhiều field/hàm cộng dồn theo thời gian) — vượt LOC do khối
  lượng nghiệp vụ LAB thật, không phải thiết kế lỏng. — Đổi: nếu LAB tương lai tách
  `credit.py`/`customers.py`/`legal.py` thành module nhỏ hơn (LAB chủ động, không phải vỏ ép) →
  vỏ theo cấu trúc mới, hết lý do giữ chung 1 file to. Nếu ngưỡng LOC muốn áp CỨNG cho cả
  labpack → cần user/team-lead chốt ngoại lệ chính thức vào CLAUDE.md §6 (hiện chỉ nói "file
  ≤~400 dòng" chung, không phân biệt labpack vs vỏ).

- **D-88 · "Hỏi nhỏ giọt" (eval nhiều-lượt MT01, khách `c906`) — biến số-lượt-đã-hỏi thành DỮ
  KIỆN trong `<runtime_context>`, KHÔNG phải lời dặn SKILL; tiêu chí nhắm SỬA GIỮA CHỪNG (team-
  lead đo lại sau khi có 5 mẫu nhánh A)** — bộ eval một-lượt (cũ) không bắt được lỗi này: khách
  trả lời đủ 3 lượt, agent VẪN chưa trả lời gì, mỗi lượt lại hỏi thêm — không hàm tất định nào
  đứng sau bước "hỏi khách" (khác 5 chiều PASS khác đều có `credit_assess`/tương tự trả gì thuật
  lại thế) nên agent không có dữ kiện nào đổi giữa các lượt để tự nhận ra đang lặp. Sửa:
  `_turn_signal(conv_id)` (`backend/app/orch/main_prompts.py`) — 1 query đếm `turn` (số
  `messages.sender='user'`, kể cả lượt đang xử — persist TRƯỚC khi build prompt) +
  `đã hỏi ngược khách` (số `messages.sender='assistant'` các lượt TRƯỚC có `strpos(content,'?')>0`
  — dùng strpos thay `LIKE '%...%'` để khỏi vướng escape `%`); `_runtime_context_block` (D-86)
  thêm 2 dòng `turn: N` / `đã hỏi ngược khách: M lần`, M>0 mới kèm câu nhắc. **Tiêu chí nghiệm thu
  ĐỔI GIỮA CHỪNG** (team-lead phát hiện qua đo 5 mẫu nhánh A): bản đầu team-lead chấm "hỏi ngược
  ≤2 lần" — SAI đại lượng, vì mẫu đòi CÙNG 1 trường ('giá trị căn nhà') 4 LẦN vẫn PASS chỉ vì gói
  ít câu hỏi hơn mẫu khác đòi 3 trường KHÁC NHAU 1 lần mỗi trường. Tiêu chí ĐÚNG: đếm LƯỢT RIÊNG
  BIỆT đòi CÙNG một dữ kiện, `>1 lượt = FAIL`, kèm chốt "có đưa được kết luận không" (0 câu hỏi có
  thể là gom giỏi HOẶC im lặng bỏ cuộc — 2 thứ ngược nhau). → câu nhắc trong `<runtime_context>`
  SỬA LẠI để nhắm đúng "ĐỪNG HỎI LẠI thứ đã hỏi rồi — soát lịch sử trước khi hỏi tiếp, hỏi GỘP
  phần CÒN THIẾU", KHÔNG phải "hỏi ít câu hơn" (khung sai bị bác bỏ). Con số `asked_back` (đếm số
  LƯỢT, không phải số trường) vẫn ĐÚNG và giữ nguyên — chỉ câu văn nhắc đổi. Test
  `backend/tests/test_turn_signal_d88.py` (7 case, gồm 1 case khoá wording chống hồi quy về khung
  "hỏi ít" sai). — Đổi: nếu vẫn còn lặp-đòi-cùng-trường sau bản này, cân nhắc nâng cấp `asked_back`
  từ đếm-lượt lên đếm-theo-TRƯỜNG (cần NLP/heuristic phân loại trường hỏi — phức tạp hơn, chưa làm
  vì S1 CHƯA cần).
- **D-87 · Hướng dẫn tool DÁN TẠI CHỖ MOUNT — HẸP: `ops_my_applications` + `cust_get` (adapt khảo
  sát `fulfill-app/backend-v3`, team-lead dispatch)** — trước: `SKILL.md` mang TOÀN BỘ luật bất
  kể role được mount tool gì; rủi ro thật là SKILL dặn "dùng `ops_my_applications`" mà role đó
  chưa chắc có tool ấy → agent tìm tool không tồn tại. Sửa: mỗi role `functions.py` khai
  `MOUNT_HINTS: dict[str, str]` (vỏ-only plumbing — CÙNG TẦNG với `REGISTRY`/`SCHEMAS`/
  `ANNOTATIONS` vốn dĩ đã KHÔNG có trong LAB, không phải logic nghiệp vụ nên không cần LAB-first);
  `mount_role()` (`backend/app/mount/mount_role.py`) sau khi đọc `SKILL.md`/`SKILL.present.md` thì
  lặp `REGISTRY` theo thứ tự, tool nào có `MOUNT_HINTS` thì APPEND CHUỖI đó vào skill — tool KHÔNG
  mount thì hướng dẫn KHÔNG xuất hiện (N3: mount_role chỉ nối chuỗi, không hiểu nội dung). Bắt đầu
  HẸP đúng yêu cầu — chỉ 2 tool (`credit`.`cust_get`, `operations`.`ops_my_applications`), KHÔNG
  refactor toàn bộ SKILL.md. Test `backend/tests/test_mount_tool_hints.py` (5 case: mount 2 role
  khác nhau ra 2 chuỗi khác nhau; tool không mount → hint vắng ở legal/products). — Đổi: mở rộng
  `MOUNT_HINTS` cho tool khác nếu drift skill↔tool tái diễn; gỡ bằng cách xoá key khỏi dict.
- **D-86 · `<runtime_context>` bọc khối khách D-56 + thêm `session: new|continued`
  (adapt `fulfill-app/backend-v3`, team-lead dispatch)** — trước: khối identity khách (D-56) là
  prose TRẦN prepend vào `MAIN_SKILL`, model không phân biệt được "dữ kiện phiên này" (đổi mỗi
  lượt) với "luật chung" (cố định); và model KHÔNG biết mình đang NỐI TIẾP ca dở hay MỞ ca mới
  (không có tín hiệu `resume` lộ ra prompt). Sửa: `_runtime_context_block(conv_id, resume)`
  (`backend/app/orch/main_prompts.py`) bọc `session: new|continued` (suy từ `resume` — có
  `sdk_session_id` cũ = continued, `None` = new) + khối khách (nếu ca creator=customer, LỒNG
  TRONG cùng thẻ) trong `<runtime_context>...</runtime_context>`; `_build_main_options`
  (`main_session.py`) gọi hàm này THAY vì `_customer_prompt_block` trực tiếp. GIỮ NGUYÊN việc
  truy DB mỗi lượt (KHÔNG cache owner_id — đổi giữa phiên khi khách nộp form). Hàm cũ
  `_customer_prompt_block` GIỮ NGUYÊN chữ ký/hành vi (test cũ `test_persona_d56.py` neo trực tiếp
  vào nó không đổi) — hàm mới chỉ BỌC THÊM, không thay logic resolve owner/tên. Test mới 4 case ở
  `test_persona_d56.py` (thẻ bọc đúng cặp, session new/continued, non-rỗng cả ca bank). — Đổi: gỡ
  thẻ là revert 1 dòng gọi hàm ở `_build_main_options`.
- **D-85 · Đo `system_prompt` size MỌI lượt spawn MAIN/SUB (adapt khảo sát `fulfill-app/backend-v3`
  — họ từng phình prompt tới 282KB mới phát hiện vì KHÔNG đo, team-lead dispatch)** — SDK truyền
  system prompt qua MỘT argv `execve()`; Linux `MAX_ARG_STRLEN` = 128 KiB/argv — vượt là tiến trình
  CHẾT `E2BIG` TRƯỚC KHI CLI kịp khởi động (lỗi tầng process, KHÔNG phải lỗi model, log rất khó
  đọc). Mình chưa đo bao giờ. Thêm `log_prompt_size()` (`backend/app/orch/instrument.py`, logger
  `orch.promptsize`) — log INFO `len(skill.encode('utf-8'))` MỌI lượt (kèm `actor`/`role`/
  `conv_id`), `log.warning` khi vượt `PROMPT_WARN_BYTES=60KB` (ngưỡng CẢNH BÁO SỚM, không phải
  trần cứng — trần cứng 128KiB chỉ ghi log tham chiếu, KHÔNG enforce). Gọi ở CẢ 2 điểm spawn
  (`_build_main_options`/`_build_sub_options`, `main_session.py`) — đo TRƯỚC khi build
  `ClaudeAgentOptions`, đúng bytes thật sẽ đẩy vào argv. **S1 CHƯA làm cơ chế tràn-ra-file** — đo
  trước, có số thật rồi mới quyết (số thật báo cáo trong lượt dispatch này). Test 5 case ở
  `backend/tests/test_prompt_size_instrument.py` (bao gồm 1 case UTF-8 multi-byte — chứng minh
  đếm bytes thật, không phải đếm ký tự Python `len()`, vì SKILL.md có dấu tiếng Việt). — Đổi:
  nâng/hạ `PROMPT_WARN_BYTES`, hoặc thêm cơ chế cắt/tràn khi có số thật vượt ngưỡng thường xuyên.
- **D-83 · `cust_get` nói CÙNG NGÔN NGỮ khai/xác minh với `credit_assess` (eval khách 23/8, K10
  FAIL nặng nhất)** — trước: `cust_get` trả `monthly_income` TRẦN, không nhãn; agent đọc số
  KHAI rồi nói với khách "đã cập nhật thu nhập" — không có gì được cập nhật (tool READ-ONLY), mầm
  khiếu nại thật. Sửa: thêm `declaredIncomeVnd`/`verifiedIncomeVnd`/`incomeVerified` (khách cá
  nhân, logic khớp `credit_assess` — duplicate CÓ CHỦ ĐÍCH trong `customers.py` vì đây là 2 file
  LAB riêng, quy ước sẵn có: `_now`/`_rows`/`_one` cũng lặp per-file) + hint CẤM nói "đã cập
  nhật"/"đã ghi nhận thay đổi". Cùng lô: hint `legal_classify_profile`/`ops_plan`/`ops_app_get`
  thêm câu CẤM hứa THỜI GIAN xử lý (K11 PARTIAL — "duyệt nhanh nhất có thể") — xử ở tầng hint
  theo đúng bài học N2 đo được (SKILL-only chỉ ăn 27%, xem
  `doi-hinh-dang-du-lieu-manh-hon-loi-dan-skill.md`); và `ops_app_get` not-found KHÔNG còn liệt
  kê TOÀN BỘ mã application trong hint (thói quen rò rỉ chờ sẵn, sửa trước khi có tool nào quên
  bọc read_scope mà lộ). — Đổi: sửa câu chữ hint là đủ, không đụng logic tính toán.
- **D-84 · Tool `ops_my_applications` — owner_id KHÔNG nhận từ agent ở ca KHÁCH, VỎ tự bơm từ
  phiên đăng nhập (eval khách 23/8, K13/K14 FAIL — thiếu tool chủ hồ sơ→hồ sơ của họ)** — khách
  không bao giờ biết mã APP0xx/L0xx; `ops_app_get(application_id)` cũ bắt agent hỏi mã → ngõ cụt.
  Tool mới liệt kê TOÀN BỘ hồ sơ theo `owner_id`, nhưng cơ chế lấy `owner_id` theo lệnh user: ca
  KHÁCH gọi TRỐNG, VỎ ghi đè `owner_id` = chủ phiên (`mount/read_scope.py`
  `OWNER_INJECT_TOOLS`/`inject_owner_arg`, chạy TRƯỚC `read_scope_refusal` trong
  `run_labpack_fn`) — kể cả agent CỐ truyền id người khác cũng bị ghi đè, không refuse (mục tiêu
  là loại khả năng truyền SAI, không phải bắt lỗi truyền sai). Ca bank/không-customer: KHÔNG đụng
  args, `owner_id` đi nguyên như tool khác — 1 tool 2 cửa cùng chạy. Test 2 chiều bắt buộc (team-
  lead yêu cầu) ở `backend/tests/test_ops_my_applications.py`: khách gọi trống → đúng hồ sơ mình;
  khách cố truyền id khác → vẫn bị ghi đè, KHÔNG lộ hồ sơ người khác. LAB CHƯA có tool này (tự
  viết ở vỏ, không phải re-sync) — `_next_action()` refactor share giữa `ops_plan`/
  `ops_my_applications` (LAB + vỏ đồng bộ, chuỗi giữ nguyên 100% để không đổi output `ops_plan`
  cũ). Đổi tool-set 4→5: 2 test cũ (`test_hotfix_f2_f3.py`, `test_products_ops_port_t123.py`)
  cập nhật set mong đợi — CẬP NHẬT vì thêm tool thật, không phải nới lỏng. — Đổi: mở rộng
  `OWNER_INJECT_TOOLS` nếu có tool tương tự sau này (vd khoản vay/tài sản theo chủ).
- **D-78 · TÊN cho model / ID cho code MỞ RỘNG áp cho THỰC THỂ (eval 23/8, lệnh user "trả ra
  user những viết tắt/id không hiểu")** — SPEC §15 trước chỉ áp cho role/enum (đóng, hữu hạn);
  nay áp thêm THỰC THỂ mở (khách/DN/tài sản/gói vay/hồ sơ vay): `cust_get`/`cust_search`/
  `credit_assess`/5 tool `legal_*`/`legal_related_exposure`/`ops_app_get`/`product_list`/
  `product_suggest` — output DẪN BẰNG TÊN, id LÙI XUỐNG nhưng KHÔNG BỊ BỎ (vẫn nguyên cho
  code/trace — verify bằng test riêng mỗi tool, `backend/tests/test_entity_name_leads_id.py`).
  Cơ chế: ĐỔI THỨ TỰ KEY trong dict trả về (Python dict giữ thứ tự chèn, JSON-serialize giữ
  nguyên thứ tự đó khi model đọc) — KHÔNG đổi tên field/xoá field, chỉ đổi field nào đọc TRƯỚC
  (tiền lệ: đổi `incomeSource` ở lô fix trước đã tự đổi giọng agent mà không ai dạy — cùng cơ
  chế, áp rộng hơn). Tài sản không có tên riêng → dịch `type` sang tiếng Việt
  (`_COLLATERAL_TYPE_VN = {house:Nhà, land:Đất, car:Ô tô}`) — dict nhỏ, LẶP Ở TỪNG FILE
  role-function (đúng quy ước sẵn có: `_now()`/`_rows()`/`_one()` cũng lặp per-file, không có
  module dùng-chung giữa `credit.py`/`legal.py`/`operations.py`). LAB sửa trước, re-sync
  byte-identical vỏ (D-58) — kể cả `customers.py`/`operations.py`/`products.py` không có test
  khoá tự động, vẫn giữ nghi thức để tránh drift. — Đổi: thêm/sửa map ở `_COLLATERAL_TYPE_VN`
  từng file nếu seed thêm type mới (hiện chỉ 3 giá trị: house/land/car).
- **D-79 · SKILL 4 role (credit/legal/operations/products) thêm luật "viết cho người đọc"
  (eval 23/8, Priority 2)** — gọi TÊN khách/tài sản/gói vay thay vì đọc mã trần; KHÔNG đọc tên
  tool ra lời văn (nguồn đã có pill trên card); enum kỹ thuật dịch tiếng Việt khi nói với người
  (`needs_info`→"cần bổ sung thông tin" v.v.). **Thuật ngữ NGHỀ (DSCR/LTV/CIC/GDBĐ/TSĐB) GIỮ
  NGUYÊN** (quyết định của user, không phải agent — RM cần tiếng nghề, dịch ra là coi thường
  họ) — chỉ chú thích 1 lần đầu ca, ĐỊNH NGHĨA LẤY TỪ `wiki_lookup(page='glossary')` sẵn có
  (`deploy/seed/wiki/chung/glossary.md`, đã có đủ DSCR/LTV/CIC/GDBĐ/TSĐB/lane/human_approval...),
  KHÔNG viết định nghĩa thứ hai (2 nguồn sự thật = drift — cùng nguyên tắc D-58 áp cho tri thức
  chứ không chỉ code). Luật giống hệt 4 file, LAB sửa trước (`skills/{credit,legal,operations,
  products}/SKILL.md`) rồi re-sync vỏ. — Đổi: sửa 1 chỗ script insert nếu cần đổi câu chữ đồng
  loạt 4 role.
- **D-80 · Scope KHÔNG đụng ở dispatch "chặn rò rỉ mã nội bộ" (eval 23/8) — cân nhắc rồi bỏ,
  ghi lại để khỏi hỏi lại lần sau:** (a) `credit_cic_get` — không thêm `ownerName` vì tool
  không tạo entity MỚI (chỉ trả nhóm nợ của owner đã biết từ context trước đó qua
  `cust_get`/`cust_search`), rủi ro rò rỉ thấp hơn hẳn 8 tool đã sửa; (b) message lỗi
  `collateral_owner_mismatch` ("X thuộc Y, KHÔNG phải Z") — GIỮ id trần cả 2 owner, vì đây là
  câu cảnh báo gian lận cần định danh CHÍNH XÁC để audit, không phải trình bày hồ sơ thường;
  (c) `app/orch/main_prompts.py` block "KHÁCH HÀNG HIỆN TẠI" — ĐÃ có sẵn luật "KHÔNG dùng thuật
  ngữ vận hành nội bộ" nhưng CHỈ áp khi creator=customer; ca NHÂN VIÊN NGÂN HÀNG (đa số ca eval
  đo 445 lượt/20 ca) KHÔNG có luật này ở tầng MAIN — ngoài scope dispatch "SKILL các role", cần
  dispatch riêng nếu muốn phủ luôn tầng MAIN synthesis (nơi câu "ĐỦ ĐIỀU KIỆN" của Q02 thực sự
  được viết ra). — Đổi: (a)/(b) làm khi có bằng chứng cụ thể cần sửa; (c) team-lead/architect
  quyết có mở dispatch riêng cho tầng MAIN hay không (đo lại số lượt rò rỉ sau lô này trước khi
  quyết — có thể FE mapping + 2 priority này đã đủ).


- **D-71 · T-glossary: Việt-hoá mặt hiển thị — persona-aware, nguồn từ glossary.md, KHÔNG parse lời
  văn agent** (frontend tự quyết theo yêu cầu team-lead 23/8) — user chốt "trả ra user những viết
  tắt/id không hiểu, nên mapping thân thiện". Đo 20 transcript: 445 lượt rò rỉ/20 ca (mã C9xx/L0xx/
  COL9xx/APPxx · enum CIC/DSCR/LTV/eligible/lane/needs_info/human_review_required · tên tool
  cust_get/credit_assess/...). Module mới `frontend/src/glossary.ts` (cạnh `roles.ts`, cùng pattern
  `Record<string,string> + ?? raw`), 4 nhóm khoá:
  - `FIELD_LABEL`/`TOOL_LABEL` — dịch **CẢ HAI CỬA** (khoá kỹ thuật snake_case, không phải "tiếng
    nghề" RM cần giữ — application_id→"Mã hồ sơ", cust_get→"Tra hồ sơ khách hàng"...). Áp ở
    `ApprovalPanel` (action + item label) và `CitationChip` (pill nguồn — team-lead chốt rõ "hiện
    nhãn Việt, GIỮ tên tool làm khoá trace": text hiển thị đổi, `data-testid`/`onClick` param VẪN
    raw `source` → CiteTrace (D-81/T-cite) KHÔNG đứt đường trace, verify bằng test + Chrome thật).
  - `STATUS_LABEL`/`TERM_LABEL` (+ `*_EXPLAIN` cho hover) — **persona-aware** (team-lead chốt):
    cửa ngân hàng (role `user`/`admin`) GIỮ RAW + hover giải thích; cửa khách (role `customer`) DỊCH
    HẲN. `personaOf(role)` 1 hàm dùng chung, thread qua `Workspace→Canvas→CardRenderer→MetricBody`
    (prop `persona`, default `'bank'` — backward-compat card/test cũ không truyền persona).
  - Định nghĩa *_EXPLAIN rút từ `deploy/seed/wiki/chung/glossary.md` (nguồn sự thật, KHÔNG viết
    định nghĩa thứ hai) — chép ý ngắn gọn, không đổi nghĩa.
  - **An toàn chống mangle (N3/§15):** `TERM_LABEL` chỉ áp khi tên chỉ tiêu CHỈ chứa thuật ngữ trần
    (`isBareTerm` — "DSCR" hoặc "DSCR (...)"); tên có câu chữ agent tự soạn quanh thuật ngữ → GIỮ
    NGUYÊN, không đoán/cắt ghép. `STATUS_LABEL` chỉ khớp value EXACT (case-insensitive, so sánh cả
    chuỗi) — value dạng cụm dài agent tự soạn (vd thực tế gặp `"Consumer (unsecured)"` thay vì
    `"consumer"` trần) → KHÔNG khớp, fallback nguyên bản. **Biết trước, chấp nhận:** độ phủ hẹp hơn
    lý tưởng (vd "Nhóm CIC" không dịch vì không phải CIC trần, "Consumer (unsecured)" không dịch) —
    đổi lại: KHÔNG BAO GIỜ mangle câu chữ agent tự soạn thành vô nghĩa. Siết coverage sau nếu cần
    (thêm pattern khớp), không phải việc phá vỡ safety-first.
  - **KHÔNG map lời văn bong bóng chat** (SPEC §15 "Parse text agent ra card") — CHỈ áp field có cấu
    trúc (card.items[].name/value, card.action, approval.items[].label, citation source). Tờ trình/
    document card (nội dung agent soạn) GIỮ NGUYÊN — việc dịch prose là backend-2/SKILL, không phải
    FE.
  - **Mã thực thể → tên (C902→Trần Minh Khoa):** KHÔNG làm — kiểm thấy card/approval payload hiện
    tại (Workspace canvas, khác `ApprovalDisplay` của Control Tower đã enrich sẵn T14) KHÔNG có field
    tên đi kèm id để FE ghép (đúng "KHÔNG hardcode bảng mã→tên ở FE" — không tự bịa). Card *title*
    ĐÃ có tên do SKILL tự viết ("Thẩm định tín dụng — Trần Minh Khoa (C902)") — đủ dùng, không cần
    FE ghép thêm ở field khác. Nếu sau này BE emit thêm field tên đi kèm id trong item cấu trúc →
    làm tiếp, không cần đổi kiến trúc (chỉ thêm 1 nhánh đọc field trong cardUtil).
  — cách đổi: nới độ phủ STATUS_LABEL/TERM_LABEL bằng cách thêm pattern trong `glossary.ts` (regex
  lỏng hơn `isBareTerm`), hoặc đổi field/tool nào không dịch nữa — 1 dòng trong map tương ứng.


- **D-74 · Đổi DEV SERVER canonical: BE `:8888`, FE `:5555` — THAY THẾ D-38 (`:8000`/`:5173`), không
  phải thêm port thứ hai** (user lệnh trực tiếp trong phiên eval 23/8 — §8 lệnh user thắng CLAUDE.md;
  architect thi hành theo yêu cầu team-lead) — vì sao: D-38 chốt `:8000`/`:5173` làm canonical, nhưng
  phiên chạy bộ eval 20 câu qua agent thật 23/8 user đổi sang `:8888`/`:5555` và giữ nguyên suốt phiên
  — CLAUDE.md không cập nhật kịp khiến tài liệu tự mâu thuẫn với thực tế đang chạy: architect review
  lô fix income-verification cùng ngày đọc D-38 → thấy `:8888`/`:5555` LISTEN lạ → SUÝT kết luận
  "debris mồ côi" rồi định dọn (team-lead chặn kịp — server đó đang phục vụ chính ca eval). Đây đúng
  là cái D-38 muốn ngăn ("mọc port") xảy ra theo hướng NGƯỢC: tài liệu sai khiến người đọc sau tưởng
  server canonical đã chết rồi tự dựng cái mới. Giữ NGUYÊN tinh thần D-38 (1 canonical duy nhất, cấm
  mọc port, `--reload --timeout-graceful-shutdown 5` bắt buộc, nghi treo → kill cả cây rồi dựng lại)
  — chỉ đổi SỐ. Thêm luật mới rút từ sự cố: **port lạ đang LISTEN không rõ chủ → HỎI trước, đừng tự
  suy ra bỏ hoang** (khác với D-38 gốc chỉ nói "server cũ lạc → backend dọn" — giờ phải phân biệt
  "cũ lạc" (biết chắc, có evidence — vd log cho thấy process crash) với "lạ không rõ chủ" (không có
  bằng chứng, phải hỏi)). Cũng nhân dịp ghi thêm bẫy MOCK API: `npm run dev` trần mặc định
  `VITE_USE_MOCK_API=true` — 2 người (team-lead lúc đầu phiên, architect lúc review) đều dính, không
  phải do ẩu mà do luật thiếu dòng nhắc. — cách đổi: nếu port lại đổi (vd trả về `:8000`/`:5173` sau
  khi hết nhu cầu chạy song song với phiên eval khác), sửa lại `CLAUDE.md §1` (câu lệnh BE, health-
  check, dòng FE dev, ghi chú e2e/browser) + thêm entry DECISIONS mới nói rõ THAY THẾ D-74, đừng chỉ
  sửa tại chỗ không ghi log — bài học chính của entry này là "đổi mà không ghi" gây hại thật.

- **D-81 · T-cite (EVAL-Q02 finding): card metric `basis` field + citation chip trỏ về audit thật —
  2 quyết gu-thẩm-mỹ/kỹ thuật FE (frontend tự quyết 23/8, theo yêu cầu team-lead)** — (a) **field tên
  `basis: "verified"|"declared"|"system"`** (team-lead chốt tên, KHÔNG phải `verified: bool` — mở
  đường nguồn khác sau). Hình thức hiển thị do FE tự chọn: badge `⚠ Kê khai` (tone `--warn`, cùng họ
  màu với ⚑ case_file flags/HỒ SƠ YELLOW — nhất quán vocab màu sẵn có) đặt NGAY CẠNH giá trị trong ô
  "Thực tế" + tô nền hàng nhạt màu vàng — chọn vị trí này (không phải cột riêng) để badge dính chặt
  vào ĐÚNG con số nó cảnh báo, không tách rời khi mắt lướt. `basis` là TRỤC RIÊNG với `pass`: 1 dòng
  có thể `pass:true` (đạt ngưỡng) VÀ `basis:"declared"` (theo số tự khai) CÙNG LÚC — 2 badge hiện
  song song, không gộp/thay màu nhau. Thiếu field / `verified` / `system` → render Y HỆT trước đây
  (0 badge) — backward-compat tuyệt đối, verify bằng test riêng + demo trực tiếp trên card thật
  qua dynamic-import Vite dev (không cần chờ backend emit field). (b) **CitationChip vốn đã là
  `<button onClick>` thật (không phải bug "không click được" như nghi ban đầu — đã kiểm nhầm phải
  `<code>` trong markdown chat, không phải chip) — cái CHƯA làm là phần "trỏ về" (SPEC §6): banner
  cũ chỉ hiện tên tool + text tĩnh "trace tool-call đầy đủ ở Sprint 4"). Thay bằng `CiteTrace.tsx`
  (component riêng, KHÔNG nhét vào Canvas.tsx) — bấm chip → gọi `auditByTask(taskId)` (card của sub)
  hoặc `auditByConv(convId)` (card của Main, task_id=null) — 2 API ĐÃ CÓ SẴN (dùng ở SubAgentView),
  KHÔNG đụng BE — lọc theo `tool===source`, hiện input/output JSON thật của tối đa 3 lần gọi khớp.
  Chủ động KHÔNG điều hướng sang Control Tower › Nhật ký tool (nơi đó 403 với persona khách, D-56) —
  hiện trace ngay tại Workspace, cả 2 persona dùng được. Lỗi fetch (403/network) → fallback graceful
  (không crash, theo đúng pattern SubAgentView đã có), không giả vờ có dữ liệu. — cách đổi: đổi
  vị trí/hình badge (CSS 1 chỗ `.card-metric__basis`); muốn điều hướng sang Control Tower thay vì
  trace tại chỗ → đổi `CiteTrace.tsx` thành `<a href>`, cần nới quyền audit cho khách trước (D-56).
  *(Renumber 23/8: entry này ban đầu ghi nhầm là D-70, đụng số với D-70 thật "S16 spark shape"
  (dưới, nhiều tham chiếu code — `backend/app/api/stats.py`/`test_cost_stats_t162.py`/
  `sprints/end_sprint_16.md`) — đổi D-81 thay vì đổi cái cũ, không đổi nội dung. Architect
  tự phát hiện lúc review, tự sửa lúc commit — theo luật mới §3 trên.)*

- **D-82 · Repo private mới `shb-digital-private`, remote `private`** (user chốt 22/8, architect
  thi hành) — user lệnh trực tiếp "skip repo cũ, setup repo mới private và push, đừng đụng git
  cũ": 6 commit treo (a057600 demo-polish + 5 commit docs) chỉ tồn tại ở local/working-tree VM,
  chưa lên GitHub → nguy cơ mất nếu VM bị `git checkout .`/hỏng đĩa; `origin` (repo public cũ)
  vẫn khoá push (`DISABLED_push-locked-by-user-19-07`, không đụng — verify `git remote -v` sau
  khi thêm remote mới vẫn còn dòng khoá). Tạo `tinhnguyen0110/shb-digital-private` (private,
  rỗng) bằng `gh repo create`, thêm remote `private` trỏ vào đó, soát secret trên HEAD (chỉ
  false-positive từ "task-"/"sk-abcdefgh..." test fixture redaction — không secret thật), push
  nguyên history `master` (không rewrite/orphan) — verify `git ls-remote private master` ==
  local HEAD == `4a9812c`. 2 file mp4 (12MB) + `frontend/vercel.json` KHÔNG add — vẫn untracked,
  để user chốt riêng (binary vào history là một-chiều). — cách đổi: `git remote remove private`
  (gỡ liên kết) hoặc `gh repo delete tinhnguyen0110/shb-digital-private` (xoá hẳn repo, cần
  confirm) nếu user đổi ý.
  *(Renumber 23/8: entry này ban đầu ghi nhầm là D-69, đụng số với D-69 thật "S16 T16-3 window"
  (dưới, nhiều tham chiếu code — `backend/app/api/stats.py`/`cost.py`/`test_stats_t131.py`/
  `sprints/end_sprint_16.md`) — đổi D-82, không đổi nội dung. Phát hiện khi rà soát trùng số
  toàn sổ (team-lead yêu cầu 23/8) — 0 tham chiếu code ngoài nào dùng "D-69" cho nghĩa này,
  đổi rẻ.)*

- **D-68 · Retrieval PG-adapt + read-scope (T12-2)** (architect chốt 19/7, backend thi hành) —
  (a) **memoryview→bytes**: psycopg2 trả cột bytea = memoryview; fn LAB notes_search làm
  `b"".join(embedding)` raise TypeError → ép bytes TẠI `PGConnAdapter._coerce_row` (choke trung
  tâm, mọi tool hưởng, KHÔNG sửa retrieval.py byte-identical). (b) **read-scope notes_search**:
  ca KHÁCH (owner ctx) → `notes_search` REFUSE HOÀN TOÀN (4-field "dữ liệu nội bộ") — sổ RM là
  nội bộ, khớp luật disclosure; ca bank/admin → cho dùng. Guard tại build_common_retrieval_tools
  (VỎ, không sửa fn LAB). `wiki_*` mở mọi conv (kiến thức quy trình, không PII).
  `legal_related_exposure` đi qua read_scope_refusal role-path sẵn có (owner_id generic-check —
  khách A tra exposure khách B bị chặn). — cách đổi: notes cho khách xem sổ mình → nới guard theo owner.
- **D-68c · Deviation LAB (T12-2): `legal_related_exposure` CTE `via`→`MIN(via)` cho PG** (architect
  duyệt 19/7) — SQLite chấp bare-column `via` trong GROUP BY (chọn row TUỲ Ý = không xác định); PG
  bắt aggregate. `MIN(via)` = bản XÁC ĐỊNH cùng ngữ nghĩa, KHÔNG đổi logic. Verify ground-truth khớp
  LAB y hệt: C013→group B002/B004, group_outstanding 8000 tỷ, group_ok=False (vượt trần nhóm 12500 tỷ
  khi +5000 tỷ). Đây là DEVIATION DUY NHẤT khỏi byte-identical retrieval.py (comment tại dòng L209).
  — cách đổi: **LAB cần re-sync upstream** (user chủ LAB — architect relay); khi LAB sửa xong, port lại byte-identical.

- **D-67 · DELETE ca (T15-3): xoá cả `messages` cùng cards/tasks — audit (tool_calls + approvals
  đã-quyết) GIỮ** (backend decide-and-log ② 19/7) — dispatch liệt kê "conv row + cards + tasks"
  không nhắc messages; nhưng hard-delete để lại messages = row mồ côi mâu thuẫn ý "xoá ca". Phân
  loại: NỘI DUNG ca (cards/tasks/messages) → xoá; DẤU VẾT KIỂM TOÁN (tool_calls, approvals đã
  quyết) → append-only GIỮ. Cả cascade + check-pending trong 1 TX (không nửa-xoá). — cách đổi:
  muốn giữ messages làm lịch sử → bỏ 1 dòng DELETE messages.

- **D-65 · S12 port LAB drop — 4 chốt của USER (19/7, bàn-plan-trước)** — (a) phần VỎ đã có
  (legal/credit SKILL, main_skill) = MERGE-COMPARE có cân nhắc, không port đè: legal v3 VỎ giữ
  brand D-61 ⊕ đoạn SÁCH-TRA-CỨU LAB; **deviation ghi nhận: LAB bơm retrieval vào legal SKILL
  SAU certify không bump version (commit LAB 09fa983 > 4218b5d) — user chấp nhận nguyên trạng,
  không đòi v4**; (b) seed prod = THAY snapshot world 8bf6b4 (khớp hash certify Products/Ops),
  GIỮ bảng users — vì prod chưa dùng thật; (c) planner v0 = cherry vào main_skill, KHÔNG đổi
  kiến trúc MAIN (câu neo: hệ = Claude-Code-clone); (d) GO ngay song song S15, test kỹ, prod
  làm bãi test. Kèm: **SPEC §14 "không vector" LẬT HẸP có chủ đích** — vector CHỈ cho
  `interaction_notes` (bkai bi-encoder local CPU, BLOB+numpy trong tool, KHÔNG pgvector/API
  ngoài) — user đã chốt từ trước, nay thi hành. — cách đổi: từng mục đảo được bằng 1 commit;
  seed đảo bằng snapshot cũ 8b3597cd còn trong git history.

- **D-66 · PR#5 Ollama local: merge để CÓ TRONG REPO, prod không setup** (user chốt 19/7) —
  provider `local` (qwen3:8b, sub_model per-provider) là năng-lực-đã-chứng-minh của kiến trúc,
  không phải đường demo. Prod: thêm `local` vào SHB_PROVIDERS_DISABLED ở deploy kế (giấu khỏi
  picker — container không có Ollama). — cách đổi: bỏ khỏi disabled + cài Ollama trên VM.


- **D-64 · Credential demo trên bề mặt PUBLIC — ✅ ÁP DỤNG phương án (2): che admin/user-RM**
  (lead decide-and-log §7 19/7 sau 1 nhịp treo: đổi-wording đảo được, để admin lộ trên prod
  public trong lúc chờ = giữ rủi ro không cần thiết; user đã được báo, override được bằng 1
  commit). Nội dung phương án (2) — từ dogfood DF-A-01: — prod public mà modal login + API 401 hint
  liệt kê cả cặp đăng nhập QUẢN TRỊ = ai có link đều vào được Tower duyệt phiếu. Quyết: (a) modal login
  chỉ hiện gợi ý account KHÁCH demo (giám khảo vai khách gõ nhanh vẫn được; vận hành viên
  demo biết admin từ script — không cần in lên UI public); (b) API 401 hint đổi generic "Kiểm
  lại thông tin đăng nhập", không liệt kê account. KHÔNG thêm env-flag mới (rào §2 — không thêm
  primitive khi 1 dòng wording đủ). — cách đổi: sếp muốn hiện lại đủ 3 account cho tiện demo →
  revert 2 dòng, hoặc lúc đó mới cân flag.

- **D-63 · S12 (retrieval 4 tầng) HOÃN — xếp SAU, vì LAB đang training nguồn port** (người chốt
  19/7) — S12 phụ thuộc `../shb-digital-experts` retrieval CERTIFIED; LAB còn đang train → nguồn
  chưa khoá, port bây giờ = port bản chưa xong. Thứ tự mới: S11 (cleanup+docs) → **sprint admin
  thống kê/hồ-sơ-lý-do** (data đã có sẵn trong hệ, KHÔNG phụ thuộc LAB — ứng viên tự nhiên) →
  S12 khi LAB drop bản certified. KHÔNG kickoff S12 tới khi người báo LAB xong. — cách đổi: LAB
  drop → đảo thứ tự lại, ROADMAP S12 giữ nguyên phong bì.

- **D-62 · Deploy seed = SNAPSHOT trong repo + entrypoint SEED-NẾU-RỖNG** (architect chốt 18/7,
  backend build + verify) — (a) `deploy/seed/shb-132.db` (2.4MB, md5 8b3597cd, README ghi rõ
  "snapshot deploy — nguồn sự thật vẫn là LAB, refresh = copy + cập nhật md5"); code
  `_resolve_seed_db` fallback chain LAB-sibling → snapshot (dev hành vi cũ, deploy tự rơi,
  0 config) — diệt phụ-thuộc-ngầm LAB-repo-cạnh (cùng lớp lỗi cwd-ngầm); binary vào git = chấp
  nhận có ghi chú. (b) entrypoint `seed_if_empty` (check assumptions>0 → skip) — seed-mỗi-start
  wipe khách C9xx = phá gate S10 "restart giữa ca vẫn nhớ"; migration vẫn luôn chạy; reset =
  lệnh chủ động. Verify: clone-trần sim seed từ snapshot OK + restart-persistence user sống.
  — cách đổi: xoá snapshot + đổi compose command, 2 file.

- **D-61 · BỎ BRAND "SHB" — danh xưng generic "BANK Digital"** (người chốt 18/7 "SHB bỏ đi đặt
  tên bank cũng được"; tên cụ thể architect tự quyết khớp lobby 3D đã dựng chữ BANK) — sweep
  các chỗ USER-FACING: FE (header, Login, title tab), BE (FastAPI title, mail template
  render_email_html + NOTIFY_FROM_NAME default + .env), MAIN_SKILL danh xưng, demo-script,
  footer mail. SKILL legal v3 CERTIFIED có chữ "ngân hàng SHB" → đổi DUY NHẤT danh xưng (không
  đụng luật nào) + note deviation về LAB (hành vi certify không phụ thuộc tên bank). KHÔNG đổi:
  tên repo, path, identifier code, docs nội bộ lịch sử (rủi ro > giá trị). — cách đổi: tên nằm
  ở ít chỗ, grep "SHB" sweep lại được.

- **D-60 · Chat assistant render MARKDOWN qua react-markdown + remark-gfm** (sếp chốt trực
  tiếp 18/7, giữa S7) — assistant + streaming bubble render markdown (heading/bold/bảng/list/
  code/blockquote); user/system bubble GIỮ plain (input người = literal). XSS-safe tự nhiên:
  AST→React elements, KHÔNG dangerouslySetInnerHTML, KHÔNG rehype-raw → HTML/script trong text
  agent hiện literal (unit test + Chrome verify 0 inject), không cần sanitizer. Bundle +157KB
  gzip chấp nhận. — cách đổi: gỡ Markdown.tsx khỏi MessageBubble (2 dòng).

- **D-59 · Verdict phanh: decision SUY TỪ LANE, không thêm cột decision vào assessments**
  (backend phát hiện + architect duyệt, T7-3 18/7) — LAB classify chỉ INSERT `lane` (decision
  suy runtime từ lane+amount); thêm cột = phải sửa classify = phá byte-identity T7-2/N1. Mapping
  tương đương (đối chiếu LAB legal.py:329-332): `reject_recommended ⟺ lane=red` (amount-
  independent) · `auto_approve_eligible ⟺ lane=green ∧ amount≤auto_max` — tầng-2 ma trận đã
  gate amount≤max nên `lane=green` trong nhánh đó ⟺ auto_approve_eligible, recompute theo số
  tiền DISBURSE (nhất quán known-limitation match-owner-mới-nhất). Hệ quả biên: yellow KHÔNG
  chặn tầng-1 (chỉ red chặn). MA TRẬN 3 TẦNG: <500tr auto trừ red · 500tr-2e9 auto nếu green ·
  >2e9 luôn người · assessments rỗng = hành vi cũ y hệt. — cách đổi: đổi ngưỡng/mapping trong
  `app/orch/verdict.py` (1 file), user lật được.

- **D-58 · Labpack diverge khỏi LAB → RE-SYNC TOÀN FILE về bản LAB hiện tại, không vá tay từng
  function** (architect, T7-1 18/7) — backend phát hiện empirical: `roles/credit/functions.py`
  md5 413a634d ≠ LAB fba6455b (`_assumptions` labpack thiếu graceful-skip value chữ → crash khi
  seed key legal; LAB gốc có try/float/continue). `seed_from_lab._filter_rows` hoá ra là
  workaround cho bản stale này. Quyết: (1) diff toàn file labpack vs LAB, dán summary; (2)
  re-sync TOÀN FILE (T7-2 classify import credit_assess kỳ vọng hành vi LAB hiện tại — sync nửa
  file = frankenstein 2 version); (3) chỉ được đổi phần prod BẮT BUỘC đổi (import path — như
  D-55 legal), 0 sửa logic tay; (4) suite phán — test credit cũ lệch số → tester xét (hành vi
  LAB certified là chuẩn, test theo hành vi cũ thì sửa test có note). Bỏ filter 2 key sau sync.
  — vì sao: labpack cam kết byte-identical là RANH N1/D-27 — diverge âm thầm = mất căn cứ
  certify; vá tay từng function tái phạm đúng lỗi đó. — cách đổi: nếu diff LAB quá rộng làm vỡ
  gate cũ → dừng, báo architect xét scope.

- **D-57 · S9 "KHÁCH MỚI + VÒNG ĐỜI HỒ SƠ": signup + form intake + mail Gmail thật + bell**
  (người chốt 18/7 "ok em cứ code còn app password anh gửi sau" — từ input mentor) — (a) app cho
  người MỚI đăng ký: register account → form intake card (thu họ tên/CMND/thu nhập/mục đích...)
  → tạo hồ sơ customers mới + link owner_id; khách mới tra 3 trụ → không bản ghi → lane YELLOW
  "chưa xác minh" → qua người duyệt (hành vi ngân hàng thật, khớp LAB legal honest-null); khách
  CŨ seed = có sẵn hồ sơ. (b) mail thông báo duyệt/giải ngân qua Gmail SMTP + App Password
  (smtplib stdlib, `SMTP_USER`/`SMTP_APP_PASSWORD` trong .env gitignored — NGƯỜI gửi creds sau,
  code no-op sạch khi env thiếu); gửi best-effort async, KHÔNG chết resume. (c) bell in-app phía
  khách (poll — pattern useApprovalBadge) = lưới khi venue mất mạng. Thứ tự: S7 (3 trụ) TRƯỚC →
  S9. — vì sao: mentor pain "user không phải lúc nào cũng ở app" + "app đăng ký thì làm gì có
  thông tin". — cách đổi: lật thứ tự/scope ở kickoff S9.

- **D-56 · ĐẢO D-54: 2 PERSONA — app là CỬA KHÁCH HÀNG, duyệt là việc NGÂN HÀNG** (người chốt
  18/7, discuss với architect) — flow đúng thiết kế gốc: khách vào app tự chat → đội chuyên gia
  số xử lý → khoản vừa/nhỏ agent TỰ DUYỆT theo ma trận thẩm quyền → chỉ khoản lớn/vượt hạn mức
  bắn về đội ngân hàng duyệt. Cụ thể: (a) role `customer` = KHOANH — chỉ thấy ca của mình,
  KHÔNG quyền duyệt (decide quay lại bank-only, đảo D-54), MAIN được inject danh tính khách;
  (b) role bank (`admin` hiện hành) = toàn quyền — thấy mọi ca + Tower + duyệt ⇒ "2-vai-1-account"
  là TẬP CON miễn phí của tách; (c) demo 2 CỬA SỔ cạnh nhau (khách trái, ngân hàng phải — phiếu
  bay real-time), fallback 1-account bank; (d) **S8 (persona split) làm TRƯỚC S7 (LAB port)** —
  người chốt "backend dừng rồi có thể làm s8 trước", tree sạch, T7-1 hoãn nguyên dispatch.
  — vì sao: ngân hàng muốn tích hợp app cho khách vào trực tiếp; engine giữ 100%, chỉ thêm lớp
  persona. — cách đổi: đảo lại thứ tự sprint bất kỳ lúc nào; ma trận v1 = rule 500tr hiện có,
  S7 chồng lane LAB sau.

- **D-55 · Port LAB legal CERTIFIED: byte-identical TRỪ đúng 1 dòng import; adapter mở WRITE
  có kiểm soát** (architect, kickoff S7 18/7) — (a) `roles/legal/functions.py` chép nguyên bản
  LAB (skill v3 · tool a354fd), CHỈ đổi `from .credit import ...` → import từ labpack credit
  của prod (layout roles/<role>/ tách thư mục; user 18/7 đã chốt "share tool tốt nhất" — import
  server-side python = share, không dup); (b) PGConnAdapter (D-27, vốn read-only) mở thêm
  INSERT+commit+lastrowid CHỈ cho bảng `assessments` (emulate qua `RETURNING id`) — LAB code
  giữ nguyên, quyền ghi khoanh vùng; (c) 2 TẦNG ngưỡng SONG SONG: verdict-hồ-sơ (lane/decision
  từ assessments, auto_approve_max_vnd=2e9 LAB) là điều kiện CẦN mới, rule-tiền 500tr disburse
  hiện hành GIỮ NGUYÊN là điều kiện đủ — thắt chặt, không nới (chi tiết Logic ở dispatch T7-3).
  — vì sao: thước LAB đã trả $35 train + certify, sửa nội dung = vứt certify; adapter khoanh
  vùng giữ nguyên tắc gated-path-raw-psycopg2. — cách đổi: lật ở kickoff sau / khi LAB drop
  bản mới (version 4 dấu trong AGENT-legal-DONE.md).

## ① VƯỢT-SPEC

- (trống)

## ① VƯỢT-SPEC

- **D-21 · Data nghiệp vụ → POSTGRES (đúng cấu trúc system thật); tool/skill LÀ VIỆC LAB, vỏ
  cấp conn — cách A2** (người chốt 18/7 — ĐẢO SPEC §7/§10/§12) — SQLite của LAB là ĐỒ THÍ NGHIỆM
  (xoá/sửa/bơm liên tục để train, rẻ+nhanh), KHÔNG phải thành phần system thật. System thật build
  data nghiệp vụ (`customers·businesses·loans·collaterals·cic_records·assumptions` + legal tables)
  trong **1 Postgres** cùng render+audit (1 pool, sạch dưới 1 worker). Từ LAB dựng lại SCHEMA +
  seed-values trong PG; KHÔNG mount file `.db`.
  - **RANH GIỚI CỨNG N1 (người chốt 18/7 — "bạn chỉ lo system, tool+skill để LAB lo"):** đội build
    lo **VỎ** (mount_role, cấp conn, dispatch, event, phanh, canvas, UI) — **KHÔNG viết/sửa tool
    nghiệp vụ, KHÔNG viết skill**. TRÍ KHÔN (tool+skill) = LAB nuôi.
  - **Cách A2 (giữ N3 vỏ-mù + LAB-thả-file):** contract §7 giữ `fn(conn, **kwargs)->dict`; **vỏ
    truyền PG conn từ pool** (thay SQLite). **Tool LAB viết SQL PORTABLE** (ANSI: `%s`/param bind,
    KHÔNG cú pháp SQLite-riêng như `?`, `INSERT OR`, `strftime`). Vỏ KHÔNG đụng logic tool — tool
    nào lỡ dùng cú pháp SQLite-riêng → LAB sửa cho portable, không phải vỏ reimplement. LAB vẫn
    "thả file functions + dán SCHEMAS + xoá stub" (D-18 GIỮ NGUYÊN, chỉ đổi: conn giờ là PG,
    SQL portable).
  - **Write-back (tự quyết theo nghiệp vụ, decide-and-log):** `disburse` GHI NGƯỢC
    `loans.status='disbursed'` (nghiệp vụ thật). Biên nhận vẫn ở `approvals.receipt` = nguồn-sự-thật
    chống-thực-thi-đôi (§4.4); loan status là hệ quả. → business tables CẦN write path → PG đúng.
    (Tool ghi vẫn là LAB viết; vỏ chỉ cấp conn ghi-được thay vì read-only.) — Đổi: người nói disburse
    không chạm data nghiệp vụ.
  - **Sequencing (giữ prove-spine-first):** B2 dựng PG path NHỎ NHẤT — chỉ bảng `credit_assess`
    cần (customers/loans/cic/assumptions) — chạy thông xương sống (chat→dispatch→sub→tool THẬT→
    event→main) TRƯỚC; legal/products/ops + schema còn lại fan-out sau. KHÔNG front-load full
    migration trước xương sống.
  - — Đổi: người quay lại mount SQLite, hoặc chuyển sang A1 (báo LAB viết tool cho PG trực tiếp).
- **D-22 · Conn cấp cho tool LAB = psycopg2 SYNC conn chạy trong `run_in_executor`** (team-lead
  chốt 18/7, decide-and-log — backend nêu, verify nguồn LAB) — fn LAB là **hàm THUẦN SYNC**
  (`def credit_assess(conn, ...)` + `conn.execute().fetchone()`, DB-API style — verify tại
  `../shb-digital-experts/missions/shb-132/tools/functions/`). Interface §7 "fn thuần, không
  import SDK/async" GIỮ NGUYÊN. Vỏ `mount_role`: pool **psycopg2** (sync conn, `%s` param bind
  — DB-API giống SQLite `?`, fn gần như chỉ đổi placeholder), mỗi call `acquire` 1 conn rồi chạy
  `fn(conn, **kwargs)` qua `loop.run_in_executor` → **không block event loop** (khớp rủi ro (b)),
  giữ được fn sync (không ép LAB async). Ghi (disburse) = conn transaction ghi-được, bỏ ràng
  read-only. KHÔNG dùng asyncpg (async-only → ép fn async → phá interface). — Đổi: người/architect
  chọn asyncpg + LAB async, hoặc A1.

## ② TỰ-QUYẾT

- **D-54 · SPEC §11/§12 mô tả LỆCH quyền duyệt — người sửa 18/7: USER NÀO CŨNG DUYỆT ĐƯỢC mọi
  nghiệp vụ; Control Tower = màn GIÁM SÁT/THỐNG KÊ** — người: "user ở đây vẫn được quyền approve
  mọi nghiệp vụ; Tower kiểu thống kê cost, history tool agent." Nhất quán D-39 (người dùng app =
  nhân viên cấp cao có quyền). Giá trị phanh KHÔNG đổi: điểm là tool không tự chạy — cần NGƯỜI bấm,
  không phải cần đúng chức danh. Sửa: decide + approvals list + audit + interrupt require_admin →
  require_user (no-cookie vẫn 401); Tower đổi cách kể = giám sát & thống kê (audit/cost/trace, tiện
  thể duyệt gom); duyệt CHÍNH vẫn tại card trên canvas trong luồng user. SPEC §11 "admin" đọc là
  "user đã đăng nhập". — Đổi: sau này có phân quyền thật (RM/giám đốc) → thêm role check lại.
- **D-53 · T5-1 polish 2 quyết (architect 18/7):** (a) **font SELF-HOST** (15 woff2 Be Vietnam Pro
  → public/fonts, BỎ Google Fonts CDN — mạng venue thi không tin được, demo không phụ ngoại cảnh
  như seed-reset/provider-standalone; verify 0 request gstatic). Gốc: tokens khai font nhưng
  index.html không import → toàn app fallback system-ui, lệch typography lớn nhất so design.
  (b) **canvas "Đội làm việc" 2D-tiles → SPATIAL CONSTELLATION** (Main giữa glow + sub tỏa góc +
  đường nối chấm SVG, active=chảy xanh) — CSS/SVG THUẦN trong timebox 1 buổi, KHÔNG three.js
  (D-24 3D vẫn hoãn); behavior giữ (click→SubAgentView). Đòn bẩy demo cảnh-1. — Đổi: quay lại
  tiles (CSS class) / nâng 3D S-sau.
- **D-52 · Track nghiệp vụ tín dụng (pain point người ra đề) = ĐỢI LAB TRAINING → PORT; S5 tiếp
  demo-prep + features/polish (NGƯỜI chốt 18/7)** — người ra đề + mentor cho pain: luồng Tín dụng
  → Pháp lý-tuân thủ (QUAN TRỌNG NHẤT — duyệt hồ sơ từ 3 nguồn: Bộ CA/thân nhân-tiền án · CIC ·
  lương/quá trình làm việc) → phân tầng duyệt (vay lớn NGƯỜI duyệt · hồ sơ XANH agent tự duyệt) →
  Vận hành tổng hợp cuối. Architect assess: đáng làm (pain người chấm = rubric ngầm). Người chốt:
  **tool/skill 3-nguồn = TRÍ KHÔN = LAB đang training — check rồi PORT vào** (đúng N1/D-18: LAB
  thả functions+SKILL, vỏ mount tự ăn), vỏ KHÔNG tự chế. LAB chưa xong → S5 tiếp features + polish
  UI/UX. Khi LAB drop: port tools → dạy MAIN luồng tuần tự (prompt) → phanh phân tầng (vỏ, rule
  threshold+verdict-xanh) → sửa demo-script cảnh 1-2. — Đổi: LAB xong sớm → kéo track lên ngay.
  - **Bổ sung (người, cùng ngày): LAB KHÔNG train MAIN — chỉ train riêng legal → MAIN = VIỆC VỎ,
    làm NGAY không đợi:** (a) dạy MAIN_SKILL luồng nghiệp vụ TUẦN TỰ (Tín dụng trước → kết quả
    chuyển Pháp lý KÈM bàn giao trong brief → Vận hành tổng hợp CUỐI) — vỏ sở hữu MAIN_SKILL
    (tiền lệ D-46), verify hành vi bằng ca thật. (b) phanh PHÂN TẦNG phần vỏ: rule threshold
    (amount < ngưỡng → AUTO-APPROVE tại tầng tool, vẫn phiếu+audit "duyệt tự động rule"; vượt →
    chờ người như hiện tại) — phanh là của vỏ (D-18). (c) verdict hồ-sơ-xanh từ legal LAB ghép
    vào rule khi LAB drop.
- **D-51 · Model picker Ở COMPOSER cạnh nút gửi (NGƯỜI chốt 18/7) + "+Ca mới" = DRAFT, ca tạo
  LAZY lúc gửi câu đầu** — người chốt vị trí picker; hệ quả kỹ thuật: BE lưu provider/model per-conv
  lúc TẠO → picker-chọn-sau-khi-bấm-Ca-mới (eager cũ) = model không áp (FE round-trip đầu verify SAI
  thứ tự, architect nghi dây đứt, FE đính chính + fix). **Lazy-create:** "+Ca mới" mở draft (không
  POST) → picker+composer hiện → gõ câu đầu → createConversation(title, provider, model) → picker
  LOCK sau lượt đầu (model chốt per-conv). Backend confirm pattern, không cần PATCH endpoint. Verify
  đúng thứ tự user thật: draft → chọn zai/glm → câu đầu → conv provider="zai" ✓. — Đổi: BE cho đổi
  model per-turn → bỏ lock + eager lại được.
- **D-50 · ĐỔI MÔ HÌNH (NGƯỜI chốt 18/7): chuyên gia = AGENT RIÊNG BIỆT bền (không phải subagent
  dùng-1-lần); MAIN chỉ là ĐIỀU PHỐI VIÊN + cửa nói chuyện với user — LẬT anti-pattern #15
  claude-sdk.md** — người: "agent ở đây là 1 agent riêng biệt chứ không hẳn là 1 subagent; main
  chỉ là người điều phối hoặc nói chuyện trực tiếp với user." Như chi nhánh thật: chuyên gia =
  nhân viên THẬT có danh tính + ký ức việc mình làm, không phải thời vụ gọi-1-lần.
  - **Hệ quả giải cùng lúc:** (a) Hướng-2 "A nhận biên bản" hết nghịch lý — agent Ops của ca là
    MỘT con bền, duyệt xong RESUME đúng nó (nhớ mình xin phiếu), không còn "B lạ". (b) F2b chat-
    với-sub thành tự nhiên (agent bền chat được). (c) Kỹ thuật = port cơ chế MAIN-resume có sẵn
    (S1, landmine đã xử): session lưu theo **(conv, role)** — dispatch role lần 2 cùng ca =
    RESUME session role đó thay spawn mới.
  - **Phạm vi đề xuất (architect, chờ người xác nhận):** bền theo CA trước (mỗi hồ sơ 1 đội, không
    rò thông tin giữa khách — khớp compliance); toàn-cục sau nếu cần.
  - **Docs sửa chủ đích khi build:** claude-sdk.md #15 → "sub disposable là MẶC ĐỊNH cho task
    độc lập; sub-resume per-(conv,role) cho agent bền (D-50)". §3 MAIN-bền/SUB-tươi → cập nhật.
  - **Timing:** S4 đóng bình thường; build ở S5/sau demo ("pass hết task hiện tại trước" — người
    chốt cùng ngày). — Đổi: người thu hẹp lại (chỉ 2 ca resume-sau-duyệt + chat) / mở toàn-cục.
- **D-49 · Đợt T4-2/3/4 — các quyết nhỏ (architect signoff 18/7):** (a) interrupt `target=main`
  SKIP → 400 target_not_supported (SPEC §11 body target mở rộng sau — chỉ huỷ sub trước). (b) compare
  poll "SETTLED" (idle/done VÀ không task queued/running, HOẶC waiting_approval/failed) — break ở idle-
  lần-đầu = so sánh lúc main mới giao việc, demo tệ hơn single. (c) malformed-uuid từ ngoài → catch
  InvalidTextRepresentation Ở STORE (→None→404 tự nhiên) thay validate router — nhất quán _exists_sync
  T3-2, mọi caller hưởng; rà đủ 3 API (interrupt/decide 500→404, audit 400 sẵn). (d) thinking SSE
  LIVE-only không persist (SPEC không đòi bảng thinking; reload chỉ toolcall từ audit). (e) T4-5
  card-trùng = PROMPT-fix không present-dedup (dedup theo title có thể nuốt card hợp lệ — đổi card
  semantics rủi ro N5 không đáng polish). — Đổi: từng mục theo nhu cầu demo.
- **D-48 · tool_calls audit (T4-1): thêm `conv_id` + SSE toolcall thêm `id` — mở rộng tương thích
  SPEC §9/§10 (architect signoff 18/7)** — (a) `conv_id` vào tool_calls: main tool có task_id=null →
  không join tasks được → cần conv_id filter audit theo ca. SPEC §10 là cột TỐI THIỂU; thêm cột phục
  vụ query không phá invariant append-only. (b) `id` vào SSE toolcall {id, task_id, tool, summary,
  cost}: FE dedup (live SSE + reload GET /api/audit chồng → id khớp tránh trùng). (c) `cost`=null
  per-tool CHẤP NHẬN — SDK chỉ expose per-TURN (ResultMessage) → cost meter dùng tasks.cost; per-tool
  defer, KHÔNG giả số. — Đổi: LAB/SDK expose per-tool cost → wire lại.
- **D-47 · Race resume-dispatch = guard A/B re-dispatch TỪ task_done (không đua trước) — N2 tầng điều
  phối** (architect chốt + advisor + tester verify, 18/7) — race: admin duyệt NHANH hơn Ops-lần-1 return
  → resume-dispatch (approval_decided) đua trước unregister → orch_dispatch created:false → MAIN đọc
  task_done STALE → báo "vẫn chờ" (sai), phiếu approved treo. Cơ chế cũ dựa MAIN tự phục hồi = NÃO gánh
  lỗi VỎ (vi phạm "vỏ đưa thông tin ĐÚNG LÚC"). **Fix (`_resume_dispatch_guard` đầu `_turn_runner`, commit
  cd1bd24):** A) approval_decided(approved)+role còn running → SKIP MAIN (grant = approval row approved-
  chưa-used, ZERO state mới). B) task_done+grant+role vừa free → server re-dispatch ops#2 (fire-forget) +
  SUPPRESS MAIN report → ops#2 claim→'used'→grant tự clear. KHÔNG đụng _report ordering. **Verify:** cô
  lập L102 5/5 GREEN + transcript (MAIN dispatch 1 lần created:true, guard-B server-side, không stale-read)
  = tất định bằng CƠ CHẾ không may nhờ MAIN. ("flaky" ban đầu = nhiễm chéo test harness L007 chung, không
  phải sản phẩm.) **HỞ treo S4:** guard-B KHÔNG có trần re-dispatch → ops#2 fail BỀN → task-storm (money-safe,
  rollback atomic; bound cần migration attempt-state = hố S3 → T4-0). — Đổi: bound loop / đổi grant sang
  registry field.
- **D-45 · Provider cho SDK = PORT pattern `battle/core/runtime/providers.py` (KHÔNG chế bánh xe)** (người
  chốt 18/7 "battle đã giải provider, env còn hiệu lực, đừng tự chế") — ROOT bug :8000 treo khi
  dispatch: shb `ClaudeAgentOptions` KHÔNG set `env=` → SDK rơi về CLI auth bundled (giống provider
  `claude-cli` subscription của battle); nếu server thiếu CLI auth / hết quota → `query()` HANG (không
  fail nhanh) → main treo, 0 dispatch. **Battle đã giải:** `env={ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN,
  ANTHROPIC_API_KEY}` per-session vào `ClaudeAgentOptions.env` (KHÔNG đụng process env → đa-provider song
  song). Config: `battle/configs/providers.yaml` (claude-cli subscription default · zai=GLM · wrap=GPT) +
  secret `battle/.env` (`${VAR}` interpolate). Probe 18/7: zai SỐNG (trả model list), wrap host nội bộ
  không reachable ngoài psa.team. **Quyết:** port Providers registry (yaml+.env parser + resolve_env) vào
  shb backend; MAIN/SUB options nhận provider_env. Provider mặc định = claude-cli (subscription, env rỗng
  — chạy như hiện tại NẾU server có CLI auth); fallback đa-provider (zai) khi cần floor/không CLI auth. —
  Đổi: người chọn provider khác / chỉ dùng CLI auth (thì fix treo = đảm bảo CLI auth có trên server).
  - **D-45b · Model/provider CHỌN ĐƯỢC trên UI + env setup (người chốt 18/7):** (1) **DEFAULT = blunder/
    subscription** (claude-cli, env rỗng — CLI auth máy chủ, đơn giản nhất, không cần key). (2) **User
    chọn model trên UI** — dropdown đơn giản: `GET /api/models` trả list (name/kind/models/has_key — KHÔNG
    lộ key, port `Providers.public_view()` battle) → FE dropdown → chat/conversation nhận `model?`/`provider?`
    optional (bỏ trống = default). (3) **ENV setup:** `.env` shb khai provider default + biến key (mẫu
    `.env.example`); `providers.yaml` khai 3 kind: `subscription` (blunder/CLI, env rỗng) · `api` custom
    (base_url+key, vd zai/wrap) · `api native` (Anthropic thẳng, ANTHROPIC_API_KEY). Port nguyên pattern
    battle (`POST /sessions` nhận provider param + `GET /models` + `_base_.yaml` model ladder). — Đổi:
    người khoá 1 model (bỏ dropdown) / đổi default sang api-native.
- **D-44 · Sửa `roles/operations/SKILL.md` khớp T3-1 (disburse ĐÃ mount) — KHÔNG vi phạm N1** (tester
  tìm 18/7, architect quyết) — SKILL.md operations dòng cũ nói "giải ngân CHƯA có, sprint sau" NGƯỢC
  thực tế (T3-1 mount disburse thật). Rủi ro: Operations sub đọc skill trước tool-list → có thể từ
  chối gọi tool / trả "chưa hỗ trợ" (loại lỗi skill-lệch-thực-tế đã thấy gate S2). **N1 GIỮ:** file
  này là STUB VỎ TỰ VIẾT (D-35 "vỏ viết, LAB đè khi đẻ thật") — KHÔNG phải skill LAB thật → sửa cho
  khớp cơ chế vỏ (phanh disburse) là việc của vỏ, không đụng trí-khôn LAB. Khác D-36 (present-skill):
  D-36 dùng file provisional CẠNH vì không được đụng SKILL gốc; đây SKILL gốc là của vỏ nên sửa thẳng.
  Thêm mục "Giải ngân (disburse — CÓ PHANH)": gọi tool thật, lần đầu bị chặn = ĐÚNG quy trình (không
  nói "chưa hỗ trợ"), sau duyệt gọi lại chạy thật + biên nhận. — Đổi: LAB đẻ operations skill thật →
  xoá stub này (cả mục disburse), swap skill LAB.
- **D-46 · Dạy MAIN_SKILL route "giải ngân" → dispatch disburse (KHÔNG vi phạm N1 — vỏ tự viết)**
  (backend tự-quyết 18/7, đã báo architect+FE; đảo được — prompt text) — LỖ HỔNG routing tìm khi
  e2e S3 qua chat: hệ hỗ trợ disburse ở MỌI tầng (ops CÓ tool + allowed_tools, ops SKILL D-44 CÓ mục
  giải ngân, phanh+phiếu+card+resume đủ) TRỪ chỗ MAIN định tuyến. `main_session.py` MAIN_SKILL dòng cũ
  mô tả `operations = "lộ trình xử lý hồ sơ"` DUY NHẤT → user nói "Giải ngân L001 5 tỷ" thì main dịch
  về brief gần nhất nó biết = "lập lộ trình timeline" → ops chạy ops_plan, KHÔNG gọi disburse → KHÔNG
  có phiếu (FE chờ mãi không thấy ticket). **Fix hẹp:** dạy main operations có HAI loại việc, phân
  biệt theo yêu cầu — "lộ trình/timeline" → brief ops_plan; "GIẢI NGÂN/chuyển tiền" (có mã khoản +
  số tiền) → brief nói THẲNG "thực hiện giải ngân... Gọi tool disburse" (KHÔNG viết "lộ trình", nếu
  không model co về ops_plan vì chữ "giải ngân" ở cả hai). **N1 GIỮ:** MAIN_SKILL là "vỏ TỰ VIẾT
  (mỏng)" (comment dòng 37 file) — điều phối/routing là VIỆC CỦA VỎ, không đụng trí-khôn LAB. **Verify
  THẬT (không tin diff skill):** chạy lại repro `chat "Giải ngân khoản vay L001 số tiền 5 tỷ đồng"` →
  main brief ops = "Thực hiện giải ngân... Gọi tool disburse" ✅ → ops gọi disburse → phiếu pending +
  card approval canvas ✅ → admin decide approved → resume → giải ngân thật (loan='disbursed',
  used_at+receipt SET, no-double) ✅. Suite test_gated+test_approvals 27 passed sau edit. — Đổi:
  LAB/architect đổi cơ chế routing, hoặc design chốt disburse trigger qua NÚT pipeline thay vì chat.
- **T3-2 THI HÀNH · Resume (admin decide → event đánh thức main) — REUSE handle_room_event, KHÔNG
  chế cơ chế mới** (backend T3-2, architect Logic) — khép vòng phanh: người bấm Duyệt/Từ chối UI →
  API decide → main giao lại Ops → gọi lại disburse → wrapper bước 2 claim → chạy. (1)
  `store_approvals.py` tách (D-34 — store.py 409 LOC): `list_pending(conv_id?)` + `decide(id,
  decision, decided_by, reason)` ATOMIC một chiều `UPDATE…WHERE status='pending' RETURNING` →
  rowcount 0 (2 admin bấm/double-wake) → None → API 409 (đã quyết) / 404 (không tồn tại, phân biệt
  qua approval_exists). (2) API `app/api/approvals.py`: GET /api/approvals?status=pending (admin) +
  POST /api/approvals/{id}/decide (admin, body {decision:approved|rejected, reason?}) → 400 decision
  lạ. (3) `_emit_and_wake`: SSE approval.decided {phieu:{id,action,status,decided_by,reason}} + ĐÁNH
  THỨC main qua `handle_room_event(conv_id, "approval_decided", payload)` — CÙNG đường task_done sub
  (§4.4, KHÔNG chế mới). Cả approved LẪN rejected đánh thức (main báo user). (4) `run_main_turn` nhánh
  event `approval_decided`: prompt nói THEO HÀNH ĐỘNG + tham số (KHÔNG phiếu-id §15) — approved→giao
  Ops gọi lại, rejected→báo user. CTX reset D-33 đã có (approval_decided qua run_main_turn giống
  task_done — KHÔNG thêm contextvar mới). Verify: decide atomic + 400/404/409 + đánh thức reuse +
  prompt + HTTP thật (decide→200 approved, 2 lần→409). 14 test. D-42 (agent không block/poll) giữ.
  — Đổi: LAB đẻ role duyệt riêng, hoặc đổi decide semantics.
- **T3-1 THI HÀNH · Phanh wrapper THREAD-CONN (1 conn/tx xuyên claim+inner+receipt) — chống
  money-doubling cơ bản (D-40)** (backend T3-1, advisor + architect review) — `app/orch/gated.py`:
  (1) `payload_hash` 1 hàm (float-normalize + None/non-biz drop + sort — verify equivalence
  int/float/order/ts cùng hash, 1tỷ≠5tỷ). (2) `_gated_txn` = LÕI ĐỒNG BỘ 1 psycopg2 conn (raw
  %s, KHÔNG PGConnAdapter — adapter chỉ cho LAB read tool `?`), 1 tx, 4 bước, KHÔNG await bên
  trong, chạy qua `asyncio.to_thread` (D-22 không block loop). **INVARIANT: receipt-save TRONG
  CÙNG tx với claim+inner → `status='used' ⟺ receipt present`** — inner throw → rollback → phiếu
  về 'approved' (retry sạch); tách tx = money-doubling window. (3) SSE STRICTLY SAU commit
  (`_gated_txn` trả to-emit struct → handler emit sau to_thread — rollback không emit card ma).
  (4) card approval type='approval' NGOÀI present enum (vỏ tự sinh §6, id vỏ-inject). (5)
  GATED_WHITELIST={disburse} wire ở mount loop (name in whitelist → gated handler; read giữ
  per-call). disburse stub vỏ (D-18) ghi loans.status='disbursed'. Migration approvals (8e8edc5b9187,
  server_default uuid + composite index key, downgrade plain drop). Verify 4 nhánh + invariant
  rollback + card SSE (11 test). D-40: atomic claim + biên nhận CÓ, KHÔNG crash-injection gate.
  N1 giữ (disburse fn nhận conn vỏ cấp). — Đổi: LAB đẻ ops disburse thật → swap GATED_TOOLS['disburse'].
  - **Hở đã biết (deferred/acceptance — advisor review, KHÔNG phải bug, ghi để không thành gap im
    lặng):** (a) **Race sinh phiếu-RÁC (tester tìm 18/7, FIX bằng advisory-lock)** — 2 gọi disburse
    đồng thời (mỗi gọi conn/tx riêng qua to_thread, READ COMMITTED không thấy phiếu đối thủ) → lệnh
    thua rớt bước 4 → đẻ phiếu pending + card GIẢ. **Money invariant GIỮ** (13/13 tester + 5/5 architect,
    luôn đúng 1 disbursed; biên nhận bước 1 + claim atomic chặn double-spend). Rác cosmetic, KHÔNG tiền
    đôi. **FIX: `pg_advisory_xact_lock(hash(conv_id,action,ph))` đầu `_gated_txn` — serialize per-key,
    con thua chờ con thắng commit → thấy used/pending → không đẻ giả; cứu CẢ 2 variant.** (partial-
    unique-index KHÔNG đủ: `used` không nằm trong index → variant gọi-sau-used lọt → dùng advisory-lock.)
    lock_key = `int(sha256(f"{conv_id}:{ph}")[:15],16) & 0x7FFF...` — **sha256 KHÔNG `hash()` Python**
    (PYTHONHASHSEED randomize → không deterministic cross-process; D-38 `--reload` spawn process mới +
    tương lai đa-worker). Hành vi con-thua sau fix: chờ lock → thấy phiếu `used` bước 1 → trả **biên
    nhận cũ** (disbursed:true + hint "ĐÃ thực thi"), KHÔNG execute lần 2 → verify 10× `[EXEC,RECEIPT]`,
    execute_thật=1, used=1, total_phiếu=1 (0 rác), loans disbursed 1 lần. (Assert test đo invariant
    bằng `used_count==1`/phân biệt EXEC-no-hint vs RECEIPT-có-hint, KHÔNG `disbursed_count==1`.)
    (b) **`amount` default=0** → disburse thiếu amount vẫn chạy,
    card duyệt hiện amount trống → admin duyệt mù. Chấp nhận demo (Ops luôn gửi amount); siết =
    đổi schema `amount required`. (c) **Bằng chứng "no-double" đến từ CƠ CHẾ** (phiếu `used` +
    row-lock EvalPlanQual claim, advisor xác nhận đúng), KHÔNG từ đếm side-effect — vì disburse stub
    chỉ set `status='disbursed'` (idempotent, không có sổ tiền để trừ đôi). Đúng scope stub; LAB đẻ
    disburse có side-effect đếm được → test phải assert count.
- **D-42 · Luồng CHỜ-DUYỆT: agent KHÔNG block/poll — chặn→báo main→KẾT THÚC LƯỢT; đánh thức là
  T3-2** (người hỏi 18/7, architect trả) — Ops gọi disburse → wrapper trả `approval_required` +
  hint "Đã gửi chờ duyệt — báo main và kết thúc lượt". Agent KHÔNG đứng đợi (không deadlock để né →
  **KHÔNG cần auto-approve**). Người bấm Duyệt trên UI → API decide (T3-2) → **event đánh thức main**
  → main giao lại Ops → gọi lại disburse → wrapper bước 2 claim → chạy. "handler resume" người thấy
  thiếu = T3-2 (đã plan, dispatch ngay sau commit T3-1), KHÔNG phải bế tắc. Auto-approve sẽ phá đúng
  deliverable #3 (phanh = két cần chìa) → mất thứ để demo. Nếu cần đường-tắt-test lúc T3-2 chưa xong:
  thêm env `DEV_AUTO_APPROVE` tách bạch (default OFF, giống D-39), KHÔNG đụng lõi phanh — chờ người
  xác nhận có muốn không. — Đổi: người muốn auto-approve thật → bật env, lõi phanh nguyên.
- **D-40 · S3 PHANH = HAPPY-PATH demo (bấm-duyệt-trên-UI chạy được); atomic/biên nhận = code cơ
  bản theo spec KHÔNG đào sâu; BỎ crash-injection gate** (NGƯỜI chốt 18/7 — nắn altitude) — demo
  = luồng: agent gọi disburse → két CHẶN → thẻ approval hiện UI → admin BẤM duyệt → giải ngân chạy
  (loans.status='disbursed') → xong. Đây là 80% giá trị + thứ giám khảo bấm-nút-thấy.
  - **Chống-giải-ngân-đôi (atomic claim + biên nhận):** là xử lý trường hợp LỖI (retry mạng đứt /
    race 2-gọi-đồng-thời) — chỉ xảy ra app THẬT production tải cao. Demo happy-path KHÔNG gặp. Trong
    demo "giải ngân" = ghi 1 dòng DB (loans.status), KHÔNG tiền thật → đôi = ghi status đôi vô hại.
  - **VẪN LÀM MỨC CƠ BẢN** (rẻ, ăn điểm nghiệp vụ bank — code đi-kèm wrapper 4-bước, viết 1 lần là
    có): biên nhận theo key + atomic UPDATE…WHERE claim. KHÔNG phải việc riêng, KHÔNG tốn thêm mấy.
  - **BỎ (robustness production, quá tay demo 48h):** test dàn cảnh crash-giữa-chừng / kill server
    chứng minh không-đôi. Gate S3 KHÔNG ở ca crash-injection.
  - **GATE S3 = happy path:** agent gọi giải ngân → két chặn (approval_required + phiếu pending +
    card approval UI) → admin bấm Duyệt → event resume → giải ngân chạy → loans.status='disbursed'.
    Bấm Từ chối → không giải ngân. Atomic/biên nhận CÓ trong code (spec) nhưng KHÔNG điều kiện gate.
  - **Vai:** mọi người vào thẳng ADMIN full quyền (D-39 skip-auth — người cấp cao dùng tool gated).
    Bỏ phân biệt RM/admin ở luồng demo (người chat = người duyệt = admin). — Đổi: người muốn 2-vai
    thật (RM xin, admin duyệt riêng) hoặc kéo crash-robustness vào scope.
- **D-39 · DEV skip-auth (`DEV_SKIP_AUTH`) → vào thẳng vai ADMIN full quyền; flag OFF = auth như
  cũ** (NGƯỜI yêu cầu — architect design; dispatch SAU verdict gate S2) — dev/demo nội bộ tiện:
  bỏ login, mọi request = admin seed. **Thiết kế (1 chỗ, an toàn):**
  - **BE:** env `DEV_SKIP_AUTH` (bool). Deps `require_user`/`require_admin` (app/auth/deps.py) —
    đầu hàm: flag ON → trả THẲNG claims admin seed (`{username:'admin', role:'admin'}`), bỏ qua
    cookie/JWT. Flag OFF → auth JWT như cũ. Skip CHỈ ở deps layer (1 chỗ, không rải). Default env
    trong docker-compose dev = ON (lệnh user "hiện tại tất cả vào admin"); code default OFF (an toàn
    — flag phải bật tường minh).
  - **AN TOÀN (architect thêm):** boot log CẢNH BÁO khi ON — "⚠️ DEV_SKIP_AUTH ON — mọi request =
    admin, KHÔNG dùng prod/demo thật". Tránh lọt prod im lặng. Prod/demo = env OFF.
  - **FE:** boot check `GET /api/auth/me` (hoặc /config) → BE trả admin không cần cookie → FE skip
    màn login, vào Workspace vai admin. Flag OFF (BE 401) → login flow như cũ (T1-4++ GIỮ, không vứt).
  - **Test:** auth test cũ giữ (flag OFF); thêm test flag ON → require_* trả admin.
  - **Sequencing:** dispatch code SAU verdict gate S2 (:8000 --reload, sửa code = reload = phá gate).
    Nhét commit đóng S2 nếu gọn, hoặc task đầu S3. — Đổi: người siết bỏ skip-auth (chỉ login thật).
- **D-38 · DEV SERVER: 1 canonical `:8000` chạy `uvicorn --reload`, chủ = backend, CẤM mọc port**
  (NGƯỜI chốt — thay/mạnh hơn D-37) — root cause 3-server-lạc (8000/8002/8004): server không
  auto-reload → fix xong server stale → agent né restart (sợ giẫm phiên + sandbox không pkill) →
  mọc port mới → suýt gate trên code cũ + 2 chỉ-dẫn-port đâm nhau. **Luật:** (1) MỘT server
  `:8000` `--reload` (code fix tự nạp, hết stale, hết lý do mọc port); (2) chủ = **backend** (dựng
  detached + health-check); restart cứng (đổi env/migration) → báo 1 câu trước; (3) **CẤM agent tự
  mở port mới** cho verify — mọi e2e/browser đánh :8000; unit/integration dùng in-process
  (TestClient/ASGI), không cần port; (4) server cũ lạc → backend dọn (có quyền kill), giữ :8000.
  **Lưu ý --reload:** reload wipe in-process state (registry/room) — chấp nhận dev (boot-cleanup xử
  cờ mồ côi §8); gate-run cần state nguyên → chạy xong đừng sửa file giữa chừng. — Đổi: người cho
  nhiều server song song (thì scope _cleanup_orphans theo instance-id). *(D-37 gộp vào đây.)*
- **D-37 · DEV: 1 SERVER CANONICAL cho live-SDK test (không multi-server-cùng-DB)** (architect
  phân xử T2-4 — tester phát hiện) — `_cleanup_orphans` (§8 boot-cleanup) UPDATE tasks running
  toàn DB ở MỌI boot() = ĐÚNG thiết kế 1-worker prod (registry sống trống sau restart → task
  running DB là cờ giả). NHƯNG multi-server-dev-cùng-1-Postgres → mỗi boot bắn tasks running của
  server khác ("server restart" oan). **KHÔNG sửa code** (prod 1-worker đúng — §1/§8). **Quy ước
  dev: 1 server canonical DUY NHẤT sống cho live-SDK/gate test** — port 8000 (CLAUDE.md §1), khởi
  từ commit HEAD mới nhất, FE + tester cùng trỏ. Kill server cũ trước khi khởi mới (tránh code cũ
  + stomp). — Đổi: nếu cần nhiều server dev song song → scope `_cleanup_orphans` theo instance-id
  (thêm cột/env), nhưng KHÔNG cần cho demo 1-worker.
- **D-33b ĐÓNG (T2-2 concurrency test GREEN) · inline-await giữ, KHÔNG cần §6-spawn** (backend
  T2-2 — advisor: green đóng note, chỉ red mới license convert) — test STAGGERED 3× (`tests/
  test_concurrency_d33.py`): main-turn CHẬM giữ slot in-flight → 2 sub delay khác nhau báo
  task_done KHI main busy → mỗi task_done ĐÚNG 1 main wake, no lost/double, board consistent.
  + 4-sub no-event-lost. → inline-await `_report→handle_room_event` AN TOÀN dưới concurrency
  thật. D-33 note S2 tech-debt ĐÓNG — không convert §6-spawn (convert re-open spine cho lợi ích
  không có). 2-line switch vẫn để dành nếu S3+ đổi. — Đổi: RED ở test tương lai → convert.
- **T2-2 · Legal mount THẬT + products/ops STUB (skill vỏ có present) — 4 role đủ** (backend
  T2-2) — legal.py byte-identical LAB (diff xác nhận) mount qua adapter D-27 (verdict clear chạy
  thật); 4 bảng legal (legal_requirements/owner_documents/collateral_legal/restricted_purposes)
  migration + seed từ LAB (9/71/7/6 rows). products/ops = STUB vỏ-viết (isMock:true MỌI return,
  1 tool/role, SKILL vỏ CÓ present type=options/timeline — D-35). discovered_roles = {credit,
  legal, products, operations}. Legal skill LAB KHÔNG present → legal real-card = bonus (không
  provisional cho legal S2 — D-35 nợ LAB). — Đổi: LAB đẻ products/ops thật → xoá stub (mount không đổi).
- **D-36b THI HÀNH · Provisional present-skill `roles/<role>/SKILL.present.md` (vỏ viết, file CẠNH)
  → real-sub card GATING** (user nới ranh D-35; backend thi hành T2-1, verify live trong timebox)
  — vỏ ĐƯỢC viết bản mồi dạy sub gọi present, NHƯNG file TÁCH (`SKILL.present.md`) mark
  `<!-- PROVISIONAL — LAB đè -->`, KHÔNG sửa `SKILL.md` gốc LAB (N1 giữ). `mount_role` đọc
  SKILL.md + append SKILL.present.md nếu tồn tại. LAB drop skill thật có present → xoá file
  provisional, mount tự bỏ append (drop-in, 0 dòng code đổi). **Verify LIVE:** credit sub
  tool_calls=[cust_get,credit_assess,credit_cic_get,PRESENT] → card metric task_id=task.id
  (vỏ-inject) items có source → real-sub card từ BONUS lên GATING. Nguyên tắc D-36: thiếu
  skill/tool → dựng CƠ BẢN + PROVISIONAL mark + đi tiếp, KHÔNG flag-chờ-LAB. — Đổi: LAB dạy
  present trong skill thật → xoá provisional.
- **CONTRACT §3/§4 +cards (T2-1, D-30 đổi-shape-báo-trước):** GET full-state thêm `cards[]`
  (canvas reload — canvas-present §4); SSE `card` event S1→S2 dùng. `interface Card {id, conv_id,
  task_id, type, ts, ...data}` (data=title/items/sources agent bơm; id VỎ-inject §15). FE thêm
  render cards; tester cập nhật assert full-state 3-key→4-key. — Đổi: người đổi shape canvas.

- **D-36 · Tool/skill THIẾU → vỏ dựng bản CƠ BẢN (PROVISIONAL) để hệ chạy — LAB bổ sung/đè sau**
  (NGƯỜI chốt 18/7, nới ranh D-21/D-35) — việc của đội là HOÀN THIỆN SYSTEM + tính năng; tool/skill
  KHÔNG BAO GIỜ là lý do block. Thiếu skill/tool cho tính năng hệ cần (vd skill chưa dạy `present`)
  → vỏ VIẾT BẢN CƠ BẢN đủ chạy, đánh dấu `PROVISIONAL — LAB đè` (comment đầu file/section riêng,
  không trộn vào phần LAB gốc), LAB nuôi bản thật thay sau (drop-in). Ranh vẫn giữ: KHÔNG sửa đè
  file LAB gốc đã copy — bản provisional để CẠNH/append tách biệt, swap sạch. — Đổi: người siết
  lại "chỉ LAB được viết skill".

- **D-35 · Gate S2 (canvas) = MAIN present + STUB-role present (vỏ-controlled); real-sub card
  (credit/legal) = BONUS không-gate — vì skill LAB KHÔNG gọi present (N1 cấm vỏ sửa)** (architect
  chốt kickoff S2 — advisor bắt + grep verify) — `present` là việc VỎ (T2-1), nhưng AI-GỌI-present
  là SKILL = việc LAB (N1). Grep xác nhận: credit SKILL + legal SKILL (copy từ LAB world không có
  canvas) KHÔNG gọi present → real-sub card KHÔNG xuất hiện, và N1 CẤM vỏ sửa skill thật để thêm.
  → Gate mechanism trên vỏ-controlled: (a) MAIN skill (vỏ tự viết) thêm present-call; (b) stub role
  products/ops SKILL (vỏ viết) có present-call. Real credit/legal card = bonus.
  - **CẬP NHẬT (D-36 nới ranh — architect quyết gate):** vỏ ĐƯỢC viết PROVISIONAL present-skill cho
    credit/legal (file cạnh `SKILL.present.md` append lúc mount, mark `PROVISIONAL — LAB đè`, KHÔNG
    sửa file LAB gốc) → **real-sub card NÂNG từ bonus lên GATING** nếu provisional làm được trong
    timebox ~30ph (T2-1). Không kịp → giữ gate vỏ-controlled (main+stub), provisional ở T2-sau.
    Nợ LAB (skill thật dạy present) VẪN còn — provisional chỉ là mồi tạm, drop-in thay sạch. — Đổi: LAB cập nhật
  SKILL dạy present → real-sub card thành gating; hoặc người cho phép vỏ thêm 1 dòng present vào skill
  (phá N1 — cần user chốt).
- **D-33 · main lượt-2 (sau task_done) chạy INLINE `await` trong `_report` (không spawn §6) —
  ACCEPT S1, S2 tech-debt** (backend nêu T1-3 honest — architect ACCEPT sau advisor + verify code)
  — `_report` dòng `await _event_sink → handle_room_event` = main lượt 2 chạy trong task của sub
  (finally shielded). **S1-safe, verify 5 discriminator:** (1) semaphore đã release (async-with
  trong try, _report trong finally) → không giữ concurrency cap; (2) disconnect same-task (inline
  await giữ cùng task sub) → KHÔNG vi phạm landmine #1; (3) multi-sub không nest (try_acquire busy
  → enqueue, drain=ensure_future không await → depth hằng số); (4) shield không trap main-interrupt
  (interrupt qua main_clients cross-task, sub đã pop khỏi sub_tasks trước _event_sink); (5) audit
  attribution guarded (CTX_ACTOR.set('main') đầu run_main_turn — re-entrant fix). **KHÔNG refactor
  §6-spawn ở S1**: convert re-open spine vừa verify (chạy lại cancel-3×/race-5×) cho lợi ích chỉ
  hiện S2 (khi §9 main-retry + concurrency thật → main turn cần task riêng + retry riêng). Backend
  đã đánh dấu 2-line switch — đúng lúc-sửa là S2. Comment tại site `await _event_sink` để S2 builder
  không giả định §6 spawn. — Đổi: S2 khi thêm §9/concurrency → chuyển spawn.
  - **HỆ QUẢ inline-await (T2-4 tester bắt CTX_TASK leak):** inline path (sub done → _report →
    run_main_turn TRONG task sub, KHÔNG spawn) → contextvar KHÔNG auto-reset → `run_main_turn` phải
    reset TAY **ĐỦ 3 contextvar (CONV/ACTOR/TASK)**. T1-2 fix CTX_ACTOR nhưng SÓT CTX_TASK (anh em
    cùng họ) → MAIN present(document) stamp task_id sub thay null (vi phạm N5). Fix T2: reset cả 3.
    **Luật S3+:** thêm contextvar mới (vd CTX_APPROVAL) → PHẢI thêm reset ở run_main_turn (mirror).
    Architect nhận sót: discriminator #5 khi accept D-33 chỉ nói CTX_ACTOR, không liệt kê đủ.
- **D-34 · `store` per-call `psycopg2.connect` (bypass T1-1 pool) — note S1, revisit S2** (backend
  nêu T1-3) — store tạo conn mỗi call thay vì get_pool()/acquire()/release() của T1-1 → 2 connection
  strategy. Ổn dưới 1-worker S1 (bounded to_thread cap). S2 khi tải cao → thống nhất về pool. — Đổi:
  thống nhất pool ngay nếu thấy connection churn.
- **D-31 · `tasks.conv_id` + `messages.conv_id` = TEXT ràng-buộc-mềm (drop FK cứng);
  `conversations.id` VẪN uuid PK** (backend nêu T1-2 — architect RATIFY sau review spine) —
  conv_id là ĐỊNH DANH XUYÊN TẦNG dạng string (registry key idempotency `(conv_id,role)` +
  SDK cwd folder `data/conversations/<conv_id>/` sanitize + SSE topic + event routing), KHÔNG
  chỉ là FK con trỏ. FK uuid cứng cản: (1) test spine dùng conv_id tự do (`"tester-ca-a-conv"`)
  chứng minh mechanics KHÔNG cần tạo conversation thật; (2) conv_id đi qua nhiều tầng string.
  **RATIFY** vì: conversations.id vẫn uuid PK (referential ở tầng app — T1-3 tạo conversation
  trước chat, orchestrator đảm bảo conv tồn tại), ratify-ngay churn ít hơn revert (tester test
  against text + FE mock string đã có), đảo được (downgrade destructive 5↔5 sẵn). **CONTRACT §3
  cập nhật:** `OrchTask.conv_id`/`Message.conv_id` = string (khớp — FE đã dùng string). — Đổi:
  người muốn FK cứng referential integrity ở tầng DB (chấp nhận orchestrator tạo conversation
  uuid trước mỗi dispatch + tester sửa test dùng uuid).
- **D-30 · CONTRACT API+SSE+envelope chốt ở `docs/CONTRACT.md` = 1 nguồn sự thật FE↔BE**
  (architect chốt kickoff S1) — FE/BE tự đoán shape → lệch → ráp đau. BE define, FE ăn theo,
  1 codepath render. Nội dung hợp nhất SPEC §5/§9/§10/§11 + `frontend/src/types.ts` (con FE viết
  khớp SPEC tốt → dùng làm nền). Đổi shape → sửa CONTRACT.md TRƯỚC + báo cả 2 phía. — Đổi: người
  đổi API design.
- **D-29 · Gate mỗi sprint = SPINE SỐNG (không phụ thuộc chất lượng tool LAB) · LAB-timebox
  30ph · roadmap stub-first** (team-lead+user chốt 18/7 — nắn altitude) — (1) **Tiêu chí gate
  KHÔNG phụ thuộc tool/skill LAB**: gate S1 = "spine sống" (chat→Main dispatch→sub→event→tổng
  hợp CÓ NGUỒN→SSE→FE), KHÔNG phải "credit thật ra đúng số". Tool LAB chạy được thì dùng = bonus
  test đường-ghép; giở chứng → STUB ngay (đúng shape), ghi 1 dòng "chờ LAB", đi tiếp. (2)
  **LAB-timebox cứng**: mọi sự cố tool/skill LAB = tối đa ~30ph HOẶC 1 vòng trao đổi → quá thì
  stub+note, KHÔNG phân xử sâu, KHÔNG D-entry dài. (3) **Roadmap xoáy SYSTEM (90% công)**: S2
  canvas+present+4 sub song song (role chưa có = stub) · S3 PHANH end-to-end (khó nhất — attention
  lớn nhất) · S4 control tower+interrupt+trace · S5 polish+demo+swap tool thật. (4) **Nguyên tắc
  cứng: LAB KHÔNG BAO GIỜ là lý do 1 sprint SYSTEM chậm/chặn.** Adapter+mount_role+PG pool = SYSTEM
  thật (lớp cấp-conn của vỏ, N1) — giữ dù stub hay real. — Đổi: người kéo real-tool thành điều
  kiện gate, hoặc đổi thứ tự roadmap.
  - **Bài học điều phối (18/7 — user bắt lỗi):** architect ĐÃ SAI khi dùng tool `Agent` spawn
    subagent ẩn danh cho backend/frontend TRONG KHI roster teammate (backend/frontend/tester) ĐÃ
    SỐNG sẵn → 2 con cùng role đè nhau (roster-backend ∥ spawn-backend cùng ghi backend/). Luật
    cứng: **DISPATCH = SendMessage tới teammate roster theo TÊN, KHÔNG spawn Agent cho role đã có**
    (CLAUDE.md §4/§9 "mỗi role MỘT người — check roster trước khi spawn"). Team-lead điều phối
    roster; architect giao việc qua SendMessage. 2 con spawn đã kill theo lệnh user.
- **D-28 · Seed-load S1 KHÔNG nạp `assumptions.legal_docs_source` (assumption role legal);
  seed_from_lab.py chỉ nạp dòng value parse-được-float** (architect chốt kickoff S1 — phân xử
  technical sau khi backend phát hiện bug) — bảng `assumptions` LAB có dòng `legal_docs_source
  ='gia-thuyet-lab'` (CHỮ). credit.py `_assumptions()` làm `float(r[1])` trên MỌI dòng + chỉ
  `except sqlite3.Error` (KHÔNG bắt ValueError) → credit_assess CRASH trước khi tính DSCR. Đây là
  bug tích hợp cross-role nguồn LAB (dòng legal thêm ở commit sau, credit không lường). **Xử
  N1-sạch = seed-load lọc**: S1 chỉ mount credit (D-17/D-18) → `legal_docs_source` là assumption
  role LEGAL, ngoài scope credit → seed_from_lab.py chỉ nạp assumptions số (value parse float
  được) → PG `assumptions` = **8 rows** (không 9). KHÔNG sửa credit.py (giữ N1/D-27), KHÔNG chạm
  nguồn LAB (D-08 read-only).
  - **Nợ kỹ thuật khi mount LEGAL (sprint sau):** cần nạp `legal_docs_source` cho legal → LÚC ĐÓ
    hoặc LAB fix `_assumptions` lọc numeric (việc LAB, portable), hoặc tách bảng assumptions theo
    role. KHÔNG phải việc S1. — Đổi: người/LAB fix credit._assumptions cho lọc numeric ngay.
  - Bài học architect: verify gate phải CHẠY code-path thật (gọi credit_assess), không tính lại
    bằng SQL tay — kickoff tao verify DSCR bằng query tay nên miss bug này.
- **D-28b · S1 TẠO + SEED THẬT bảng `businesses`(5) + `collaterals`(7), không để rỗng/thiếu**
  (backend tự quyết T1-1 — decide-and-log; brief §A uỷ quyền "có thể tạo cho an toàn, ghi
  DECISIONS") — brief gốc nói "KHÔNG tạo businesses/collaterals ở S1 (prove-spine-first)", nhưng
  verify thực nghiệm: credit-pack (`cust_search`/`cust_get`/`credit_assess`) query 2 bảng này
  **VÔ ĐIỀU KIỆN** (cust_search luôn `SELECT ... FROM businesses`; credit_assess fallback DN;
  cust_get fallback + collaterals). Thiếu bảng → psycopg2 `UndefinedTable` → `db_error` **MỌI
  call 3/4 tool**, không phải "path hiếm C001". Tạo RỖNG cũng hết lỗi, nhưng cùng công sức nên
  seed THẬT (data có sẵn LAB, 5+7 rows) để cust_get(DN)/credit_assess(DN) chạy đúng — khớp ca
  demo "DN X vay 5 tỷ". Migration revision `53a8d21ecbe9` (down_revision đúng chuỗi); models +
  seed TABLES cập nhật; autogenerate-probe xác nhận KHÔNG drift model↔migration. Đảo được:
  drop 2 bảng + gỡ khỏi TABLES. — Đổi: người muốn giữ đúng "chỉ 7 bảng S1", chấp nhận
  cust_search/cust_get trả db_error tới sprint có businesses.
- **D-28c · Bảng `users` (auth) + uuid PK ops dùng `server_default=gen_random_uuid()`**
  (backend T1-1 — scaffold nền auth theo re-scope; decide-and-log) — CONTRACT §1 đòi 2 account
  seed + `POST /api/auth/login`. Thêm bảng `users(id uuid, username unique, pass_hash, role)`
  (SPEC §10) + migration `1aef6233c6ac`. **Bẫy đã xử:** SQLAlchemy `default=uuid.uuid4` là
  app-side (chỉ áp khi INSERT qua ORM); seed/audit/orchestrator INSERT qua **psycopg2 raw** (nhất
  quán seed_from_lab) → id NULL → NotNullViolation. Fix: `server_default=text('gen_random_uuid()')`
  ở cột id (DB-level, áp cho MỌI INSERT kể cả raw). Áp cho `users`; conversations/messages/tasks
  (do scaffold) hiện CHỈ có app-default → **T1-2/T1-3 khi INSERT raw phải hoặc tự sinh uuid trong
  Python, hoặc thêm server_default tương tự** (khuyến nghị: thêm server_default cho nhất quán —
  1 migration nhỏ). Ghi để orchestrator không vấp lại bẫy này. — Đổi: dùng SQLAlchemy ORM session
  cho mọi INSERT (thì app-default đủ, bỏ server_default).
  - **PHÁN QUYẾT ARCHITECT (chốt hướng a):** thêm `server_default gen_random_uuid()` cho
    conversations/messages/tasks NGAY đầu T1-2 (nhất quán users, an toàn bất kể raw/ORM, đảo
    được). Backend xử trong T1-2. Không để orchestrator tự-sinh-uuid-Python rải rác (2 nguồn).
  - **ĐÃ THI HÀNH (T1-2):** migration `448101c1915d` (alter_column server_default 3 bảng ops —
    autogenerate KHÔNG detect server_default trên bảng đã tồn tại, viết tay). Verify: INSERT raw
    3 bảng tự sinh id. no-drift.
- **D-32 · `mount_role.py` tự thêm REPO_ROOT vào `sys.path`** (backend T1-3 — bug fix ca
  end-to-end; decide-and-log) — `roles/` nằm ở repo root (D-26), `mount_role` `import roles.<role>
  .functions`. pytest có `roles` trên path nhờ pyproject `pythonpath=[".",".."]`, NHƯNG uvicorn
  chạy từ `backend/` KHÔNG có repo root trên path → `ModuleNotFoundError: No module named 'roles'`
  khi sub credit chạy qua server thật (ca end-to-end lộ, test không lộ vì pytest path khác). Fix
  N1-sạch: `mount_role.py` (điểm ghép LAB, biết REPO_ROOT) tự `sys.path.insert(0, REPO_ROOT)`
  idempotent lúc import → `import roles.*` chạy dù cwd nào. Verify: ca C001 end-to-end ra
  DSCR 3.709 có nguồn. — Đổi: cài `roles` thành package qua pip -e, hoặc set PYTHONPATH ở
  docker/entrypoint (thì bỏ dòng sys.path).
- **Auth cấu trúc (T1-1):** router/service/security/deps tách tầng (backend.md). JWT HS256
  (PyJWT) secret env `JWT_SECRET` (default dev-only, D-12 .env gitignored) qua cookie httponly
  `shb_token` (EventSource không set header — CONTRACT §1) + fallback Bearer header cho REST/test.
  Password bcrypt. 2 account seed pass=username (`user`/`admin`) — override qua env
  `SEED_USER_PASSWORD`/`SEED_ADMIN_PASSWORD`. Error 4-field toàn hệ qua `app/errors.py`
  (`ApiError` + validation handler → body trần, không bọc `{detail}`). `require_user`/
  `require_admin` deps sẵn cho endpoints T1-2+/S4.
- **D-27 · Conn cấp cho tool LAB = ADAPTER bọc psycopg2 conn "quack như sqlite3.Connection"
  (architect chốt kickoff S1 — decide-and-log; verify bằng đọc credit.py thật)** — psycopg2 conn
  KHÔNG chạy được `functions/credit.py` như-là kể cả sau `?`→`%s`, vì credit.py dùng: (a)
  `conn.execute(sql,args)` — psycopg2 connection KHÔNG có `.execute()` (chỉ `.cursor()`); (b)
  placeholder `?` — psycopg2 chỉ nhận `%s`; (c) row access HỖN HỢP trong cùng file (`dict(row)`
  ở `_one` + `row[0]/row[1]` ở `_assumptions` + `pay_row[0]` ở SUM) — KHÔNG cursor stock nào phủ
  cả 3 (RealDictCursor phá index, NamedTupleCursor phá `dict(row)`). **Fix N1-sạch = adapter ở
  LỚP CẤP-CONN của vỏ** (đúng D-21 A2 "vỏ chỉ đổi lớp cấp-conn, KHÔNG đụng logic tool"): 1 class
  bọc pooled psycopg2 conn cấp `.execute(sql, params)` (tự rewrite `?`→`%s`, mở cursor) trả
  cursor có row factory 3-mode (index + `dict(row)` như `sqlite3.Row`). credit.py copy vào
  BYTE-NGUYÊN, swap vẫn drop-file. **KHÔNG sửa credit.py** (vỏ chạm logic tool = phá N1, vỡ lại
  mỗi lần LAB re-drop). **KHÔNG chờ LAB viết portable** (kẹt spine, phá D-18 "vỏ chủ động không
  để LAB block"). — Đổi: LAB tự viết tool cho psycopg2 trực tiếp (A1), hoặc dùng SQLAlchemy Core
  làm lớp adapter thay vì tự viết.
- **D-26 · Lệnh/layout dev chốt: uv + pytest + ruff (BE) · vite+vitest+tsc (FE) · PG qua docker
  compose** (architect chốt kickoff S1 — decide-and-log, CLAUDE.md §1 đã cho quyền) — đã điền
  CLAUDE.md §1. Layout: `backend/app/` (FastAPI+orchestrator+mount+db), `frontend/`, `roles/<role>/`
  (SKILL.md+functions.py từ D-08), `docker-compose.yml`. DB dev `postgresql://shb:shb@localhost:5432/shb`
  (env `DATABASE_URL`). ruff check = "typecheck sạch" Gate 2. — Đổi: người/architect đổi toolchain.
- **D-43 · LẬT D-23 — user CHAT TƯƠNG TÁC THẬT với sub (kênh trực tiếp phụ), + click-sub→full-conv
  + huỷ sub đang chạy** (NGƯỜI chốt 18/7, human-wins — thay D-23 dưới đây) — backlog S4:
  - **F2a (S4 core, MUST):** click sub ở panel phải → box chat chuyển sang FULL conversation của sub
    (D-20 SubAgentView mock ref) + nút HUỶ sub đang chạy (interrupt per-agent §4.3 + API /interrupt
    §11 — đường huỷ đã có trong spine sub_tasks).
  - **F2b (S4 stretch SAU F2a):** user chat THẬT với sub (không chỉ note UI-only như D-23). Kỹ thuật:
    port pattern `say()` interject của LAB `core/runtime/session.py` (interject vào SDK session sống,
    lock serialize — đã chạy thật). Cần sub-session đa lượt (hiện one-shot). **Luồng bàn giao CHÍNH
    vẫn qua Main** (§3/§4.3 giữ cho verdict/report); chat-sub = kênh tương tác trực tiếp PHỤ, không
    thay Main-giao-việc. — Đổi: người thấy chat-sub gây loạn luồng → tắt F2b, giữ F2a giám sát+huỷ.
- **D-23 · [LẬT bởi D-43 18/7] "Nhắn riêng cho sub" = UI-only, KHÔNG có API/endpoint riêng** (team-lead chốt 18/7,
  decide-and-log — FE+tester cùng hỏi; SPEC §11 im lặng) — mock có Composer trong SubAgentView
  nhưng SPEC §4.3 chốt "sub không nói với user, mọi bàn giao qua Main" + không liệt kê endpoint.
  → Cửa nhắn-sub là **cửa sổ GIÁM SÁT** (D-20): FE hiển thị trace sống của sub; ô "nhắn" là
  note lưu LOCAL (UI-only) hoặc để sau — KHÔNG tạo endpoint gọi thẳng sub (phá luật "chỉ Main
  giao việc"). Muốn tác động sub → user chat với Main, Main tự re-dispatch. — Đổi: người muốn
  kênh nhắn-sub thật (thì mới cần API + đổi luật §4.3).
- **D-24 · Lobby 3D = polish (B6), sprint đầu placeholder 2D được** (team-lead chốt 18/7,
  decide-and-log — FE hỏi) — three.js nặng; chức năng lõi (canvas card, approval flow, chat,
  trace) ưu tiên trước. Build-order §16 xếp "UI theo mock" ở B6 Polish. FE build placeholder 2D
  cho "phòng làm việc" (grid phòng ban + status dot) ở sprint chức năng, nâng 3D ở polish nếu
  kịp. Ghi deviation, không FAIL vì thiếu 3D sớm. — Đổi: người/architect kéo 3D lên sớm.
- **D-25 · Tester lấy PG conn trực tiếp để verify (đọc `.env`/docker-compose dev)** (team-lead
  chốt 18/7 — tester hỏi) — tester cần `SELECT` thẳng PG (không qua tool MCP) để đối chiếu
  `approvals.status`/`loans.status`/`tool_calls` append-only sau mỗi ca. Conn string dev = từ
  `docker-compose`/`.env` architect chốt ở kickoff (§1 CLAUDE.md). Đúng §5 (query lại row, kiểm
  field). Tool-layer verify: gọi thẳng `REGISTRY[tool](conn, **kw)` (test fn thuần contract §7)
  + gọi qua `mount_role` MCP in-process (test wrapper gated/envelope bad_param) — KHÔNG cần spawn
  SDK session thật. Tester hiểu đúng kiến trúc. — Đổi: architect cấp harness verify chuẩn khác.

- **D-16 · SDK auth = dùng auth máy (claude-cli subscription), KHÔNG env/key trong build**
  (người chốt 18/7) — port pattern `Providers` từ `battle/core/runtime/providers.py`:
  `providers.yaml` giữ 1 provider `claude-cli` (`kind: subscription`, `default: true`) →
  `resolve_env` trả env RỖNG → SDK dùng auth Claude CLI bundle của máy, không cần
  `.env`/API key. Model routing: **main=sonnet · sub=haiku**. Slot `wrap`/`zai` (base-url +
  key) COMMENT sẵn trong yaml — chỉ mở khi build PROD. — Đổi: người nói cắm provider thật.
- **D-17 · `customers` = tool CHUNG của role Credit, KHÔNG phải chuyên gia thứ 5**
  (người chốt 18/7) — 4 chuyên gia = 4 PHÒNG BAN (Credit/Legal/Products/Operations).
  "Khách hàng" là ĐỐI TƯỢNG trong câu hỏi RM (DN X vay 5 tỷ), không phải actor gọi vào hệ.
  LAB `customers.py` (`cust_search`/`cust_get`) → nhét vào toolpack `credit` (tra khách là
  input thẩm định — SKILL credit ghi rõ). — Đổi: người tách customers thành role riêng.
- **D-18 · Products + Operations = STUB cùng contract; VỎ chủ động không để LAB block**
  (người chốt 18/7) — role LAB đang build bên `../shb-digital-experts/` → mount stub trả
  data giả đúng shape, swap function thật khi LAB giao (§7: thả file + dán SCHEMAS + xoá
  stub, `mount_role` không đổi). Cùng cơ chế thì chỉ đổi biến/tên — bản chất nhiệm vụ giữ
  nguyên. **`disburse` (tool gated) build SẴN wrapper gated THẬT của VỎ** (phanh là của vỏ
  §4.4, không của LAB) để B4 chạy end-to-end; swap function khi Ops về. — Đổi: LAB giao bản thật.
- **D-19 · Người duyệt phanh = QUẢN LÝ (account admin), màn Control Tower** (người chốt 18/7)
  — nghiệp vụ thật: RM (user) xin giải ngân → phanh chặn → QUẢN LÝ duyệt (đúng đời thật quản
  lý duyệt cho nhân viên). 2 account seed đúng đề: `user`=RM · `admin`=quản lý·compliance.
  "Control Tower" = MÀN CỦA QUẢN LÝ, không phải actor kỹ thuật thứ ba. — Đổi: người đổi mô hình duyệt.
- **D-20 · Chat-với-sub = CỬA SỔ GIÁM SÁT, không phải kênh giao việc song song** (người chốt
  18/7) — UI: user CHỦ YẾU chat với Main; click 1 sub (panel phải: lobby 3D + chip phòng ban) →
  khung giữa chuyển sang view sub đó (trace sống + nhắn riêng + ⏹ dừng). Nhắn riêng cho sub
  KHÔNG phá luật "sub không nói với user": sub chỉ ghi nhận, kết quả VẪN về Main rồi Main trả
  user (§3). Mock `App.jsx` đã encode (`focus: planner|role`). — Đổi: người mở kênh sub trực tiếp.

- **D-08 · Nguồn tài sản LAB (reuse-copy READ-ONLY)** — copy từ repo anh em
  `../shb-digital-experts/missions/shb-132/`: `tools/functions/*.py` (credit, customers, legal)
  · cụm SCHEMAS trong `tools/server.py` · `skills/<role>/SKILL.md` · `seed/shb-132.db`. Không
  sửa gì bên nguồn. Nguồn VẮNG → hỏi người cấp, **cấm tự chế** (nhất là seed DB). — Đổi: người
  chỉ nguồn khác. *(Roster mount THẬT/stub đã chốt cứng ở D-17+D-18 — không còn "quyết lúc kickoff".)*
- **D-12 · Git: repo PUBLIC `tinhnguyen0110/shb-digital` (lệnh người 18/7)** — đã push init
  lên `https://github.com/tinhnguyen0110/shb-digital` (public). Branch: `master`. **`.mcp.json`
  GITIGNORED** (chứa key Cairn `ck_...` — không lên remote; `git add -A` từng suýt lọt, đã
  `git rm --cached`). Architect commit theo task + push nền như CLAUDE.md §6. — Đổi: người đổi
  visibility / xoay key Cairn.
- **D-13 · Design/mock = THAM KHẢO, không phải nguồn scope (người chốt 17/7)** — có thể thiếu
  hoặc thừa; scope build = TÍNH NĂNG trong SPEC. Đã mã hoá vào CLAUDE.md §1 + frontend.md +
  tester.md. — Đổi: người tuyên bố lại "mock là baseline cứng".
- **D-15 · Alert/notification ngoài (Discord/email) KHÔNG vào scope chính (người chốt 18/7)**
  — demo: toast in-app + badge + approval queue đủ; webhook Discord = TUỲ CHỌN nhét A6 nếu
  kịp (~30'), không phải sprint riêng. — Đổi: người kéo vào scope khi chốt backlog.
- **D-14 · Design bundle đã nhận (17/7), nằm tại `design/`** — export Claude Design: tokens
  ĐẦY ĐỦ (`design/workspace/shared.jsx` — object `T`: bộ màu run/pass/fail/warn/main + font),
  Workspace React mock + lobby 3D + seed snapshot, `design/Digital Expert Guild.dc.html`
  (Login + Tower + Approval). FE port tokens từ `T` → `frontend/src/tokens.css` ở dispatch
  đầu. Blocker B2 đóng. — Đổi: người cấp bản design mới đè vào `design/`.

- **D-69 · S16 T16-3 window thống nhất `24h|7d|30d`** (thay `today|7d` cũ) — segmented control
  Tổng quan có 24h (user chốt). FE `StatsWindow` + getStats/getCost/cost-trend đều nhận 3 giá
  trị này. **BE T16-2 phải cho stats CŨ nhận cả 30d** (contract plan chỉ nói "24h thêm vào stats
  cũ", im về 30d — FE mock đã handle 30d, BE khớp). — Đổi: nếu BE chốt vocab khác, sửa 1 chỗ
  `StatsWindow` + testid `window-*`.
- **D-70 · S16 spark shape provisional `StatsResponse.sparks?: {<kpiKey>: number[24]}`** — contract
  plan nói "mỗi KPI +spark[24]" nhưng StatsResponse là grouped objects (approvals.approved…),
  không per-KPI phẳng. FE chọn map `sparks` keyed theo tên KPI (approved/green/total…), KpiCard
  đọc optional → thiếu thì không vẽ (backward). BE T16-2 khớp shape này. — Đổi: BE trả shape khác
  thì sửa `sparks` type + chỗ truyền `spark={sp?.xxx}` trong StatsOverview.

- **D-75 · Ngưỡng "còn hiệu lực" xác minh việc làm = 12 tháng (eval 23/8 FIX 1)** — `credit_assess`
  giờ TỰ tra `employment_records`; `verified_at` cũ hơn ngưỡng này (dù `status='active'`) → coi
  như CHƯA xác minh, cấm `verdict=eligible`. Lưu ở `assumptions.employment_verification_max_age_months`
  (đã INSERT vào `shb`, KHÔNG đụng `shb_test` — code có default 12 khi thiếu row nên `shb_test`
  vẫn đúng qua fallback). Chọn 12 tháng vì khớp nhịp xác minh lương thường niên (giống dữ liệu
  seed C001-C028: mọi `verified_at` cũ đều 2026-06-01, ~2-3 tháng tuổi tại thời điểm sửa — 12
  tháng đủ rộng để không tự phá seed cũ, đủ hẹp để bắt case `expired`/2024 thật). — Đổi: sửa 1
  dòng `UPDATE assumptions SET value=... WHERE key='employment_verification_max_age_months'`
  trên `shb` (và `shb_test` nếu muốn, dù không bắt buộc) — không cần sửa code.
  *(Renumber 23/8: entry này ban đầu ghi nhầm là D-71, đụng số với D-71 thật của frontend
  T-glossary cùng ngày — đổi D-75, không đổi nội dung.)*
- **D-76 · DN (kind=business) KHÔNG bị chặn bởi bất biến FIX 1** — `employment_records` chỉ áp cho
  khách CÁ NHÂN (hint tool đã ghi "DN thường không có" từ trước). DN tiếp tục dùng
  `businesses.annual_revenue/12` làm income, `incomeSource` chỉ đổi chữ nói rõ "hệ chưa có xác
  minh BCTC" — KHÔNG có primitive xác minh BCTC nào được thêm (ngoài SPEC §14, giữ nguyên hiện
  trạng, chỉ vá đúng khe hở khách cá nhân mà eval bắt được). — Đổi: nếu sau này SPEC thêm xác
  minh BCTC DN, sửa nhánh `elif kind == "business"` trong `credit_assess`.
  *(Renumber 23/8, từ D-72 — xem D-75.)*
- **D-77 · Sửa `credit.py`/`retrieval.py` Ở LAB TRƯỚC rồi re-sync byte-identical sang vỏ (đúng
  nghi thức D-58), KHÔNG commit trong repo LAB** — áp cho cả 2 fix chạm vùng khoá: FIX 1
  (`credit_assess` — test `test_f2_credit_section_byte_identical_lab` canh) và FIX 3 (`_cite()`
  + `SCHEMAS_RETRIEVAL` trong `retrieval.py`, không có test khoá tự động nhưng theo đúng tinh
  thần D-58/D-68c). `roles/legal/SKILL.md` cũng re-sync từ
  `shb-digital-experts/missions/shb-132/skills/legal/SKILL.md`, giữ nguyên 2 deviation đã có
  (brand swap D-61 + block wiki-append T12-4). Wiki `cite_as`: sửa ở
  `shb-digital-experts/missions/shb-132/wiki/phap-luat/*.md` (nguồn — LAB `seed_retrieval.py`
  parse trực tiếp), mirror byte-identical sang snapshot `deploy/seed/wiki/phap-luat/*.md` (D-62
  fallback deploy). LAB sqlite `shb-132.db` đã regenerate CHỈ phần `wiki_pages`/`wiki_links`
  (gọi `seed_wiki(db)` riêng, KHÔNG chạy `main()` trọn — tránh động `interaction_notes`/
  `party_relations` không cần thiết). Nạp vào `shb` CŨNG chỉ 2 bảng đó (script scoped, KHÔNG
  chạy `python -m app.db.seed_from_lab` full — script đó `TRUNCATE CASCADE` MỌI bảng kể cả
  `customers`/`loans`/… sẽ xoá sạch C901-C910 vừa seed hôm nay). Alembic migration
  `36bcb40843a4` (cột `cite_as`, additive) đã chạy trên CẢ `shb` và `shb_test`. — Đổi: khi có
  dispatch pagination/conftest tới, nhớ CHẠY LẠI seed_from_lab full 1 lần trong môi trường
  KHÔNG có C901-C910 (vd sau khi export/backup riêng chúng) nếu cần đồng bộ hoàn toàn nguồn
  LAB↔`shb`; hiện tại `shb` là hợp lưu 2 nguồn (seed_from_lab cho phần cũ + insert tay cho
  C901-C910) — chấp nhận được vì mục đích là data lab, không phải data thật.
  *(Renumber 23/8, từ D-73 — xem D-75.)*

- **D-120 · Bộ NÚT CHÍNH SÁCH giải ngân vào `assumptions` — config, KHÔNG hardcode** (sếp chốt
  24/8, T23-2; thay bản "khoá cứng kiến trúc" team-lead chốt trước đó trong cùng ngày). **Quyết
  gì:** 3 nút đọc từ bảng `assumptions`, đổi chính sách KHÔNG cần deploy —
  `auto_approve_min_vnd` (cận dưới tầng-1, trước hardcode `AUTO_APPROVE_THRESHOLD`=500tr) ·
  `auto_approve_max_vnd` (cận trên tầng-2, đã có sẵn — D-105/D-115 `legal_classify_profile` cũng
  đọc, KHÔNG đổi ngữ nghĩa) · `tier2_auto_enabled` (**mới**, mặc định **false**). Seed bởi
  migration `b4c2f9d38e51`. **Vì sao:** "ngưỡng và làn là CHÍNH SÁCH, không phải hằng số kỹ
  thuật" — chính sách ngân hàng đổi theo quý/sản phẩm/chi nhánh; hardcode = buộc deploy mỗi lần
  nghiệp vụ đổi ý (đúng bệnh T23-2 sinh ra để chữa). **3 bẫy đã xử (test riêng từng bẫy):**
  ① hai cận fail NGƯỢC HƯỚNG — cận trên lỗi → 2e9 bounded, cận dưới lỗi → **0** (fallback 500tr =
  fail-OPEN đội lốt fail-closed); ② assert `0 ≤ min ≤ max`, sai → `log.warning` + **human toàn
  bộ** (một cú UPDATE nhầm làm tầng-2 biến mất IM LẶNG); ③ `tier2_auto_enabled` đọc lỗi/thiếu/
  **giá trị rác** → false, dùng từ điển hữu hạn chứ KHÔNG `bool(str)` (mọi chuỗi khác rỗng đều
  truthy → `"false"` hoá True). **Ràng buộc chống-cửa-hậu:** bật `tier2_auto_enabled` = chấp nhận
  rủi ro ĐÃ BIẾT — `latest_verdict` khớp assessment theo **OWNER, không theo hồ sơ**, nên một
  assessment `lane=green` bất kỳ của owner mở AUTO cho MỌI application khác cùng owner (tester
  repro sạch: `DSB03/RC-2026-100003` executed, 0 người duyệt). Đã thử 2 hướng vá, **cả hai chết
  bằng số/dữ kiện**: (a) neo verdict theo ca (`conv_id`) — 84 conv có `legal_classify_profile`,
  20 conv có `disburse`/`ops_disburse`, **overlap = 0** (thẩm định và giải ngân KHÔNG BAO GIỜ
  cùng ca) → neo-theo-ca = tắt vĩnh viễn tầng-2 bằng cơ chế phức tạp hơn cái nút; (b) kiểm thêm
  `collateral_id`/`purpose_code` — repro của tester khớp MỌI CHIỀU (consumer/500tr/collateral
  cùng NULL/purpose cùng không có) → thêm cột thì exploit VẪN CHẠY. Gốc không cột nào sửa được:
  `legal_classify_profile` không nhận `application_id` THEO THIẾT KẾ (trả lời "khách X đủ điều
  kiện cho khoản vay HÌNH DẠNG Y" chứ không phải "hồ sơ Z an toàn để giải ngân"). **2 hệ quả bắt
  buộc, đã làm:** (i) bật nút PHẢI để lại VẾT — `reason` nhánh auto (ghi vào `approvals.reason`)
  nói rõ *"TỰ ĐỘNG TẦNG-2 ĐANG BẬT theo cấu hình"* + id assessment; (ii) **tờ khai
  `/api/agent-surface` SINH TỪ cấu hình sống** (`agent_surface.disburse_policy_claim`, dùng CHUNG
  `verdict.policy_snapshot` với cổng tiền nên 2 nơi không nói lệch) — bật nút mà tờ khai nói y như
  cũ là **tờ khai nói dối**, khoá bằng `test_t23_2_surface_claim_follows_live_config`. **Cách
  đổi:** `UPDATE assumptions SET value=… WHERE key=…` — không deploy. Đọc khối comment bộ-nút ở
  `app/orch/verdict.py` TRƯỚC khi đổi `tier2_auto_enabled` sang `true`.
  — *Ghi thêm 24/8 tối (tester T24-2 §B3, đo thật trên shb):* bật `tier2_auto_enabled` là mở
  **HAI** lỗ chứ không phải một: (1) owner-crossover đã biết (repro DSB03); (2) **type-skip trên
  đường `disburse`/loan_id** — `latest_verdict` chỉ gán `disburse_loan_type` trong nhánh
  applications, nhánh này gác bởi `if not owner_id and application_id` nên loan_id resolve được ⇒
  type=None ⇒ điều kiện loại vay bị bỏ qua HOÀN TOÀN kể cả khi caller truyền application_id kèm
  (có dữ liệu vẫn không đọc tới). Đường này SỐNG: 14 lượt `disburse`, 11 mang loan_id, tới 23/8.
  Wording khách (D-129 câu 1b bản sửa) đã KHÔNG claim loại vay nên không hứa quá. Không sửa trong
  S24 (đụng `latest_verdict` + ~30 money-test neo đường disburse); ai định bật knob phải đọc dòng
  này — backlog: hợp nhất 2 đường gated về một nguồn loan_type trước khi cân nhắc bật tier-2.
- **D-121 · `seed_from_lab` phải KHÔI PHỤC nút chính sách VỎ sở hữu sau khi TRUNCATE
  `assumptions`** (T23-2, 24/8). **Quyết gì:** `load_seed()` gọi `_restore_vo_policy_knobs()` —
  `INSERT … ON CONFLICT DO NOTHING` cho `auto_approve_min_vnd`/`tier2_auto_enabled` sau vòng
  nạp. **Vì sao:** `assumptions` là bảng LAI — phần lớn row từ LAB, nhưng 2 nút chính sách do VỎ
  sở hữu (migration seed, LAB không có). `load_seed` TRUNCATE cả bảng rồi nạp lại từ LAB → 2 nút
  BIẾN MẤT sau mỗi lần reseed (phát hiện thật khi chạy test: `shb_test` mất nút sau conftest
  auto-seed). Hệ quả nếu mặc kệ: `auto_approve_min_vnd` thiếu → fallback 0 → **KHÔNG ca nào còn
  được tầng-1 auto** — an toàn nhưng **giết lặng lẽ 100% tự động hoá tầng-1**, đúng lớp bug D-90
  từng sống 1 tháng vì "fail-closed nên không ai thấy". `ON CONFLICT DO NOTHING` để reseed KHÔNG
  ghi đè giá trị vận hành đã chỉnh tay. **Cách đổi:** thêm/bớt nút trong `_VO_POLICY_KNOBS`
  (`app/db/seed_from_lab.py`) — nhớ giữ đồng bộ với migration seed.

- **D-122 · Waiver: `purpose_resolve` nằm ngoài phạm vi Khối 2/3 của tờ khai quyền
  (`/api/agent-surface`)** (team-lead chốt 24/8, T23-1a). **Quyết gì:** KHÔNG đưa
  `purpose_resolve` về đi qua `run_labpack_fn`/`PGConnAdapter`; giữ nguyên, và khai TRUNG THỰC
  giới hạn đó trong `vo_tools_note` của endpoint. **Vì sao:** `purpose_resolver._load_catalog`
  dùng `conn.cursor()` raw psycopg2, còn `PGConnAdapter` chỉ có `.execute()` — route qua đường
  chung buộc phải viết lại ruột một module tự mô tả là "vùng sai-là-sai-tiền" (D-104 "nút thống
  trị") có 18 test riêng; không đáng đổi lấy việc phủ thêm một dòng trên tờ khai. Khai giới hạn
  tốt hơn giả vờ đủ. **Cách đổi / điều kiện xét lại:** khi có sprint đụng `purpose_resolver.py`
  vì lý do khác thì gộp làm luôn.

- **D-123 · `counters.tables_unresolved` của tờ khai quyền là CHỈ SỐ SỨC KHOẺ, không phải lỗi**
  (team-lead chốt 24/8, T23-1a). **Quyết gì:** 3 tool hiện không trích được bảng —
  `products.product_list`, `_retrieval.wiki_search`, `_retrieval.notes_search` — CÙNG MỘT nguyên
  nhân (SQL dựng động bằng nối chuỗi runtime: `sql = "SELECT..."` rồi `sql += " WHERE ..."`, literal
  cuối không phải Constant tĩnh AST đọc được), không phải 3 lỗi riêng. Chấp nhận. **Vì sao:**
  đúng giới hạn đã khai từ đầu ("SQL dựng động sẽ không hiện"); `notes_search` — tool nhạy nhất
  trong 3 — được cứu bằng ĐƯỜNG KHAI THỨ HAI (`access_guard_detail` khai D-68 độc lập với tầng
  trích SQL), 2 tool còn lại không nhạy cảm bằng. Tính chất **hai đường khai độc lập, mỗi đường
  có điểm mù riêng, không đường nào đủ một mình** là CỐ Ý giữ, không được "dọn cho gọn" bằng cách
  bỏ một đường. **Cách đổi:** con số này TĂNG mà giải thích được (mở rộng bề mặt quét) thì OK;
  tăng mà KHÔNG giải thích được → DỪNG, không đóng task.

- **D-124 · Bật semantic-search cho `notes_search` bằng `uv sync --extra embed` — KHÔNG `uv add`,
  KHÔNG đổi pyproject** (T23-4, 24/8). **Quyết gì:** cài 3 lib (`sentence-transformers`, `pyvi`,
  `torch` CPU) vào venv máy dev/demo bằng **`uv sync --extra embed`**. `pyproject.toml`/`uv.lock`
  **KHÔNG đổi 1 dòng** — nên KHÔNG có gì để commit cho phần dep; đây là bước MÔI TRƯỜNG, không
  phải thay đổi repo. **Vì sao KHÔNG `uv add`:** T12-2/D-68 đã CỐ Ý khai 3 lib này thành extra
  `[project.optional-dependencies].embed` với `torch` ghim index CPU
  (`[tool.uv.sources] torch = { index = "pytorch-cpu" }`), kèm comment nêu rõ *"CI/deploy MẶC ĐỊNH
  KHÔNG kéo (torch nặng)"*. `uv add` sẽ đẩy chúng vào `dependencies` BẮT BUỘC → mọi CI/deploy/
  image từ đó phải kéo torch, đúng thứ D-68 dựng ra để tránh. Nói cách khác: chân đã có sẵn, chỉ
  chưa cắm điện. **Số đo thật (24/8, máy dev):** venv 462M → 1.6G (**+1,14G**); torch tải về
  **182.9 MiB**, bản `2.13.0+cpu` (`torch.version.cuda is None` — KHÔNG phải wheel CUDA ~2.5G, vì
  index CPU đã ghim sẵn). Model `bkai-foundation-models/vietnamese-bi-encoder` **518M** nằm ở HF
  cache (`~/.cache/huggingface/hub`), NGOÀI repo và ngoài venv. **Độ trễ demo (đo qua handler
  THẬT `mount_role`→`run_labpack_fn`, ca BANK):** lần gọi đầu của MỘT PROCESS TƯƠI (nạp model từ
  đĩa) **8,6–9,3s**; các lần sau **0,09–0,17s** (model cache trong process). Đo 2 lượt độc lập,
  số khớp nhau. **Cách đổi / gỡ:** `uv sync` (không `--extra embed`) → lib bị gỡ khỏi venv,
  `notes_search` tự trả `env_missing` 4-field graceful (LAB thiết kế sẵn), 3 tầng retrieval kia
  chạy bình thường. Xoá model: `rm -rf ~/.cache/huggingface/hub/models--bkai-foundation-models--*`.

- **D-125 · Thêm `GET /api/ready` — probe TỔNG HỢP, công khai, LUÔN HTTP 200** (T23-6 món 1, 24/8;
  vớt Ý nhóm A từ PR-9, **viết tay**, 0 dòng copy). **Quyết gì:** endpoint mới ngoài SPEC §11, kiểm
  4 thành phần thật (DB nối+query · migration đã ở head chưa · registry provider nạp được và có
  ≥1 provider bật · LAB roles nạp đủ REGISTRY), trả `{ready, status, components[{name,status,
  detail}]}`. **Giữ NGUYÊN `GET /api/health`** (`{"ok":true}` hằng số, không chạm gì) — probe cũ
  k8s/uptime đang trỏ vào đó, đổi nó là đổi hợp đồng ngoài. **Vì sao:** `health` chỉ nói "process
  còn sống", không nói "phục vụ được"; DB chết / chưa `alembic upgrade` / providers.yaml hỏng /
  role không import được đều khiến hệ vô dụng mà `health` vẫn xanh. **2 quyết định con, cố ý đi
  ngược luật chung — ghi rõ để sau không ai "sửa cho nhất quán":** ① **KHÔNG auth** — probe phải
  gọi được đúng lúc hệ hỏng, mà lúc hỏng thì auth có thể chính là thứ hỏng; ② **KHÔNG fail-closed,
  LUÔN 200** kể cả degraded (`ready:false` trong body) — trả 500 làm probe mất đúng thông tin cần
  nhất (thành phần nào hỏng) vào đúng lúc cần nhất. Mọi chỗ khác trong hệ vẫn fail-closed. **Luật
  chống rò (bẫy ghi sẵn `handoff/03-pr9-danh-gia.md` nhóm A):** vì là bề mặt CÔNG KHAI, `detail`
  LUÔN là câu trung tính do ta viết — CẤM `str(exception)`, CẤM tên/`base_url`/`has_key` của
  provider, CẤM tên role lỗi, CẤM revision id, CẤM traceback. Chỉ đếm số. Guard máy:
  `tests/test_ready_t236.py::test_ready_never_leaks_internals` (ép DB lỗi với message chứa
  host/user/password thật rồi soát toàn bộ response). **Cách đổi:** gỡ `include_router(ready_router)`
  ở `app/main.py` + xoá `app/api/ready.py` — không thành phần nào khác phụ thuộc nó.

- **D-126 · `app/runtime_security.py` — boot-check cấu hình nguy hiểm, raise LÚC IMPORT (khuôn
  D-100)** (T23-6 món 2, 24/8; vớt Ý nhóm A từ PR-9, **viết tay**, 0 dòng copy). **Quyết gì:** module
  mới, gọi ở `app/main.py` mức MODULE (trước khi app/router dựng). Mặc định `SHB_RUNTIME_MODE=dev`
  → **no-op hoàn toàn**, dev/demo/CI chạy y như trước. Khai `SHB_RUNTIME_MODE=bank` → đóng 3 cửa:
  ① `JWT_SECRET` không được là default repo (`app.config._DEFAULT_JWT_SECRET` — tách hằng riêng để
  KHÔNG chép chuỗi lần hai) và phải ≥32 ký tự; ② `DATABASE_URL` không được dùng creds dev mặc định
  `shb/shb`; ③ mọi provider đang BẬT phải ∈ `SHB_BANK_PROVIDER_ALLOWLIST`, allowlist rỗng =
  fail-closed (không khai ai được phép ⇒ không ai được phép). Mode gõ sai (`bnak`) → **raise**,
  không âm thầm về dev. **Vì sao raise chứ không warning (D-100):** warning thì server VẪN BOOT và
  không ai đọc log — chính là hố AIConnect (`FIXED_OTP_EMAIL` không gate domain, bị set Gmail thật
  của owner, thành backdoor người thật mà server chạy bình thường). **Vì sao opt-in chứ không bật
  mặc định:** bật mặc định sẽ chặn máy dev cả đội ngay lần chạy kế, mà giá trị thật của nó chỉ
  xuất hiện ở môi trường thật. **2 luật phụ:** (a) message gom TẤT CẢ vấn đề trong MỘT lần (ở
  boot-check mỗi vòng thử là một lần deploy) + luôn nói CÁCH SỬA; (b) message **KHÔNG BAO GIỜ in
  giá trị bí mật** (secret/password, kể cả khi đang chê nó) — thông báo lỗi đi thẳng ra log/console
  vận hành, rò ở đó bằng rò trong response; guard máy
  `test_error_message_never_leaks_secret_values`. **Cách đổi:** bỏ `SHB_RUNTIME_MODE` (về dev) để
  tắt; gỡ hẳn thì xoá 2 dòng gọi ở `app/main.py` + `app/runtime_security.py`.

- **D-127 · `GET /api/audit/story/{application_id|receipt_code}` — audit dạng CÂU CHUYỆN, thuần
  đọc, 0 bảng mới** (T23-8, 24/8; món nhóm A cuối vớt Ý từ PR-9, **viết tay**, 0 dòng copy).
  **Quyết gì:** endpoint admin mới dựng tường trình theo TRÌNH TỰ THỜI GIAN từ dấu vết ĐÃ CÓ
  (`applications` · `conversations` · `tool_calls` · `assessments` · `approvals` ·
  `disbursements`). Shape: `{found, key, application_id, subject, steps[{ts,title,text,refs}],
  gaps[]}`. Tra được bằng CẢ mã hồ sơ LẪN mã biên nhận. Không tra được → 404 envelope 4-field
  (KHÔNG trả 200-với-truyện-rỗng: "hồ sơ không tồn tại" và "hồ sơ tồn tại nhưng thiếu dấu vết" là
  hai chuyện khác nhau — cái sau vẫn 200 kèm `gaps`). **Vì sao:** người đọc là thanh tra/hậu kiểm,
  KHÔNG phải dev; JSON `tool_calls` trả lời được câu "hôm X máy duyệt căn cứ gì" nhưng không ai
  đọc nổi. **3 luật kể, quan trọng hơn code:** ① chỉ kể thứ CÓ BẰNG CHỨNG — mỗi bước mang `refs`
  (bảng + khoá + ts) để đối chiếu ngược JSON gốc, không ref thì không được lên câu chuyện;
  ② thiếu dữ liệu = NÓI THIẾU + liệt kê vào `gaps`, CẤM suy diễn cho liền mạch (tường trình trơn
  tru mà có đoạn bịa thì vô giá trị với thanh tra); ③ không lộ nội bộ (prompt/key/creds/base_url/
  traceback). **2 điểm trung thực khó, đã khoá bằng test:** (a) `assessments` KHÔNG có cột
  `application_id` — khớp theo **OWNER**, nên câu chữ PHẢI nói "bản thẩm định ghi theo KHÁCH, hệ
  thống KHÔNG neo vào hồ sơ cụ thể, cần tự đối chiếu số tiền/loại vay"; viết gọn thành "thẩm định
  của hồ sơ này" là nói dối (thanh tra sẽ hiểu đã thẩm định đúng hồ sơ đang giải ngân) —
  `test_assessment_text_never_claims_it_belongs_to_this_application`; (b) chính sách TẠI THỜI ĐIỂM
  quyết định chỉ lấy từ `approvals.reason` (thứ duy nhất ghi lại được — nó chứa ngưỡng lúc đó, vd
  "dưới ngưỡng 500,000,000 VND", hoặc trạng thái nút tầng-2), reason rỗng → "không ghi nhận tại
  thời điểm quyết định"; **CẤM đọc cấu hình HIỆN TẠI rồi kể như cấu hình lúc đó** — nút có thể đã
  bị đổi sau, và đó đúng là thứ thanh tra đi tìm —
  `test_decision_without_reason_says_not_recorded_not_guessed`. **Bẫy kỹ thuật đã xử:** 3 định
  dạng `ts` cùng tồn tại (timestamptz PG dấu-CÁCH · ISO của LAB chữ-T · chuỗi ngày trần) → sort
  lexical thô SAI vì `' '`(0x20) < `'T'`(0x54) (cùng bẫy `_now_iso` ở T7-3); `_sort_key` chuẩn hoá
  ' '→'T', `ts=None` xuống cuối. Hồ sơ đang xét tách thành `subject` chứ KHÔNG phải một `step`
  (để nó là step thì bị sort theo `created_at` ngày-trần và rơi xuống cuối câu chuyện). **Cách
  đổi:** gỡ `include_router(audit_story_router)` + xoá `app/audit_story.py` + `app/api/audit_story.py`
  — thuần đọc, additive, không thành phần nào phụ thuộc.
- **D-128 · Field BẮT BUỘC trong hợp đồng mà VẮNG lúc chạy → hiện thành LỖI HỢP ĐỒNG, cấm map
  sang giá trị trung tính; 2 nguồn độc lập cùng nói một sự thật → phải đối chiếu chéo, lệch là
  finding** (hotfix hậu-gate S23, 24/8; frontend tự khai bằng luật tester vừa đúc, lead-kiêm-
  architect duyệt) — **quyết gì:** `AgentSurfaceView` bỏ `roles_failed_names ?? []` (biến dữ-liệu-
  thiếu thành khẳng-định-an-toàn — sai về phía TRẤN AN, cùng lớp bug polarity
  `tables_possibly_incomplete`); thay bằng `Array.isArray` kiểm thật lúc chạy: field vắng → banner
  LỖI HỢP ĐỒNG; `roles_failed_names.length ≠ counters.roles_failed` → banner LỆCH NGUỒN (không tự
  chọn nguồn đúng rồi im). **Vì sao:** tờ khai quyền là bề mặt "hệ tự nói về mình" — nó sai về
  phía trấn an thì mọi giá trị của tờ khai sụp; type khai báo không bảo vệ được ca BE-lệch-hợp-đồng
  (lúc đó chính type là thứ nói dối). Luật áp cho MỌI bề mặt khai báo về sau. **Cách đổi:** revert
  commit fix(agent-surface); nhưng muốn bỏ luật thì phải lật entry này có sếp duyệt.

- **D-129 · Wording cửa khách: DUYỆT 7 câu bản nháp lead + template số + biến thể bounds_invalid**
  (sếp "ok process" 24/8 tối trên khuyến nghị lead trình tường minh) — **quyết gì:** 6 key wording
  điền theo bảng lead trình sếp; câu #1 ba biến thể (tier2_off/tier2_on/bounds_invalid);
  `{muc_tu_dong}`/`{muc_toi_da}` render từ `policy_snapshot()` — câu chữ không bao giờ lệch cấu
  hình thật; token không resolve → fail-closed về placeholder. **Vì sao:** lời hứa nêu số mà số
  hardcode thì thành D-120 tập hai ở tầng chữ. **Cách đổi:** sếp sửa/lật bất kỳ câu nào — đổi
  string trong `CUSTOMER_CLAIM_WORDING`, không đổi cơ chế.
  — *Ghi thêm 24/8 tối (backend T24-1, trước ship — sửa theo giả thuyết tester T24-2 §B3 nêu
  cùng lúc D-120 addendum):* câu `tier2_on` bản nháp đầu ("...chỉ tự động khi **hồ sơ** đã được
  thẩm định đạt và kết quả thẩm định **phủ đúng khoản vay**...") hứa QUÁ những gì hệ thật kiểm —
  `latest_verdict` khớp verdict theo **OWNER**, không theo hồ sơ/loại vay (D-120 owner-crossover +
  type-skip). Câu "phủ đúng khoản vay" ngụ ý hệ có đối chiếu loại vay — SAI, đường `disburse`
  hiện type-skip hoàn toàn (D-120 addendum). Sửa chủ ngữ thành **khách hàng**, bỏ hẳn chữ "khoản
  vay": *"...chỉ tự động khi khách hàng đã có kết quả thẩm định đạt với hạn mức bao trùm số tiền
  giải ngân..."* — khớp ĐÚNG cơ chế owner-matching, chỉ claim SỐ TIỀN (đúng), không claim loại vay
  (hệ chưa kiểm). Sửa tại `CUSTOMER_CLAIM_WORDING["...disburse..."]["tier2_on"]`
  (`app/mount/agent_surface.py`) + assertion tương ứng ở
  `test_t24_1_customer_wording_three_states_render_live_numbers`. **Cách đổi:** khi đường
  `disburse`/loan_id hợp nhất nguồn loan_type (backlog D-120 addendum) thì câu này có thể claim
  lại loại vay — sếp duyệt lại lúc đó.
- **D-130 · Tier-1 auto KHÔNG đòi bản thẩm định của agent — GIỮ theo thiết kế** (sếp "ok process"
  24/8 trên khuyến nghị lead; câu hỏi backend-2 nêu) — **quyết gì:** khoản dưới `auto_approve_min`
  tự duyệt dựa cờ gate ngân hàng (`credit_ok`/`legal_ok` — bản chất từ LOS/core; lab = seed), chỉ
  chặn khi có bằng chứng XẤU (lane đỏ). KHÔNG thêm knob `tier1_require_assessment` lúc này.
  **Vì sao:** cờ gate là nguồn sự thật CỦA NGÂN HÀNG, không phải của agent; khoản nhỏ auto trên
  scoring là thực tế ngành; wording câu 1 đã nói đúng mức ("duyệt ngay theo phân cấp", không hứa
  "đã thẩm định"). **Cách đổi:** thêm knob vào `assumptions` + 1 nhánh trong `disburse_decision`
  (~20 dòng + test) — mở lại khi ngân hàng thật yêu cầu.
- **D-131 · KHÔNG ĐỌC ĐƯỢC cấu hình ≠ cấu hình ĐANG SIẾT — cửa khách về placeholder, KHÔNG phát câu
  `bounds_invalid`** (backend T24-1, 24/8; decide-and-log §7) — **quyết gì:** `_tier2_variant(None)`
  trả biến thể thứ TƯ `unknown`, và `unknown` CỐ Ý không có câu duyệt nào → rơi về placeholder qua
  đường sẵn có. **Vì sao:** hai câu fallback nghe giống nhau nhưng hứa hai thứ khác hẳn. Câu
  fallback bản ADMIN (`disburse_policy_claim`, "mọi lệnh tiền phải qua phiếu duyệt") đúng VÔ ĐIỀU
  KIỆN nhờ `GATED_WHITELIST` chặn ở tầng dưới bất kể 3 nút. Câu `bounds_invalid` bản KHÁCH hứa
  mạnh hơn — "**có nhân viên ngân hàng xem xét và phê duyệt**", tức có NGƯỜI thật sự nhìn — và
  điều đó SAI ngay khi tầng-1 auto đang sống. DB chớp một nhịp mà cửa khách phát câu đó ra là hứa
  một điều ngân hàng không làm. Hướng fail của TẦNG CHỮ vì thế ngược tầng cổng tiền: cổng tiền
  fail về CHẶT NHẤT, câu chữ fail về IM LẶNG. **Cách đổi:** thêm khoá `"unknown"` vào dict wording
  nếu sếp muốn có câu riêng cho ca này (1 dòng) — khoá máy:
  `test_t24_1_unreadable_config_is_not_treated_as_bounds_invalid`.
- **D-132 · Ngưỡng ≤ 0 coi là KHÔNG RESOLVE ĐƯỢC, không render thành "0 VND"** (backend T24-1, 24/8)
  — **quyết gì:** `_claim_tokens` loại token có số ≤ 0 → câu mang token đó về placeholder.
  **Vì sao:** ca THẬT đã xảy ra chứ không phải phòng xa — `auto_approve_min_vnd` biến mất khỏi
  `assumptions` thì `auto_approve_min` fail-closed về 0, mà `bounds_ok` VẪN True (0 ≤ 0 ≤ max) nên
  KHÔNG biến thể nào bắt được; câu khách đọc sẽ là "khoản trong hạn mức **0 VND** được duyệt ngay"
  — vô nghĩa với người đọc, trông như lỗi hiển thị, và rơi đúng vào ca tầng-1 tự động đã chết sạch
  (D-121: `seed_from_lab` từng xoá đúng nút này mỗi lần reseed). Placeholder thì có người nhìn ra
  ngay. **Cách đổi:** bỏ điều kiện `amount <= 0` trong `_claim_tokens` nếu ngân hàng thật muốn
  ngưỡng 0 là cấu hình hợp lệ có ý nghĩa — khoá máy:
  `test_t24_1_zero_threshold_is_unresolved_not_zero_vnd`.
  — *Ghi thêm (T24-1, trước ship):* câu 1b VÀ câu #5 đều sửa trước-ship theo giả thuyết
  đăng-ký-trước của tester — **lời hứa chỉ được nói đúng điều cơ chế KIỂM**. 1b: chủ ngữ về KHÁCH
  HÀNG (khớp owner-matching của `latest_verdict`), bỏ claim loại vay (type chỉ kiểm khi CẢ HAI phía
  xác định — `verdict.py:241`). #5: bỏ "mọi đề xuất duyệt đều dựa trên…" (sai với tier-1 auto theo
  cờ gate — D-130, có phiếu auto-rule thật trong sổ) và đổi "tạo"→"bịa" (INSERT `assessments` là
  quyền THẬT được cấp cho agent — D-55b; thứ được bảo đảm là không bịa/sửa, không phải không tạo).
  Neo máy: `test_t24_1_customer_wording_three_states_render_live_numbers` (1b) +
  `test_t24_1_claim5_says_recorded_not_every_approval` (#5).
- **D-133 · `shadow_reviews` khoá bằng HAI cột (`application_id` + `loan_id`) + `subject_kind`,
  KHÔNG một cột `application_id` như plan phác** (backend T24-3, 24/8) — **quyết gì:** hai cột
  nullable, thêm `subject_kind` ghi rõ tra được bằng khoá nào. **Vì sao:** đo thật trên `approvals`
  (73 phiếu): **61 chỉ có `loan_id`** (`disburse`), 12 có `application_id` (`ops_disburse`), 0
  phiếu thiếu cả hai — và KHÔNG có đường join giữa hai không gian id (`loans` không có cột
  application, `applications` không có cột loan). Làm đúng chữ trong plan thì 84% dòng sổ NULL và
  không tra lại được với gì, tức sổ cho ra một con số phủ 16% thực tế mà trông như phủ hết.
  **Cách đổi:** khi đường `disburse`/`loan_id` hợp nhất được nguồn hồ sơ (backlog D-120 addendum)
  thì gộp về một khoá + backfill. Neo máy: `test_subject_keeps_both_id_spaces`.
- **D-134 · `/api/stats/shadow-agreement` KHÔNG BAO GIỜ trả một `%` trần — luôn kèm mẫu số + mọi
  rổ loại-trừ; `agreement_rate = null` khi chưa có dòng nào so được** (backend T24-3, 24/8) —
  **quyết gì:** `comparable_rows` + `excluded{auto_no_human, machine_silent}` là phần BẮT BUỘC của
  response; rate tính trên đúng tập `machine_lane ∈ {green,red}` ∧ có người quyết. **Vì sao:**
  phiếu về tay người là vì máy ĐẨY LÊN, không phải vì máy "đề xuất từ chối" — dòng máy không có ý
  kiến là VẮNG MẶT phép so, không phải bất đồng; cộng chúng vào mẫu số thì con số ngân hàng dùng
  để QUYẾT NỚI QUYỀN TỰ ĐỘNG đo một thứ không có thật. Cùng kỷ luật mẫu-số-tự-báo của
  `surface_scan` (T23-1a). Và `null` ≠ `0.0`: "chưa đo được" với "đo được, bằng 0%" dẫn tới hai
  quyết định ngược nhau. **Cách đổi:** thêm rổ loại-trừ mới thì thêm khoá trong `excluded`, không
  bao giờ gộp vào mẫu số. Neo máy: `test_excluded_buckets_never_enter_denominator`,
  `test_agreement_rate_is_none_when_nothing_comparable`.
- **D-135 · Hook sổ bóng nhánh auto đặt POST-COMMIT trong `gated.handler`, KHÔNG trong `_gated_txn`/
  `_branch_*`** (backend T24-3, 24/8) — **quyết gì:** ghi tại khối post-commit của `handler`, cạnh
  2 hook best-effort có sẵn (`_emit_approval`, `_notify_disbursed`); điều kiện lấy từ
  `result.emit["auto"]`. **Vì sao:** plan vừa cấm "đụng `gated.py`" vừa đòi "ghi tại điểm auto", mà
  điểm auto post-commit duy nhất nằm trong file đó → hiểu lệnh cấm là cấm đụng TRANSACTION (D-117:
  sổ quan sát mà rollback được lệnh tiền thì nó thành điểm hỏng mới trên đường tiền), không phải
  cấm chạm file. Gate bằng `emit["auto"]` chứ không `action`/`fresh_disburse`: replay không được
  đếm đúp, claim đã ghi lúc NGƯỜI duyệt, nhánh human chưa ai quyết gì. **Cách đổi:** gỡ 2 dòng +
  helper `_record_shadow_auto`. Neo máy: `test_only_auto_branch_triggers_shadow_write`.
- **D-136 · Chiều "người LẬT phiếu máy tự quyết" hiện KHÔNG ĐO ĐƯỢC — ghi nhận cái hụt, không ship
  cột giả** (backend T24-3, 24/8) — **quyết gì:** dòng `source='auto'` có `human_decision` NULL
  vĩnh viễn, và NULL đó được đếm thành rổ riêng `excluded.auto_no_human`, KHÔNG lẫn vào mẫu số.
  **Vì sao:** `store_approvals.decide` chỉ nhận `status='pending'`, nên không tồn tại đường lật một
  phiếu `used`/auto-rule. Ship một cột luôn-NULL mà không nói gì thì nó đọc như dữ liệu; đếm riêng
  thì nó đọc như cái hụt. **NULL PHẢI ĐƯỢC CHÚ THÍCH TẠI CHỖ** (team-lead chốt): `COMMENT ON COLUMN
  shadow_reviews.human_decision` trong migration + trường `note` của API đều nói thẳng "NULL = CHƯA
  TỪNG CÓ CƠ CHẾ NGƯỜI LẬT, KHÔNG PHẢI người-đồng-ý" — để ai mở bảng bằng psql 3 sprint sau không
  đọc NULL thành đồng-thuận-im-lặng. **Cách đổi:** muốn đo chiều này thì phải mở đường lật phiếu đã
  dùng (một-chiều về nghiệp vụ → cần sếp, ngoài scope S24) — lúc đó rổ `auto_no_human` tự teo lại.
- **D-137 · T24-5 bổ sung test còn thiếu; test CORS reload module thật, không dựng app giả**
  (backend, 24/8) — **quyết gì:** `tests/test_cors_embed_t245.py` reload `app.config` + `app.main`
  với env tạm rồi khôi phục (có assert khôi phục sạch). **Vì sao:** `EMBED_ORIGINS` đọc env lúc
  import và `main.py` quyết gắn/không gắn middleware lúc import — dựng FastAPI mini rồi tự
  `add_middleware` là test BẢN SAO của mình, không phải dây thật (test tự-xác-nhận, §6a cấm).
  **Cách đổi:** nếu sau này CORS chuyển sang cấu hình runtime thì bỏ reload, test thẳng.
- **D-138 · `SHB_EMBED_ORIGINS` LOẠI `'*'` ngay tầng parse, MỌI mode — không chỉ mode bank**
  (backend review T24-5, 24/8; **lỗ thật, đo được**) — **quyết gì:** `config._parse_embed_origins`
  bỏ `'*'` khỏi list + log warning; cửa ④ `runtime_security` giữ nguyên để BÁO SAI lúc boot ở mode
  bank (và nó vẫn là nơi duy nhất chặn `http://` public). **Vì sao:** bản T24-5 đầu (chưa ai
  review) để việc cấm `'*'` cho mình cửa ④, với lý do ghi trong comment là "browser thực ra chặn
  tổ hợp `'*'` + credentials". **Câu đó SAI.** Đo trực tiếp trên Starlette:
  `CORSMiddleware(allow_origins=["*"], allow_credentials=True)` KHÔNG gửi `*` — nó ECHO nguyên văn
  Origin người gọi kèm `access-control-allow-credentials: true`
  (`A-C-A-O = https://ke-hoan-toan-la.example.com`). Browser KHÔNG cứu; mọi website gọi được API
  bằng cookie phiên của khách. Mà cửa ④ chỉ chạy khi `SHB_RUNTIME_MODE=bank`, còn **mặc định là
  `dev`** — máy demo chạy dev, và "khai `*` cho nhanh để thử nhúng" đúng là thứ người ta gõ. Khai
  mỗi `'*'` → list rỗng → không gắn middleware → embed hỏng TO và thấy ngay, thay vì mở toang lặng
  lẽ: một tính năng chết ồn ào hơn một lỗ hổng im lặng. **Cách đổi:** nếu có ngày cần CORS mở thật
  thì phải tắt `allow_credentials` trước — hai thứ đó không bao giờ đi cùng nhau. Neo máy:
  `test_wildcard_mixed_does_not_open_door_to_everyone`, `test_parse_drops_wildcard_in_every_mode`.
- **D-139 · Luật "lời hứa chỉ nói điều cơ chế KIỂM" áp cho CẢ HAI mặt tờ khai — sửa nốt mặt ADMIN**
  (T24-6, từ [FAIL] tester T24-2; 24/8) — **quyết gì:** `disburse_policy_claim()` (nhánh
  `tier2_auto_enabled=true`) đổi chủ ngữ "hồ sơ đã thẩm định XANH và phủ đủ khoản đang giải ngân"
  → "**KHÁCH HÀNG** đã có kết quả thẩm định XANH với hạn mức phủ đủ **số tiền** đang giải ngân".
  **Vì sao:** đúng lỗi H1 đã sửa ở cửa khách (D-129 addendum) nhưng còn sót ở cửa ADMIN —
  `latest_verdict` khớp theo `owner_id`, lấy assessment MỚI NHẤT CỦA KHÁCH, KHÔNG neo
  `application_id` (D-120), nên "hồ sơ đã thẩm định" khẳng định đúng cái cơ chế KHÔNG kiểm. Ở đây
  **nặng hơn cửa khách một bậc**: tờ khai này dành cho KIỂM TOÁN, người đọc dùng nó làm phát biểu
  chính xác về hệ, và docstring của chính hàm nói mục đích nó sinh ra là chống "TỜ KHAI NÓI DỐI".
  Bài học rút ra để khỏi lặp: sửa một lời hứa thì phải soát MỌI mặt phát ra lời hứa đó, không chỉ
  mặt đang bị soi. **Cách đổi:** khi đường `disburse`/`loan_id` neo được `application_id` (backlog
  D-120 addendum) thì cả hai mặt có thể claim lại "hồ sơ" — sếp duyệt lại lúc đó. Neo máy:
  `test_t24_6_admin_claim_says_customer_not_application`,
  `test_t24_6_admin_and_customer_do_not_contradict` (test thứ hai khoá luôn việc hai cửa không
  được nói ngược nhau ở cùng một trạng thái config — chính phép đo tester dựng lên để bắt lỗi này).

- **D-140 · Teammate quá ~30 phút không có artifact nhìn-thấy-được → PHẢI nhả [STATUS] 2 dòng**
  (frontend tự đề sau vụ im lặng 1.5h; lead chuẩn hoá 24/8 tối) — **quyết gì:** giai đoạn điều
  tra/đọc-code không để lại vết trên đĩa là lúc người ngoài đoán sai nhiều nhất (2 án cùng ngày:
  lead spawn nhầm backend-3 vì đọc im-lặng-thành-chết; tester suýt kết luận backend-2 wedge) —
  chưa chắc chắn thì càng phải báo, "chưa có gì đẹp để báo" không phải lý do hoãn. **Vì sao:**
  im lặng buộc người điều phối đoán từ một lát cắt (đĩa trống), và kết luận hợp lý nhất từ lát
  cắt đó luôn là "chưa làm gì". **Cách đổi:** bỏ dòng này + xoá khỏi spawn-prompt template.
- **D-141 · Cửa sổ đo "cấm ghi" = cấm luôn `pytest` (mọi biến thể), không chỉ cấm alembic/UPDATE**
  (backend-2 đề xuất sau thí nghiệm 4-bước 24/8: conftest tự `alembic upgrade head` khi có
  TEST_DATABASE_URL — một bài test THUẦN ĐỌC MARKDOWN đã migrate cả DB, subprocess
  capture_output nuốt sạch log) — **quyết gì:** trong cửa sổ đo, mọi lệnh pytest là một lệnh ghi
  tiềm tàng (data + DDL); backlog S25: bỏ chế độ im lặng của conftest (log 1 dòng khi migrate) —
  "cái im lặng mới là thứ làm khai sai, không phải cái tự động". **Cách đổi:** sửa conftest xong
  có thể nới lại cho test không-DB, kèm bằng chứng.

- **D-142 · Đồ nghề ÉP LƯỢT-LỖI sau khi vá POST: `local/qwen3:8b` — hợp lệ với validate, chết chắc
  lúc chạy** (T25-1, 24/8) — **quyết gì:** cú vá "POST dùng chung `_validate_provider_model` với
  PATCH" giết đường ép-lỗi cũ (model rác qua POST), nên trước khi vá phải cấp đồ nghề THAY THẾ:
  `provider=local, model=qwen3:8b`. **Vì sao dùng được:** `providers.public_view()` — chính hàm
  validate — CÓ `local`, nên cặp này hợp lệ ở cả POST lẫn PATCH; nhưng lượt chạy chết vì **hai lớp
  cục bộ độc lập**: `.env` thiếu `LOCAL_KEY` (`providers.py` raise lúc resolve env, chưa chạm mạng)
  và cổng 11434 không ai nghe. Nhanh hơn đồ cũ ~80 lần (0.03s vs ~4s) và không phụ thuộc mạng.
  **Điểm yếu phải biết:** phụ thuộc TRẠNG THÁI MÁY → **kiểm tại thời điểm dùng** (`ss -ltn | grep
  11434`), không tin vĩnh viễn. **Cách đổi:** muốn thứ độc lập môi trường thì phải thêm cờ dev ép
  lỗi = primitive mới (SPEC §2) — cần duyệt riêng. Neo máy:
  `test_error_forcing_tool_local_provider_survives_the_fix` (khoá `local` phải TIẾP TỤC được POST
  nhận — ai siết validate đòi `has_key=True` sẽ giết đồ nghề ÂM THẦM, mọi test khác vẫn xanh).
- **D-143 · Lỗi lượt ra client đi qua ĐÚNG MỘT choke point; chuỗi kỹ thuật vào LOG, khách đọc câu
  trung tính** (T25-8, từ FINDING tester, 24/8) — **quyết gì:** `main_session._safe_turn_error()` —
  mọi nhánh lỗi lượt gọi nó; client nhận câu cố định, `str(e)` vào `log.error` kèm `conv_id`.
  **Vì sao:** message `sender='system'` từng bọc NGUYÊN XI chuỗi provider viết-cho-vận-hành và trả
  qua API cho KHÁCH: rò đường dẫn tuyệt đối máy chủ, tên biến `.env`, cả hướng dẫn vận hành. Đi
  ngược chuẩn chính hệ này đã đặt (`ready.py::_component`, `runtime_security`, `providers.
  public_view` chỉ trả `has_key`). Vá ở CHOKE POINT chứ không từng chỗ ném lỗi — và vá **cả nhánh
  `is_error` chưa ai đo**, cùng lỗi thiết kế, không đợi nó nổ lần nữa. **Không đổi lỗ-bảo-mật lấy
  lỗ-mất-chẩn-đoán:** bằng chứng log thật đã dán trong báo cáo DONE. **Cách đổi:** thêm nhánh lỗi
  mới thì PHẢI gọi hàm này + thêm ca vào test quét. Neo máy: `test_turn_error_no_leak_t258.py` —
  quét theo PATTERN (đường dẫn/tên env/traceback/tên thư viện) chứ không theo chuỗi cụ thể, kèm
  `test_scanner_actually_catches_the_real_leak` tự kiểm phép đo.
- **D-144 · `type_check: enforced|skipped_no_source` — điều kiện LOẠI VAY phải hiện hình và đếm
  được** (T25-6b phương án D, 24/8; nền: `sprints/proposal_loan_type_t25_6.md`) — **quyết gì:**
  `latest_verdict` trả `type_check`; giá trị đi vào `reason` phiếu + cột `shadow_reviews.type_check`
  (migration `d8e4b17c2f93`, có COMMENT + index). **Vì sao KHÔNG thêm `loans.loan_type`:** backfill
  qua owner chỉ phủ **7/26 (27%)**, 19 khoản không có hồ sơ nào để map, và LAB seed KHÔNG có loại
  vay cho khoản vay → mọi giá trị điền vào là VỎ **bịa**, rồi hệ dùng nó quyết định TIỀN. Cột
  điền-27% còn tệ hơn cột vắng vì `_verdict_covers_amount` bỏ qua khi một phía None → siết 27%, bỏ
  73%, nhìn từ ngoài không phân biệt được. **Cách đổi:** có nguồn type thật cho `loans` → thêm cột
  + backfill 100%, lúc đó `skipped_no_source` tự teo.
- **D-145 · Đọc `applications.loan_type` khi CÓ `application_id`, không phụ thuộc `loan_id` đã
  resolve owner hay chưa** (T25-6b phương án E, 24/8) — **quyết gì:** đổi `if not owner_id and
  application_id` → `if application_id`. **Vì sao:** caller đưa CẢ HAI id thì `disburse_loan_type`
  vẫn None **dù loại vay nằm sẵn trong tầm tay** → type-check bị bỏ qua trong khi mọi người tưởng
  đã kiểm. Đo 24/8: 0 phiếu thật gửi cả hai id → **thuần tightening, 0 đổi hành vi hiện hữu**; vá
  lúc rẻ thay vì đợi ngày ai đó gửi kèm cả hai. **Cách đổi:** revert 1 dòng điều kiện.
- **D-146 · Luật "lời hứa chỉ nói điều cơ chế KIỂM" áp cho mặt THỨ TƯ: VẾT KIỂM TOÁN** (T25-6b,
  24/8) — **quyết gì:** `_tier2_auto_reason` bám `type_check` thật: `enforced` → "phủ đủ số tiền VÀ
  đúng loại vay"; `skipped` → "phủ đủ số tiền; KHÔNG đối chiếu được loại vay (đường giải ngân này
  không có nguồn loại vay)". **Vì sao:** câu cũ ghi "phủ đủ số tiền/**loại vay**" vào
  `approvals.reason` cho MỌI ca auto tầng-2, kể cả 84% ca đi đường `loan_id` vốn KHÔNG đối chiếu
  loại vay — **phiếu tự khai đã kiểm một thứ nó không kiểm**. Cùng lỗi H1 đã sửa ở cửa khách
  (D-129) và tờ khai admin (D-139), nhưng đây là chỗ NẶNG NHẤT: bằng chứng thanh tra đọc.
  **Bài học:** sửa một lời hứa thì phải soát MỌI mặt phát ra lời hứa đó, không chỉ mặt đang bị soi.
- **D-147 · conftest auto-migrate hết im lặng — và lỗ im lặng THỨ HAI (hỏng trông như không-cần-
  làm)** (T25-2, thi hành D-141, 24/8) — **quyết gì:** đọc rev trước/sau, `warnings.warn` đúng 1
  dòng khi rev THỰC SỰ đổi; rev không đổi → im; **migrate HỎNG → kêu to kèm `stderr` + nói rõ hệ
  quả**. Giữ `capture_output` (không xả log alembic mọi lần chạy). **Vì sao vế hai quan trọng
  không kém vế một:** `check=False` khiến migrate hỏng trông Y HỆT migrate không-cần-làm-gì (cả hai
  để rev nguyên) → test sau đó chạy trên lược đồ CŨ rồi đỏ vì "lý do chẳng liên quan". Dùng
  `warnings.warn` chứ không `print`: pytest luôn gom warning vào tổng kết, `print` mức module lúc
  collection dễ bị nuốt — im lặng lần nữa thì đúng là tái phạm chính lỗi đang sửa. **Cách đổi:**
  nới thành log mức INFO nếu thấy ồn. Neo máy: `test_conftest_migrate_announce_t252.py` (5 trạng
  thái, gồm "hỏng NHƯNG rev vẫn đổi → ưu tiên báo HỎNG").
- **D-148 · Re-export shim giữ được đường IMPORT, KHÔNG giữ được điểm MONKEYPATCH** (T25-3, 24/8) —
  **quyết gì:** tách `agent_surface.py` (1048 LOC) → `agent_surface.py` (836) +
  `customer_wording.py` (285); phá vòng bằng **truyền `guarantees` như tham số** (customer_wording
  KHÔNG import ngược); agent_surface re-export nguyên tên + wrapper giữ chữ ký cũ. **Bài học đắt
  hơn cái refactor:** đúng 1 test đỏ sau khi tách — nó gán `surf._live_policy = ...` trên
  `agent_surface`, nhưng hàm giờ được GỌI từ `customer_wording` nên phép vá **rơi vào hư không**;
  chỉ xanh lại khi vá đúng nơi hàm được gọi. Shim làm refactor trông vô hại hơn thực tế: import cũ
  vẫn chạy nên người ta tưởng "0 ảnh hưởng", trong khi mọi test vá-theo-đường-module đã lệch đích.
  **Cách đổi:** ai tách file tiếp thì soát `monkeypatch.setattr`/gán-đè theo module TRƯỚC, đừng chỉ
  soát import. **Waiver:** 836 LOC vẫn > ~400 chuẩn PROD → giữ waiver, HẠ MỨC; tách tiếp Khối 1-3 /
  Khối 4 = backlog S26.
- **D-149 · `conversations.surface` — PRESENTATION-ONLY, cấm dùng gate quyền** (T25-5, frontend nêu
  + lead chốt, 24/8) — **quyết gì:** cột `NOT NULL DEFAULT 'full'` ('full'|'embed'), validate từ
  điển hữu hạn → `400 bad_surface`, PATCH từ chối → `400 surface_immutable`, system-prompt thêm
  ĐÚNG một đoạn khi `surface='embed'` (ca 'full' giữ prompt **byte-for-byte**). **⚠️ LUẬT:**
  `surface` CHỈ điều khiển TRÌNH BÀY — **CẤM dùng để gate quyền / chọn tool / bỏ check**, vì field
  do CLIENT khai; cái lồng nhau về quyền phải do server suy từ role/token/scope. Ghi ở **3 chỗ**
  (comment `_validate_surface` · `COMMENT ON COLUMN` · docstring `surface_prompt_suffix`) — ghi lúc
  này rẻ, ghi sau khi có người trót dùng nó làm cổng quyền thì đắt. **NOT NULL là chủ đích:** cột
  nullable buộc MỌI chỗ đọc phải `?? 'full'`, quên một chỗ là sinh đúng lớp bug D-128. **Cách
  đổi:** thêm bề mặt mới → thêm vào `_SURFACES` + 1 nhánh câu chữ; KHÔNG mở PATCH.
- **D-150 · Khoá HÌNH DẠNG response, đừng nhân bản field lên root** (T25-5 addendum, 25/8; sinh ra
  từ một vụ đối-chiếu-lời-khai) — **quyết gì:** thêm test khoá tường minh: `GET /{id}` trả shape
  LỒNG `{conversation, messages, tasks, cards}` (`surface` ở `conversation.surface`, **không** ở
  root), `GET /` trả MẢNG PHẲNG (`surface` thẳng trên phần tử). **Vì sao:** backend báo "GET có trả
  surface", tester đo "GET KHÔNG trả" — **cả hai ĐÚNG**, hai người soát hai TẦNG khác nhau của cùng
  response; tốn một vòng tranh luận mà không ai sai. **KHÔNG nhân `surface` lên root** dù nó tiện
  cho người đọc: nó là thuộc tính CỦA CA, đứng cùng `provider`/`model`/`status`; nhân lên root
  khiến nó thành field ca DUY NHẤT có ở hai tầng và tạo hai nguồn cho một giá trị. **Cách đổi:**
  nếu FE thật sự cần ở root thì đổi hợp đồng cho MỌI field ca, không đặc cách một field.
- **D-151 · D-141b — phép đo HÀNH VI cần đóng băng PROCESS, không chỉ DB; và cửa sổ phải có MỐC GIỜ
  tường minh** (lead + backend, 24-25/8) — **quyết gì:** khi tester đo hành vi, backend DỪNG GHI
  `backend/**` (uvicorn `--reload` watch cả cây, gõ code = restart = giết task subagent giữa lượt →
  baseline thành rác: 9/10 ca 0 task, 1 ca tự khai `reason="server restart"`). Cửa sổ đóng/mở phải
  **khai mốc giờ `HH:MM:SS`**, soát bằng `git status` + `mtime` hai đầu lô. **Vì sao mốc giờ:** lô
  đo sau đối chiếu được bằng dữ liệu thay vì trí nhớ — chính nó đã cứu một lần khai sai (một lệnh
  `find -newermt` hỏng trả về "20 phút qua không ghi gì", `stat` từng file cho kết quả ngược hẳn;
  nếu tin `find` thì đã đẩy tester đi săn con ma). **Kèm:** mọi bài browser dùng `127.0.0.1` thay
  `localhost` (vite bind IPv4-only, `localhost`→`::1` ra chrome-error). **Cách đổi:** chạy dev
  server không `--reload` cho phiên đo thì bỏ được vế đóng-băng-ghi.
- **D-152 · CHUÔNG CỬA, KHÔNG PHẢI ỐNG DẪN — webhook ra ngoài là thông báo MỘT CHIỀU, 5 field vô
  hại, không PII** (T26-1, 25/8; ý gốc PR-9 nhóm D, sếp duyệt hướng "ngân hàng không phải đổi
  gì") — **quyết gì:** phiếu `pending` sinh ra → POST tới `SHB_DOORBELL_URL` (env RỖNG = TẮT hẳn,
  cùng khuôn `SHB_EMBED_ORIGINS`) với ĐÚNG 5 field: `approval_id · action · status · created_at ·
  tower_url`. **KHÔNG số tiền, KHÔNG tên khách, KHÔNG loan_id/application_id, KHÔNG nội dung
  chat** — chuông báo CÓ VIỆC, không kể VIỆC GÌ.
  **3 luật, mỗi luật một lý do khác nhau:**
  ① *Không phải ống dẫn:* **KHÔNG có endpoint nhận-quyết-định-từ-ngoài**, không webhook ngược,
  không token duyệt-qua-link. Người nhận bấm `tower_url`, ĐĂNG NHẬP, duyệt qua đúng
  `POST /api/approvals/{id}/decide` hiện có — authz + phanh + vết kiểm toán nguyên vẹn. Thêm một
  đường quyết định thứ hai là phá đúng thứ cả hệ dựng ra để bảo vệ. Khoá máy:
  `test_no_inbound_decision_endpoint_exists` (ai muốn "duyệt luôn từ Slack cho tiện" sẽ phải xoá
  test đó một cách CÓ Ý THỨC).
  ② *Payload vô hại:* đầu bên kia là hệ NGOÀI hạ tầng ngân hàng — thứ gửi ra đó là thứ mình không
  còn kiểm soát được nữa. Ai cần chi tiết thì mở Tower, nơi có authz.
  ③ *Ngoài tx, 2 lớp chắn, timeout 2s, ĐÚNG 1 retry rồi thôi* (cùng luật sổ bóng D-135): **không
  hàng đợi, không outbox** — SPEC §14 cấm, và một cái chuông cần cơ chế giao-hàng-bền thì nó đã
  thành ống dẫn: hệ ngoài sẽ bắt đầu TIN rằng luôn nhận được chuông, lời hứa ta không giữ nổi.
  Phiếu vẫn nằm trong Tower; **Tower là nguồn sự thật, chuông chỉ là lời nhắc**.
  **Cách đổi:** đổi payload → sửa `PAYLOAD_FIELDS` (đụng ngay 2 test khoá); muốn chuông đáng tin
  hơn thì KHÔNG thêm retry — hãy để Tower là nơi người ta nhìn. Demo/tester:
  `scripts/doorbell_echo.py` (có `--fail` để đo chiều receiver chết).
- **D-153 · Tách `agent_surface` lần 2: Khối 1-3 / Khối 4 → cả 4 module ≤400, GỠ waiver** (T26-3,
  25/8; nối tiếp D-148) — **quyết gì:** `agent_surface.py` 836 → **214** (lắp ráp + re-export) +
  `surface_introspect.py` **332** (Khối 1-3: AST/SQL/`_tool_row`) + `surface_guarantees.py` **380**
  (Khối 4: scan + GUARANTEES + `disburse_policy_claim`); cộng `customer_wording.py` 285 từ T25-3.
  Phụ thuộc MỘT CHIỀU `guarantees → introspect`, không ai import ngược `agent_surface`.
  **Waiver 1048→836 (S24/S25) GỠ HẲN.** **Bài học MỚI, khác D-148:** danh sách re-export phải suy
  từ thứ **người ta THẬT SỰ import**, không từ trí nhớ người tách file — bản đầu sót
  `_has_file_write_call` (một test của TESTER import tên private đó) → suite đỏ dù "refactor
  thuần". Tên bắt đầu bằng `_` **vẫn là hợp đồng** nếu đã có người dựa vào nó. Cách soát đúng:
  `grep` toàn repo mọi `from app.mount.agent_surface import ...` TRƯỚC khi tách. **Cách đổi:** gộp
  lại là 3 lệnh `cat`; nhưng đừng — 4 file ≤400 mới đọc được.
- **D-154 · `interaction_notes` lặp 2215 dòng/76 câu là dữ liệu LAB — VỎ chỉ ĐỀ XUẤT, không sửa**
  (T26-4a, 25/8) — **quyết gì:** viết `sprints/proposal_seed_notes_t26_4.md`, KHÔNG đụng dữ liệu.
  **Vì sao:** đo trên PG (2215/76/35) và trên **chính LAB sqlite** (`shb-132.db`, mở read-only)
  ra **TRÙNG KHÍT** → độ lặp có sẵn trong nguồn LAB, `seed_from_lab` chỉ chép. N1/D-08 cấm VỎ sửa.
  **Vì sao đáng sửa (phía LAB):** mỗi câu lặp ~29 lần nên hai khách bất kỳ dễ có ghi chú y hệt →
  người xem demo kết luận "dữ liệu giả"; và **semantic-search D-124 mất ý nghĩa** (76 vector cho
  2215 dòng → top-k luôn trả cùng một cụm, tính năng trông như hỏng trong khi nó đúng). **Cách
  đổi:** LAB làm giàu seed đời sau → VỎ không phải làm gì.
- **D-155 · Chuỗi nội bộ trong tin nhắn CŨ: ẨN KHI HIỂN THỊ, KHÔNG viết lại data** (T26-4b, 25/8) —
  **quyết gì:** `app/api/redact.py` + gọi ở đường ĐỌC message (`GET /api/conversations/{id}`).
  T25-8 đã bịt NGUỒN nhưng tin nhắn sinh TRƯỚC cú vá vẫn nằm trong DB: đo `shb` 25/8 — 1282
  message, **5 dòng chứa `/home/…`** (đều `sender='system'`), 5 dòng `.env`, 16 dòng có chuỗi dạng
  TÊN_BIẾN. **Vì sao lọc-khi-đọc chứ không UPDATE:** ① lịch sử hội thoại là **dấu vết**, sửa dấu
  vết ở hệ ngân hàng là việc phải cân nhắc rất nặng; ② lọc ở đường đọc che được cả dòng **chưa ai
  lường tới**, còn vá data chỉ bịt đúng 5 dòng biết hôm nay; ③ đảo được — gỡ 1 lời gọi là về
  nguyên trạng. Quét theo HÌNH DẠNG (tái dùng ý T25-8), thay bằng nhãn `[đã ẩn …]` chứ không xoá
  trắng (người đọc biết có gì đó bị ẩn). **PHẠM VI HẸP CÓ CHỦ ĐÍCH:** chỉ ẩn thứ chắc chắn là nội
  bộ máy chủ; **KHÔNG** đụng số tiền/mã hồ sơ/tên khách — ẩn nhầm thì thành cú vá nuốt nội dung,
  tệ hơn cái nó sửa (khoá bằng `test_business_content_is_never_touched`, cố ý để `APP08`/
  `RC-2026-100004`/`L007` trong mẫu vì chúng viết HOA + có số, dễ bị regex tham lam bắt nhầm).
  **Cách đổi:** gỡ lời gọi `redact_messages` ở router là quay lại nguyên trạng.
- **D-156 · `demo_preflight.py` — runbook giấy thành runbook MÁY; và luật "MANUAL không bao giờ làm
  đỏ exit code"** (T27-4, 25/8) — **quyết gì:** `scripts/demo_preflight.py` chạy 1 lệnh, in 11 mục
  `PASS/FAIL/MANUAL` kèm dòng "→ làm gì" chép-dán được; **exit code CHỈ tính mục máy-kiểm-được**.
  **Vì sao MANUAL không đỏ:** OTP rate-limit và mồi-semantic không kiểm được từ ngoài, nên nếu
  chúng làm đỏ thì preflight thành **đèn đỏ VĨNH VIỄN** — *"đèn luôn đỏ thì người ta học cách phớt
  lờ nó, kể cả lúc nó đỏ thật"* (lead duyệt câu này). Đổi lại MANUAL in RÕ + đếm riêng ở cuối để
  người còn phải tự trả lời. **Knob chính sách: IN GIÁ TRỊ, KHÔNG tự phán đúng/sai** — "đúng" phụ
  thuộc KỊCH BẢN đêm diễn (có màn bật tier-2 hay không), máy không biết; chỉ FAIL khi knob THIẾU
  (D-121: thiếu `auto_approve_min_vnd` là tắt câm tầng-1 auto).
  **ĐÍNH CHÍNH một giả định của plan (đo được):** plan §T27-4 nói 3 file khoá LAB "không đụng DB" —
  **SAI**, `test_hotfix_f2_f3.py` và `test_products_ops_port_t123.py` mang `requires_db`. Hệ quả
  thật: DB hỏng → 3 test **skip** → còn `14 passed` → bản đầu script báo *"số test đã đổi"*, tức
  **chỉ người-cầm-máy đi săn một cú lệch LAB KHÔNG TỒN TẠI đúng lúc họ cuống nhất**. Một thông điệp
  đọc rất hợp lý mà trỏ sai nguyên nhân là thứ nguy nhất trong runbook. Nay phân biệt `skipped>0`
  (→ "gần như chắc do DB, ĐỪNG săn lệch LAB trước khi loại trừ DB") với `0 skip mà số lệch` (→ số
  test đổi thật), và đính chính ngay trong docstring để người sau không kế thừa giả định sai.
  **Cách đổi:** thêm mục kiểm → thêm 1 hàm `check_*` + tên vào danh sách trong `main()`; muốn mục
  MANUAL thành máy-kiểm thì phải có đường đo THẬT trước, đừng đổi bằng cách siết exit code.
- **D-157 · Restart để đổi MỘT env phải CHỤP env tiến trình cũ trước khi kill, rồi dựng lại với
  TRỌN BỘ** (blocker T27, 25/8) — **quyết gì:** trước khi `pkill`, chạy
  `tr '\0' '\n' < /proc/<pid>/environ > /tmp/env-truoc-khi-kill.txt` (pid lấy từ `ss -ltnp`), dựng
  lại với ĐỦ biến trong đó — **không chỉ biến mình định đổi**. **Vì sao:** vòng restart đổi-env ở
  T26-5 nhiều khả năng chỉ trả lại biến nó đổi, làm rơi `FIXED_OTP_ACCOUNTS` → **mọi tài khoản
  demo `@example.test` chết câm từ 01:27:12** mà `health`/`ready` vẫn XANH 4/4, nên không ai biết
  cho tới khi frontend thử login. Mất một vòng điều tra vì triệu chứng ("pid đổi") gợi sai hướng:
  `--reload` thay WORKER và giữ PARENT, nên pid-đổi là BÌNH THƯỜNG — không có "restart bí ẩn" nào
  cả; server chỉ đơn giản chưa bao giờ có biến đó.
  **Kèm 2 bài học hạ tầng đo được cùng lúc:**
  ① `pkill -f uvicorn` **KHÔNG giết hết**: worker reload là `python -c from multiprocessing.spawn
  import spawn_main …`, cmdline **không chứa chữ "uvicorn"** → nó sống sót, reparent về PPID 1 và
  **giữ nguyên `:8888`** (đúng án D-74). Soát bằng `ss -ltnp` sau khi kill, đừng tin `pkill`.
  ② **Hint không được chỉ vào con đường cũng đang chết**: `otp_channel_unavailable` mời *"dùng tài
  khoản demo @example.test"* đúng lúc mọi tài khoản demo đã tắt — người vừa gõ đúng thứ hint bảo
  dùng rồi bị từ chối sẽ quay ra tìm lỗi ở phía mình. Đã sửa thành hint bám trạng thái env
  (`_otp_unavailable_hint`, 2 nhánh, có test cả hai chiều).
  **Cách đổi:** khi `config.py` biết nạp `.env` thì đưa biến vào đó; **CHƯA nạp thì KHÔNG đưa** —
  nửa-sự-thật (biến nằm trong `.env` mà không có tác dụng) còn tệ hơn thiếu hẳn (lead chốt).

- **D-158 · Bổ sung D-140: "sang task kế" CHỈ được khai khi ĐÃ THỰC SỰ CHẠM VIỆC** (frontend tự
  đúc 25/8 sau khi khai ý định rồi idle 55'): hai kiểu im lặng — đang-làm-không-artifact và
  không-làm — trông y hệt nhau từ ngoài; khai ý định trước rồi mới làm là tự tạo khoảng im lặng
  không ai kiểm được. **Cách đổi:** bỏ dòng này nếu có cơ chế heartbeat máy thay thế.

- **D-159 · Vết đổi knob chính sách: TRIGGER PG + `assumption_changes`, FAIL-CLOSED, và lời hứa
  dừng ở "đổi lúc nào/từ gì sang gì" — KHÔNG nói "ai đổi"** (T28-4, 25/8; lỗ từ quét T28-2) —
  **quyết gì:** bảng `assumption_changes(key, old_value, new_value, op, changed_at, db_user,
  app_source)` + trigger `AFTER INSERT/UPDATE/DELETE` trên `assumptions` (migration `f4b8c1d72e35`,
  THUẦN CỘNG).
  **Vì sao TRIGGER chứ không endpoint app:** agent ĐÃ bị chặn ghi `assumptions` tại
  `pg_adapter._ALLOWED_WRITE_RE`; lỗ hở là phía **NGƯỜI** — đường thực tế đổi knob suốt S23→S27 là
  **`psql` tay**, mà endpoint chỉ ghi vết cho traffic đi qua chính nó. Trigger ở tầng DB bắt MỌI
  đường. Endpoint (nếu sau này có) là thứ BỔ SUNG `app_source`, không thay thế.
  **Hướng fail NGƯỢC HẲN sổ bóng/chuông cửa, cố ý:** trigger cùng transaction, KHÔNG bắt exception
  → ghi vết hỏng thì cú đổi knob hỏng theo. D-135/D-152 là QUAN SÁT bên lề nên best-effort; đây là
  **nút quyết định tiền có tự động chảy hay không** — thà không đổi được ngưỡng còn hơn đổi mà
  không ai biết. (Muốn đảo phải thêm `EXCEPTION WHEN OTHERS` vào hàm trigger — docstring ghi rõ vì
  sao nó đang KHÔNG có, để không ai "sửa cho lành" một cách vô tình.)
  **LỜI HỨA CHỈ ĐI TỚI ĐÂY (D-129/D-139/D-144 áp cho mặt thứ năm — sổ vết):** `db_user` là danh
  tính **PostgreSQL** (`current_user`), cả đội dùng chung user `shb`. Bảng trả lời được **knob nào ·
  đổi LÚC NÀO · TỪ giá trị nào SANG giá trị nào · qua ĐƯỜNG nào**; **KHÔNG** trả lời *"AI (người
  nào) đổi"*. Ghi ràng buộc này ở 3 chỗ (docstring migration + `COMMENT ON TABLE` + `COMMENT ON
  COLUMN db_user`) để không ai đọc bảng rồi tưởng nó truy ra cá nhân. Muốn tới mức cá nhân phải cấp
  PG user riêng từng người/vai — quyết định VẬN HÀNH, không phải việc code.
  **`app_source` NULL là BẰNG CHỨNG, không phải dữ liệu thiếu:** NULL ⟺ đổi ngoài luồng ứng dụng
  (psql/migration/seed). Đường app tự khai bằng `SET LOCAL app.change_source='<tên endpoint>'`.
  **Cách đổi:** bỏ trigger = `downgrade` 1 bước; nhưng đừng bỏ mà không thay bằng cơ chế bắt được
  đường `psql`. Neo máy: `tests/test_assumption_audit_t284.py` (5 test, dùng SQL TRẦN có chủ đích —
  vết chỉ hiện khi đi qua app thì KHÔNG đóng được lỗ đang hở).
  — *Ghi thêm (T28-4b, migration `a2f9e4b81c60`):* `COMMENT ON TABLE` bản đầu gọi đây là **"Sổ
  APPEND-ONLY"** — hứa MẠNH HƠN cơ chế: trigger chỉ INSERT, nhưng bảng KHÔNG tự bảo vệ trước
  `UPDATE/DELETE/TRUNCATE` bởi user có quyền. Bằng chứng đắt nhất đến từ chính tác giả: lúc nghiệm
  thu T28-4, backend tự tay `DELETE` 2 dòng vết khỏi `shb` để dọn DB demo — **và cú xoá đó không để
  lại vết nào**, tức vừa viết chữ "append-only" xong thì làm đúng việc chữ đó nói là không làm
  được. Sửa bằng micro-migration MỚI (không sửa file đã áp — tránh drift file↔DB).
  **→ LUẬT CHUNG rút từ H1 lần thứ SÁU** (cửa khách D-129 · tờ khai admin D-139 · reason phiếu
  D-146 · `surface` D-149 · sổ vết T28-4 · nhãn của chính sổ vết T28-4b): **chỗ nào viết TÍNH TỪ
  TUYỆT ĐỐI — "append-only" / "không thể" / "luôn luôn" / "mọi" — là chỗ cần MỘT PHÉP ĐO trước khi
  ship.** Loại chữ này lọt lưới vì nó nghe như **mô tả thiết kế**, không như **lời hứa kiểm được**
  — nên người viết (kể cả người vừa đi đo 3 thứ khác trong cùng file) không tự hỏi "đo bằng cách
  nào". Đo được thì giữ chữ; đo không được thì đổi chữ cho khớp thứ cơ chế thật sự giữ.
- **D-160 · `conversation_detail`: 4 kết nối DB tuần tự → MỘT connection (không thêm pool)** (T28-5,
  25/8; lỗ từ đo T28-3) — **quyết gì:** thêm `store.conversation_detail()` chạy cả 4 truy vấn
  (conv + messages + tasks + cards) trên **1 connection**; router `GET /api/conversations/{id}` gọi
  hàm đó thay vì 4 hàm `store.*` riêng. **Giữ nguyên** 4 hàm cũ (chỗ khác còn dùng) — chỉ THÊM
  đường mới, không xoá đường cũ. **Vì sao:** tester đo `detail` p50 **65ms** trong khi `EXPLAIN`
  từng query chỉ **0.373ms** → DB không phải nghi phạm, **connect-overhead ×4 tuần tự là**.
  **KHÔNG thêm thư viện pool:** 1-connection-reuse đã đủ cho đúng lỗ này; thêm primitive khi chưa
  cần là thứ SPEC §2 cấm. Có số chứng minh pool cần thiết ở endpoint khác thì lúc đó mới bàn.
  **Đo lại (n=25, cùng phương pháp tester):** p50 **65.0ms → 10.2ms**, mean 61.8 → 10.0, p95 93.2
  → 11.6. **Nhưng đọc con số này kèm ĐỐI CHỨNG:** 3 endpoint KHÔNG sửa đo lại cùng lúc lệch
  baseline **±50% cả hai chiều** (list 14.2→11.5 · ready 13.0→20.3 · shadow 20.4→13.3) — tức nhiễu
  run-to-run ở scale demo này rất lớn. Hiệu ứng −84% của `detail` nằm NGOÀI hẳn dải nhiễu đó nên
  kết luận "nhanh lên rõ rệt" là vững, nhưng **đừng trích tỉ lệ 6.4× như một hằng số** — nó là một
  lần đo, không phải một phép đo lặp lại nhiều lô. **Cách đổi:** revert 1 lời gọi ở router (hàm cũ
  còn nguyên). SQL trong hàm mới copy NGUYÊN VĂN 4 câu cũ + dùng lại đúng các hàm `_*_to_dict`, nên
  đây là đổi SỐ CONNECTION chứ không đổi dữ liệu trả ra — test cũ của 4 đường kia pass nguyên vẹn.

- **D-161 · Màn khách ẨN số liệu vận hành AI (model/chi phí/token/tool-rank/nút chọn model) — lớp
  TRÌNH BÀY, không phải bảo mật** (T28-7, 25/8; từ quét T28-1 P1-2) — **quyết gì:** một cờ
  `showOpsTelemetry(role) = role !== 'customer'` (`surfaceVisibility.ts`), default true ở mọi prop
  → admin/RM + call-site cũ không đổi; ẩn ở Workspace/MessageBubble/Canvas/SubAgentView/EmbedChat
  (embed = cửa khách theo định nghĩa). Khách mất nút model → BE dùng model mặc định (đã kiểm:
  khách vẫn tạo ca + gửi được); câu draft-header của khách đổi thành "Gõ câu hỏi đầu tiên để bắt
  đầu" (câu cũ trỏ vào nút không còn). **Vì sao:** khách đi vay không dùng được số vận hành, và
  "câu trả lời của tôi tốn $0.02" gợi lời tư vấn đo bằng tiền token; admin/RM là người vận hành —
  giữ nguyên. **Ranh giới khai tường minh:** BE vẫn trả metrics trong response (DevTools thấy) —
  muốn cấm thật phải cắt server theo role, ghi BACKLOG chưa làm. **Cách đổi:** sửa 1 dòng trong
  `surfaceVisibility.ts`; tách cờ riêng khỏi `personaOf` để đổi cách dịch thuật ngữ không vô tình
  bật/tắt bảng chi phí.

- **D-162 · Giữa lượt: ô nhập MỞ khi sub chạy nền, và header chỉ HỨA khi ô nhập mở THẬT** (T28-8,
  25/8; từ quét T28-1 P2-4) — **quyết gì:** giữ ô nhập mở giữa lượt (hỏi bồi là hành vi chat đúng,
  cùng khuôn Claude Code), sửa phía CHỮ: khi `teamWorking` mà ô nhập mở → header thêm "— anh/chị
  vẫn có thể nhắn thêm". Luật neo: `inputOpen` bám ĐÚNG điều kiện `disabled` của Composer (một
  nguồn) — không bao giờ hứa khi ô nhập khoá; hứa suông tệ hơn im lặng. **Kèm đính chính P3-2
  (frontend tự rút):** "header trễ 12s" là MAIN lượt-2 tổng hợp chạy THẬT (message assistant cuối
  ghi DB đúng mốc 53s, tester xác nhận độc lập bằng timestamp Postgres) — đề xuất cũ "header bám
  tasks terminal" là ĐỘC: sẽ báo xong khi MAIN còn viết. Bài học đo: đại lượng dao động
  (running↔idle nhiều lần trong 1 câu hỏi) phải đo LIÊN TỤC, lát cắt không phải dữ liệu.
  **Cách đổi:** đổi label trong Workspace.tsx; muốn khoá ô nhập giữa lượt thì lật tại chỗ tính
  `inputOpen` — nhưng đọc lại lý do trước.

- **D-163 · Cam kết khách: endpoint RIÊNG + fail-closed wording + bố cục dòng-nhỏ-dưới-ô-nhập
  (pattern ChatGPT, lệnh sếp)** (T28-6 + T28-11, 25/8) — **quyết gì:** (a) `CustomerGuaranteesBar`
  gọi `GET /api/agent-surface/customer` (trước gọi nhầm bản admin → khách luôn 403 → hiện giàn giáo
  `[[WORDING-PENDING]]` to nhất màn suốt 5 sprint — T28-1 P1-1); (b) `wording_status !== 'approved'`
  → nhánh lỗi, so CHẶT (draft/rỗng/lạ đều ĐÓNG — fail-closed D-129, khách không bao giờ thấy wording
  chưa duyệt); (c) LỆNH SẾP (sếp xem màn 25/8: khối 6 câu che mất chat): bỏ khối to, thay dòng nhỏ
  muted dưới ô nhập "Trợ lý làm việc trong giới hạn ngân hàng cho phép · Xem cam kết an toàn", bấm
  mở hộp dialog đủ 6 câu — team-lead chọn bottom-bar trong 3 phương án sếp đưa (header/bottom/board
  phải) vì board phải chật và pattern này sống được trong widget nhúng. **Luật sống còn của dòng
  nhỏ:** vế chữ tĩnh KHÔNG phụ thuộc API — API hỏng thì dòng vẫn đứng, câu lỗi chỉ trong hộp; để
  dòng biến mất theo lỗi mạng là biến sự cố kỹ thuật thành "ngân hàng chẳng hứa gì". Fetch LÚC MỞ
  (không phải mount). 2 chuỗi wording + câu lỗi-tải do team-lead soạn (thẩm quyền sếp uỷ); câu lỗi
  được nói "vẫn được thi hành" vì phanh nằm server-side. **Kèm bug bắt được trước khi lọt:** hộp
  trong widget bản đầu `inset:0` bám VIEWPORT (thiếu position:relative ở `.shb-embed`) — widget làm
  mờ CẢ TRANG đối tác; DOM `closest()` vẫn true, chỉ hình học tràn — screenshot mới lộ. **Cách
  đổi:** wording hỏi team-lead, đừng sửa tại chỗ; muốn quay lại khối to thì đọc lại lệnh sếp 25/8
  trước. Neo máy: `CustomerGuarantees.test.tsx` 12 test (có ca bẫy chống rò + chứng dương approved).

- **D-164 · Theme: host demo truyền `theme:'light'`; nền+fog Lobby3D bám token `--p1` (đồ trong
  sảnh giữ nguyên — chủ ý sếp); nhãn `data-scene-bg` làm thước đo bền** (T28-9 + T28-9b, 25/8) —
  **quyết gì:** widget mặc định `theme:'auto'` bám máy người xem nên trên trang host sáng vẫn có
  thể ra widget tối → EMBED.md khuyến nghị host truyền theme khớp trang, demo làm mẫu. Nền scene
  3D đọc token tại chính node canvas (fallback = màu tô cứng cũ, token hụt thì trông như trước).
  **Giới hạn khai tường minh:** hiệu quả thị giác NHỎ — tường/sàn sảnh (cố ý giữ màu) che gần hết
  khung, nền chỉ lộ dải mỏng; muốn dịu thật phải đổi màu cảnh = quyết định thẩm mỹ của sếp, chưa
  đụng. **Thước đo:** pixel-diff trong tab automation MÙ (render đóng băng khi tab hidden — đối
  chứng dương cũng 0) → nhãn `data-scene-bg` là lời khai DOM-đọc-được của code render, giữ vĩnh
  viễn; nhãn chứng minh "màu đã bơm vào scene", KHÔNG chứng minh "đã vẽ ra pixel" — kiểm nhãn phải
  kiểm kèm canvas tồn tại. Bài học kèm: bản đầu của nhãn bọc rAF → chính nó kẹt khi tab hidden
  (thước hỏng im lặng); fix đọc-thẳng + test assert-NGAY-không-await. **Cách đổi:** đổi token trong
  `LOBBY_BG_VAR`; muốn theme hoá cả cảnh thì hỏi sếp trước.
- **D-165 · Xoá conversation phải để vết AI XOÁ — và ở đây ĐƯỢC PHÉP nói "ai"** (T29-1, 25/8; lỗ từ
  quét T28-2 §3) — **quyết gì:** bảng `conversation_deletions(conv_id, owner_id, deleted_by,
  deleted_at, n_messages, n_cards, n_tasks)` (migration `b7c3d9e142a8`, thuần cộng), ghi **TRONG
  CÙNG transaction** với các lệnh DELETE.
  **Vì sao ĐƯỢC nói "ai" trong khi D-159 KHÔNG được:** hai vết có nguồn danh tính khác hẳn.
  `assumption_changes.db_user` là user **PostgreSQL** dùng chung (`shb`) → D-159 phải tự giới hạn ở
  *"đổi lúc nào / từ gì sang gì"*. Còn xoá ca đi qua **API có auth**, `deleted_by` lấy từ **claims
  phiên đăng nhập** → app biết THẬT tài khoản nào bấm. Cùng luật "lời hứa chỉ nói điều cơ chế
  KIỂM" (D-129/139/144/159), nhưng cơ chế ở đây kiểm được nhiều hơn nên lời hứa đi xa hơn được.
  **Giới hạn vẫn phải khai (D-159, tính từ tuyệt đối):** ghi được **TÀI KHOẢN** nào thực hiện,
  KHÔNG chứng minh được **người** ngồi sau tài khoản đó (quản lý phiên/thiết bị — ngoài scope); và
  bảng KHÔNG tự bảo vệ trước `UPDATE/DELETE` bởi user có quyền PG. Cả hai ghi trong `COMMENT ON`.
  **FAIL-CLOSED (như D-159, khác D-135/D-152):** vết cùng TX với cú xoá — ghi vết hỏng thì xoá hỏng
  theo, **không có ca "xoá xong mà không ai biết"**. Sổ bóng/chuông cửa là quan sát BÊN LỀ nên
  best-effort; vết này là **một phần của chính hành động huỷ dữ liệu**.
  **Đếm TRƯỚC khi xoá** (`n_messages/n_cards/n_tasks`): đếm sau thì luôn ra 0 — một con số vô nghĩa
  mà nhìn vẫn như có dữ liệu. **Vết chỉ ghi việc ĐÃ XẢY RA**, không ghi việc đã THỬ: cú xoá bị từ
  chối (404-hide ca người khác / 409 đang chạy / 409 còn phiếu pending) **không** để lại dòng nào —
  khoá bằng 2 test riêng. **Cách đổi:** `downgrade` 1 bước + bỏ 1 lời gọi INSERT; nhưng đừng bỏ mà
  không thay bằng cơ chế khác — đây là lỗ P1 của bảng T28-2. Neo máy:
  `tests/test_conv_deletion_audit_t291.py` (4 test).
- **D-166 · `auth_events` (login/logout): BEST-EFFORT — ngược hướng fail với D-159/T29-1, cố ý**
  (T29-2, 25/8; lỗ từ quét T28-2 §4) — **quyết gì:** bảng `auth_events(user_id, event, source, at)`
  (migration `c9e2a5f83b71`, thuần cộng) + `app/auth/events.py`, ghi ở 3 đường: login mật khẩu ·
  login OTP · logout.
  **Vì sao BEST-EFFORT trong khi 2 vết kia FAIL-CLOSED — phân biệt theo VAI TRÒ của hành động:**
  knob = *nút điều khiển tiền tự động chảy* → thà không đổi được còn hơn đổi không vết (D-159);
  xoá ca = *hành động huỷ dữ liệu*, vết là một phần của chính nó (T29-1); còn **login = CỬA VÀO
  toàn hệ** → chặn nó vì một cuốn sổ PHỤ hỏng là **tự bắn vào chân**: mất luôn khả năng vào sửa
  chính cái sổ đang hỏng, trong khi thiệt hại của việc thiếu một dòng vết nhỏ hơn nhiều.
  **HAI LỚP CHẮN (bài học đo được, không phải phòng xa):** `events.record()` tự nuốt lỗi, VÀ router
  bọc thêm `_safe_auth_event()`. Bản đầu chỉ có lớp trong → test
  `test_login_still_works_when_the_trail_is_broken` **ĐỎ THẬT**: khi `record` tự nó hỏng, exception
  thoát vào đường auth và **giết đăng nhập** — đúng thứ task này sinh ra để tránh. Cùng khuôn
  `_record_shadow` (T24-3) / `_ring_doorbell` (T26-1); lần này tao quên và test bắt được.
  **CHỈ GHI SỰ KIỆN:** không OTP/token/hash/mật khẩu/cookie; `source` là TÊN ĐƯỜNG
  (`password|otp|google|logout`), không IP/user-agent — thêm dữ liệu cá nhân khi chưa có nhu cầu đo
  là đi ngược đúng thứ chuông cửa D-152 đã cẩn thận tránh.
  **Vết ghi việc ĐÃ XẢY RA:** đăng nhập HỎNG không sinh dòng `login` (cùng luật T29-1) — trộn
  "đoán sai mật khẩu" với "đã vào được" làm hỏng chính câu hỏi sổ sinh ra để trả lời.
  **LỜI HỨA DỪNG Ở ĐÂU (D-159):** ghi sự kiện đi qua **đường auth của app**; KHÔNG phải bằng chứng
  "mọi truy cập đều có vết" — phiên cấp TRƯỚC khi bảng tồn tại vẫn dùng cookie cũ mà không sinh
  dòng nào, và bảng không tự bảo vệ trước `UPDATE/DELETE` bởi user có quyền PG.
  **Cách đổi:** `downgrade` 1 bước + gỡ 3 lời gọi. Neo máy: `tests/test_auth_events_t292.py` (7 test).
  — *Ghi thêm (bài học từ 2 lỗ chính test file này tự bắt):* **"CÓ DÒNG VẾT" ≠ "DÒNG VẾT DÙNG
  ĐƯỢC".** `test_password_login_leaves_an_event` XANH suốt trong khi `user_id` luôn `NULL` — sổ nói
  *"có người đăng nhập"* mà không nói *AI*, tức hụt đúng thứ cả cái bảng sinh ra để trả lời; chỉ đo
  LIVE mới lộ. Loại test chỉ ĐẾM DÒNG sẽ xanh cả khi cột quan trọng nhất rỗng. → Với mọi sổ vết:
  test phải khoá **NỘI DUNG** cột then chốt, không chỉ sự tồn tại của dòng.
  **BỔ SUNG T30-2 (25/8 — lật một phần, theo lệ D-33b không mở số mới): logout ĐỌC COOKIE để vết
  nói được AI thoát.** D-166 bản đầu ghi `user_id=NULL` cho logout với lý do *"logout không đòi auth
  nên không biết ai"*. **Lý do đó SAI về mặt cơ chế:** browser VẪN tự gửi cookie JWT kèm request
  logout — endpoint chỉ không nhận `request` nên không đọc. Tức **cơ chế BIẾT được mà vết KHÔNG
  dùng được**, đúng cái bẫy *"có dòng vết ≠ dòng vết dùng được"* mà chính D-166 rút ra rồi tự vấp.
  **Sửa:** `logout(request, response)`; `user_id` lấy từ `sub` của cookie qua `_sub_of_token()` —
  hàm tách ra dùng CHUNG cho vết login (token vừa phát) và vết logout (cookie), không copy-paste
  logic (§6). Cookie vắng / decode lỗi → `None` **vẫn hợp lệ** (thoát khi phiên đã hết hạn) nhưng
  là NGOẠI LỆ chứ không còn là mặc định; **tuyệt đối không ném từ đường auth** (best-effort giữ
  nguyên). **Đo:** row thật trên `shb_test` — có cookie → `user_id=7f58758d-…`; không cookie → NULL;
  cookie rác → logout vẫn 200. Neo máy: 3 test trong `tests/test_auth_events_t292.py`; kiểm ngược
  bằng cách gỡ dòng đọc-cookie → test ĐỎ đúng chỗ. **Cách đổi:** trả `user_id` về `None` cứng.
- **D-167 · Chỉ số vận hành CẮT TẠI NGUỒN theo role — xoá khoá, không đặt `None`** (T29-3, 25/8;
  nâng D-161) — **quyết gì:** `app/api/metrics_scope.py` cắt `messages[].meta.metrics` (model ·
  cost_usd · duration_ms · tokens) và `tasks[].cost` khỏi response conversation-detail **khi
  `role == 'customer'`**; `admin`/`user`/role lạ/`None` giữ NGUYÊN shape (D-149 shape-lock).
  **Vì sao:** D-161 mới chỉ **ẩn khi trình bày** — FE giấu nhưng server VẪN gửi, **mở DevTools là
  thấy**. Ẩn ở tầng trình bày không phải là không tiết lộ. Đây là **chi phí vận hành nội bộ của
  ngân hàng**, khách không có lý do nghiệp vụ nào để đọc "câu này tốn 0.037 USD / chạy model nào".
  **XOÁ KHOÁ chứ không đặt `None`:** đặt `None` thì field-set 2 role y hệt nhau — "có gửi nhưng
  rỗng" — và lời hứa *"không mang từ server"* trở thành thứ **không đo được**. Xoá khoá làm nó đo
  được bằng đúng phép so field-set mà dispatch yêu cầu.
  **Cắt CẢ CỤM `metrics`** thay vì liệt từng field con: field mới thêm vào `metrics` đời sau sẽ tự
  động bị cắt, không cần ai nhớ cập nhật danh sách — ngược với whitelist vốn để lọt cái thứ N.
  **Mặc định là GIỮ:** chỉ cắt khi biết CHẮC người đọc là khách; role lạ/`None` → giữ nguyên. Fail
  về phía "admin thấy đủ số" chứ không về phía "cắt nhầm của người cần nó" — cắt nhầm thì Control
  Tower mất số mà không ai biết vì sao.
  **LỜI HỨA DỪNG Ở ĐÂU (D-159):** hàm này cắt ở **response REST của conversation-detail**. KHÔNG
  phải bằng chứng "khách không bao giờ thấy chỉ số ở bất kỳ đâu" — SSE và endpoint khác là đường
  RIÊNG, phải soát riêng nếu muốn phát biểu câu đó. **Cách đổi:** gỡ 1 lời gọi ở router (cờ FE
  D-161 vẫn còn làm lớp phòng thủ thứ 2). Neo máy: `tests/test_metrics_scope_t293.py` (7 test,
  gồm shape-lock admin byte-identical + so field-set 2 role trên CÙNG ca).

- **D-168 · `wiki_search` mặc định chỉ trả VĂN BẢN CÒN HIỆU LỰC — máy lọc thay lời dặn (T29-4).**
  **Quyết gì:** `wiki_search` lọc `status='active'` **trong SQL**, thêm tham số
  `include_inactive: bool = False` cho ca cố ý tra lịch sử. `wiki_lookup` **giữ nguyên**: tra đích
  danh id một trang chết vẫn trả về kèm warning — tra đích danh là chủ đích, khác hẳn tìm kiếm.
  **Vì sao:** trước đây search trả **lẫn** bản `expired`/`replaced`/`amended` và chỉ đính kèm field
  `status` để MODEL tự loại — tức cơ chế là **LỜI DẶN, không phải máy chặn**; một lần model bỏ sót
  là trích bản chết làm căn cứ cho vay, trong khi deck đang nói *"hệ biết văn bản nào hết hiệu
  lực"*. Cùng họ lỗi H1 (*lời hứa chỉ được nói tới mức cơ chế kiểm được*): sửa bằng cách kéo lời
  dặn xuống thành bộ lọc. Dữ liệu thật trên `shb`: active 72 · replaced 6 · amended 3 · expired 1
  — và `amended` phủ **TT39/2016 Điều 2, 7, 8**, tức đúng phần lõi quy tắc cho vay.
  `active` là nghĩa "còn hiệu lực" **đã dùng sẵn** trong chính file LAB (`wiki_lookup` cảnh báo khi
  `status != 'active'`; `wiki_related_docs` xếp vào `dead`) — không phát minh nghĩa mới.
  **LỌC ≠ GIẤU:** trả thêm `filtered_inactive` (đếm) + `hint` nói cách xem. Không có nó thì người
  đọc không phân biệt được *"không có văn bản nào"* với *"có nhưng đã hết hiệu lực"* — hai kết luận
  nghiệp vụ ngược nhau. Ca mọi-trang-khớp-đều-chết được nói thẳng, không trả "không tìm thấy" trơn.
  **Hai lỗi bản đầu, do LỌC SAU KHI ĐÃ `LIMIT` — đo trên `shb` mới lòi ra, test tự chế không thấy:**
  (1) bản chết **chiếm slot** rồi bị vứt → q='lãi suất' có 6 trang còn hiệu lực mà `limit=5` chỉ
  trả **4**, trang sống thứ 5 (`goi-tieu-dung-linh-hoat`) không đường nào với tới; (2)
  `filtered_inactive` khi ấy đếm trên "5 dòng thô đầu" → q='tín dụng' báo **0** trong khi có 4 trang
  chết khớp — **con số nói "không lọc gì" đúng lúc đang lọc**. Đã đẩy bộ lọc vào SQL (để `limit`
  đếm trang-còn-hiệu-lực) và đếm `filtered_inactive` trên **TOÀN tập khớp**. Bài học lặp lại lần
  thứ N: *mẫu số của một con số phải nói ra, và phải đo trên dữ liệu thật mới biết mình đếm nhầm.*
  `status IS NULL` xử như **không còn hiệu lực** (fail về phía không-trích) và vẫn được đếm.
  **Nghi thức LAB-first:** sửa NGUỒN `shb-digital-experts/.../tools/functions/retrieval.py` trước,
  rồi sync thân hàm sang `roles/_retrieval/functions.py` bằng thay-span AST — không gõ tay bản copy.
  `SCHEMAS_RETRIEVAL` (VỎ, ngoài vùng sync-check) thêm `include_inactive` + mô tả mặc định mới.
  **Cách đổi:** gọi `include_inactive=True`, hoặc bỏ mệnh đề `AND status='active'` trong LAB rồi
  sync lại. Neo máy: `tests/test_wiki_search_active_t294.py` (9 test — gồm 2 test hồi quy cho đúng
  hai lỗi trên) + `tests/test_lab_sync_lock_legal_retrieval.py` (khoá LAB↔roles không lệch).
  **PHÁT HIỆN NGOÀI SCOPE (đề xuất, chưa tự sửa):** khoá sync LAB↔roles **cố ý bỏ qua** khối
  `REGISTRY/SCHEMAS/ANNOTATIONS` ("vỏ-only plumbing" — quyết định cũ, có ghi lý do tại chỗ). Phiên
  này chứng minh cái giá của nó: tao gõ tay `SCHEMAS_RETRIEVAL` ở bản `roles/` mà **khoá vẫn xanh**,
  hai bản lệch trong 1 lượt (đã sync trả lại LAB, hết lệch). Với `REGISTRY/ANNOTATIONS` thì bỏ qua
  là hợp lý, nhưng `SCHEMAS` **là thứ MODEL đọc** — và từ hôm nay nó mang một **lời hứa hành vi**
  ("mặc định chỉ trả văn bản còn hiệu lực"). LAB lệch mô tả với PROD = agent trong lab được dặn
  khác agent chạy thật. **Đề xuất architect quyết:** siết khoá phủ thêm phần `SCHEMAS` (giữ
  allowlist D-68c như đang có). KHÔNG tự sửa vì đây là guard dùng chung, và bỏ qua là quyết định
  cũ CÓ CHỦ ĐÍCH — sửa lặng lẽ là lật quyết định người khác mà không ai biết.

- **D-169 · Vết đăng nhập đường Google (T29-2b).** **Quyết gì:** `/auth/google/callback` gọi
  `_safe_auth_event(login, SOURCE_GOOGLE, user.id)` NGAY TRƯỚC `return resp`. **Vì sao đặt cuối:**
  tới dòng đó cookie JWT đã set + state cookie đã dọn, tức phiên coi như cấp xong — đặt sớm hơn thì
  một lỗi phía dưới sẽ để lại vết *"đã đăng nhập"* cho cú đăng nhập KHÔNG thành. BEST-EFFORT y hệt 3
  đường kia (`password`/`otp`/`logout`): sổ vết hỏng KHÔNG được chặn cửa vào hệ. **Không đụng
  state/CSRF.** Đo thật: 2 dòng `google` trong `shb_test` với `user_id` đúng; cú state-lệch và cú
  sổ-vết-hỏng đều để lại **0 dòng** — vết chỉ ghi cái ĐÃ xảy ra. Neo máy: 3 test trong
  `tests/test_auth_events_t292.py` (gồm ca sổ-hỏng-vẫn-đăng-nhập-được + ca CSRF-không-sinh-vết);
  đã kiểm ngược bằng cách GỠ hook → test đỏ đúng chỗ (không phải test tự-xác-nhận).
  **Cách đổi:** xoá 1 dòng ở `router.py`. Đường auth không phụ thuộc dòng này.

- **D-170 · SSE cũng cắt chỉ số cho khách — bịt nốt giới hạn tự khai của T29-3 (T29-3b).**
  **Quyết gì:** stream SSE cắt `data.task.cost` khi người nghe `role == 'customer'`, dùng LẠI
  `metrics_scope` (`scope_sse_event` gọi chính `_strip_task`/`_strip_message` — 1 định nghĩa
  "chỉ số là gì", không chép logic lần 2).
  **Vì sao:** T29-3 tự khai *"đây KHÔNG phải bằng chứng khách không thấy chỉ số ở mọi nơi — SSE là
  đường RIÊNG"*. Đi soát đúng chỗ đó thì **có rò thật**: `emit_task` bắn NGUYÊN row `task_to_dict`,
  trong đó có `cost`; khách xem ca CỦA MÌNH subscribe SSE được (`can_access_conv`). Đo trên `shb`:
  **461/517** task có `cost` thật (vd `{"cost_usd": 0.0307968}`) → con số chi phí chảy tới khách
  theo thời gian thực, đúng thứ REST vừa cắt. Ẩn một đường mà hở đường kia thì lời hứa vẫn sai.
  **CẮT Ở TỪNG KẾT NỐI, KHÔNG cắt lúc `emit()`:** bus fanout theo CA — một event tới MỌI subscriber,
  admin và khách có thể nghe cùng lúc. Cắt lúc emit thì **admin mất số** (đúng cái hỏng mà T29-3 cố
  ý tránh). Chỉ ở mỗi kết nối mới biết vai người nghe. Kèm test **không-mutate**: bus dùng chung 1
  dict, mutate tại chỗ sẽ xoá cost của chính dict admin sắp đọc — hỏng theo thứ tự subscriber, gần
  như không tái hiện được.
  **Dò theo KHOÁ `task` chứ không theo tên `type`:** loại event mới bắn task row tự động được phủ.
  **ĐÃ SOÁT, KHÔNG rò, nên KHÔNG chế thêm code:** `card` · `toolcall` · `thinking` ·
  `approval.pending` · `approval.decided` · `conversation.status` · `chat.delta` · `ping` đều không
  mang chỉ số; `/api/stats/cost` + `/cost-trend` là `require_admin`.
  **Cách đổi:** gỡ 1 lời gọi trong `app/api/sse.py`. Neo máy: `tests/test_sse_metrics_scope_t293b.py`
  (9 test — 7 đơn vị + **2 TÍCH HỢP đọc frame THẬT** từ endpoint, vì test đơn vị chỉ chứng minh HÀM
  đúng chứ không chứng minh endpoint có GỌI nó; đã kiểm ngược bằng cách gỡ wiring → test đỏ).

  **⚠️ ĐÍNH CHÍNH T29-3c (tester bắt — bản đầu của tao SÓT):** entry trên khai *"đã soát: `toolcall`
  KHÔNG mang chỉ số"* — **SAI**. `_emit_toolcall` (`audit_emit.py`) bắn `cost` **PHẲNG ngay trong
  `data`**, không bọc trong row, nên bộ cắt bản đầu (dò khoá `task`/`message`) không thấy → rò
  nguyên vẹn tới khách. Tự kiểm số liệu tester trên `shb`: **5/2846** tool_call có `cost`, và cả 5
  đều là tool **`disburse` — đường TIỀN**. Ít không có nghĩa là nhẹ.
  **VÌ SAO SÓT — đáng ghi hơn cả cái sót:** lời khai "đã soát" dựa trên **ĐỌC MẮT một đoạn
  `audit_emit.py` bị cắt ngắn** (`sed` 48-60, payload còn chạy tiếp tới dòng 61 mới có `cost`), và
  suite không cứu được vì fixture `toolcall` trong test pass-through **thiếu đúng field nguy hiểm**
  — test pass-through XANH trên một mẫu không mang thứ đáng lẽ phải bị cắt (cùng họ D-155
  "mẫu phải lấy từ data thật"). Hai lớp đều hỏng theo cùng một kiểu: **kiểm bằng mẫu tự nghĩ ra.**
  **Fix:** cắt thêm chỉ-số PHẲNG ở top-level `data`. Chọn **RỘNG** (cả `_TASK_METRIC_KEYS`) chứ
  không chỉ `cost` — lý do ĐO ĐƯỢC: quét AST **toàn bộ 23 call-site `emit*`**, tập khoá top-level
  thật là {phieu, card, id, task_id, tool, summary, cost, text, task, status, turn_id, chunk, done,
  full_text} → KHÔNG khoá nghiệp vụ nào đụng `_TASK_METRIC_KEYS` ngoài chính `cost`; lấy rộng đóng
  luôn cửa cho `model`/`duration_ms`/`*_tokens` phẳng mai này mà không cắt nhầm gì hôm nay.
  **RANH GIỚI cố ý — KHÔNG đệ quy vào `card`/`phieu`:** `_card_to_dict` spread `**data` do CHÍNH
  AGENT bơm, nên card khoản vay có thể mang khoá `cost` nghĩa là **phí khoản vay** — nội dung
  nghiệp vụ khách CÓ QUYỀN đọc. Cắt theo tên khoá ở đó là cắt nhầm dữ liệu của khách. Chỉ cắt thứ
  **VỎ tự bắn**: top-level `data`, `task`, `message`.
  **Neo máy (+5 test, tổng 14):** hồi quy `toolcall` cost phẳng · khoá phẳng ngoài `cost` · card
  giữ nguyên nội dung nghiệp vụ · **fixture pass-through TỪ GIỜ BẮT BUỘC mang `cost`** · 2 tích hợp
  frame thật `toolcall` 2 vai. Kiểm ngược: gỡ dòng cắt → 3 test ĐỎ đúng chỗ.

- **D-171 · Khoá sync LAB↔roles phủ thêm phần LỌT-VÀO-CONTEXT: SKILL.md + SCHEMAS (T29-4b).**
  **Quyết gì:** mở rộng `tests/test_lab_sync_lock_legal_retrieval.py` khoá thêm (1) `SKILL.md` từng
  role vs LAB `skills/<r>/SKILL.md`, (2) `SCHEMAS` từng labpack vs LAB `tools/server.py`, (3)
  `SCHEMAS_RETRIEVAL` vs LAB `functions/retrieval.py`. Trước đó khoá **cố ý** bỏ qua cả khối
  `REGISTRY/SCHEMAS/ANNOTATIONS` — đúng cho REGISTRY/ANNOTATIONS, sai cho SCHEMAS.
  **TIÊU CHÍ ALLOWLIST (architect chốt — thay tiêu chí "ai-sở-hữu"):** câu hỏi DUY NHẤT cho mỗi
  chuỗi là ***"cái này có LỌT VÀO CONTEXT của agent không?"*** Lọt → KHOÁ (`mô tả` tool, tên tham
  số, `default`, `values`, `desc`, câu dặn khi-nào-KHÔNG-dùng, **toàn bộ SKILL.md** vì nó CHÍNH LÀ
  prompt). Không lọt → allowlist (`readOnlyHint`…, thứ tự key, tên biến nội bộ, import path-adapt,
  plumbing mount). Tiêu chí ghi thành comment NGAY ĐẦU phần allowlist trong test — kiểm được bằng mắt.
  **TRÌNH TỰ QUÉT → DỌN → BẬT (architect chốt), và quét ĐÚNG là không chỉ 1 chỗ:** viết máy quét
  `scripts/scan_lab_context_drift.py` (chỉ IN, không fail, không sửa) chạy trước. **Quét ra
  6 mục lệch**, không phải 1:
    · `SKILL.md` × 4 role — chênh đúng brand D-61 (`ngân hàng SHB` → `BANK Digital`) + 3 dòng
      comment D-61/T12-4(D-65a). → **ALLOWLIST** bằng phép thay ĐÍCH DANH + khớp NGUYÊN VĂN 3 dòng
      comment; mọi khác biệt khác trên chính dòng đó vẫn làm khoá ĐỎ. KHÔNG sync ngược (đổi tên
      ngân hàng trong LAB là sai chiều).
    · `SCHEMAS::credit` 2 field (`credit_assess.mô tả` thiếu đoạn *"server TỰ tra employment_records
      → không có bản ghi xác minh còn hiệu lực thì KHÔNG trả eligible"*, và `income_override_vnd.desc`
      còn dặn kiểu cũ). → **ĐÃ DỌN**: sync sang LAB `tools/server.py`. An toàn vì đoạn credit trong
      labpack đang byte-identical với LAB (khoá `test_f2_credit_section_byte_identical_lab` xanh) —
      tức mô tả mới nói ĐÚNG hành vi mà hàm LAB cũng đang có; LAB chỉ đang mô tả THIẾU chính nó.
    · `SCHEMAS::operations` — `ops_my_applications` có ở roles, **vắng hẳn** ở LAB `server.py`
      (không REGISTRY, không ANNOTATIONS, không SCHEMAS) dù LAB **CÓ hàm** trong
      `functions/operations.py`. `git log -S` không thấy hàm trong lịch sử → nó sinh ở working-tree
      đợt build này: nghi thức LAB-first làm DỞ GIỮA CHỪNG (viết hàm vào LAB, quên nối server).
      → **WAIVER CÓ HẠN**, không tự nối: nối = THÊM TOOL vào bộ mà agent LAB nhìn thấy → đổi mặt
      bằng certify của 5 skill. Đó là quyết định architect, không phải của người viết test.
      **Điều kiện xét lại: trước lần dùng LAB để certify kế tiếp**; kết cục phải là MỘT trong hai —
      (a) nối vào LAB rồi XOÁ waiver, hoặc (b) tuyên bố tool prod-only + ghi DECISIONS.
      *(Cần architect duyệt để vào sổ waiver `sprints/end_sprint_29.md` theo §6b.)*
  **KHOÁ CÓ RĂNG, ĐÃ CHỨNG MINH (bài học đồ-trang-trí T28-10):** 2 test tự gieo drift GIẢ vào ĐÚNG
  hàm mà test thật đang gọi — sửa LUẬT trong SKILL.md · thêm comment lạ · đổi `mô tả` tool · THÊM
  THAM SỐ (đúng cú T29-4 đã lọt) · tool có-ở-roles-vắng-ở-LAB (đúng cú `ops_my_applications`) đều
  phải làm khoá ĐỎ; còn `readOnlyHint` (không lọt context) phải KHÔNG làm đỏ.
  **Waiver tự canh:** `test_schema_waiver_is_still_really_deviating` bắt XOÁ waiver ngay khi mục đó
  hết lệch — allowlist thừa nguy hiểm hơn allowlist thiếu, vì nó XANH.
  **Cách đổi:** sửa `_SKILL_ROLES`/`_ALLOWED_SKILL_COMMENTS`/`_SCHEMA_WAIVER` trong file test.

- **D-172 · `ops_my_applications` nối vào LAB — waiver ĐÓNG bằng DỌN, và lòi ra lỗ BỘ ĐỀ (T29-4c).**
  **Quyết gì:** architect chọn hướng (a) — nối `ops_my_applications` vào LAB `tools/server.py` đủ
  **3 chỗ** (import + REGISTRY + ANNOTATIONS + SCHEMAS), mô tả lấy **NGUYÊN VĂN** bản `roles` (một
  sự thật duy nhất, không tự chế lời lần hai). Khoá sync xanh → **XOÁ waiver**; `_SCHEMA_WAIVER` để
  RỖNG có ý: ghi lại rằng đường đóng waiver đúng là *dọn cho hết lệch*, không phải *nới khoá cho qua*.
  **PHÁT HIỆN LỚN HƠN CẢ CÁI TOOL — trả lời câu hỏi ngược trước khi nối (đúng thứ tự architect ra):**
  quét **22 ca** bộ đề vai operations (`keys/operations-test-locked-de.json` 7 ca +
  `operations-train-de.json` 15 ca): **0 ca chạm luồng "khách tự xem hồ sơ mình"**.
  · 7/7 ca khoá đều **đã biết sẵn `application_id`** — tức đã bỏ qua đúng cái tiền đề khiến
    `ops_my_applications` tồn tại (khách KHÔNG biết mã hồ sơ);
  · 7/7 giọng **nhân viên ngân hàng** ("em", "chị", "sếp em"), **0 ca persona khách**;
  · tool xuất hiện trong đề: chỉ `ops_app_get`/`ops_disburse`/`ops_plan` — **`ops_my_applications`
    không xuất hiện lần nào ở cả 2 bộ**;
  · 2 ca train không có `application_id` (OP-T09/T10) là ca **tra wiki**, vẫn giọng nhân viên.
  → Kết luận theo đúng nhánh architect nêu: **bộ đề KHÔNG PHỦ luồng khách**, và cái này **đắt hơn
  thiếu-tool** — "operations certified" bấy lâu **không nói gì** về luồng khách tự tra hồ sơ.
  **HỆ QUẢ CHO BƯỚC ĐO LẠI (nói TRƯỚC khi chạy, không phải sau):** thêm tool mà **0 ca chạm tới nó**
  thì chạy lại bộ đề khoá gần như chắc chắn ra **kết quả y hệt** — và nếu pass 100% thì đó **KHÔNG
  phải bằng chứng tool ổn**, mà là bằng chứng đề không với tới nó (đúng cảnh báo "pass 100% ngay →
  NGỜ ĐỀ"). Muốn đo THẬT phải **đúc ca MỚI** cho luồng khách (đề cũ đã cháy vì từng làm trọng tài).
  **Cách đổi:** gỡ 4 chỗ `ops_my_applications` khỏi LAB `server.py` (khoá sẽ ĐỎ đúng chỗ).

- **D-174 · Card `document` trích dẫn qua `sources`, không qua lời văn — và bug nằm TRONG lời dặn (T30-1).**
  **Quyết gì:** sửa lời dặn ở **3 tầng** để tờ trình `type='document'` đặt trích dẫn vào field
  `sources` TOP-LEVEL, và `content` viết cho NGƯỜI ĐỌC CUỐI (không tên tool / enum thô / id nội bộ).
  **KHÔNG hậu-xử-lý lời văn agent ở VỎ/FE** (SPEC §15) — chỉ sửa lời dặn + chỉ đúng field sẵn có.
  **Lỗi:** E2E 25/8, card document (thứ ĐẦU TIÊN khách thấy sau thẩm định) ra thẳng mặt khách với
  `"Nguồn: credit_assess, credit_cic_get, cust_get"`, `"Lane: YELLOW"`, `"(vehicle_purchase)"`,
  `"Assessment ID 250"`, và **không có field `sources`** nào.
  **CHẨN ĐOÁN LẠI — 2 chỗ khác dispatch, đều đo được:**
  · **Sai TẦNG:** card lỗi `task_id IS NULL` ⇒ do **MAIN** bắn, không phải sub. Đếm cả bảng:
    **203/213** card document là của MAIN (sub: credit 5 · operations 3 · products 1 · legal 1).
    Sửa `roles/credit|legal/SKILL.md` là cần nhưng chạm 6/213 — KHÔNG chạm card đã fail.
  · **Sai HỌ LỖI:** không phải "thiếu lời dặn" mà là **BUG TRONG LỜI DẶN**. `MAIN_SKILL` dạy nguyên
    văn `content: "<nội dung, trích số + nguồn>"` — **agent TUÂN LỆNH**, không hề quên. (Title mẫu
    `"Thẩm định khách C001"` còn dạy đưa mã khách vào tiêu đề.) Khác biệt này quyết định chỗ sửa:
    thiếu-lời-dặn thì thêm dặn, còn dặn-sai thì phải GỠ câu sai — thêm dặn chồng lên câu sai vô ích.
  **Cơ chế thì vốn ĐÚNG (verify tận nơi, không tin mô tả):** `present` cho qua field top-level
  (`_VO_OWNED` chỉ chặn id/conv_id/task_id/ts) → FE `collectSources()` gom **cả** `item.source`
  **lẫn** `card.sources` → `CitationChip` dịch qua glossary (**22/22** tool có nhãn). Thiếu mỗi lời dặn.
  **Chỗ hở ở SKILL labpack cũng cùng kiểu:** luật 12 nói *"nguồn đã có sẵn ở pill trên card"* —
  **đúng với `metric`** (source per-item), **SAI với `document`** nếu không truyền `sources`. Agent
  gõ "Nguồn: X" vì **tiền đề của luật không đúng cho loại card nó đang dùng** — đã sửa đúng câu đó
  + nói rõ luật áp cho CẢ chữ trên card. (LAB-first: sửa nguồn LAB → sync; khoá D-171 xanh, KHÔNG
  nới allowlist vì chỉ sửa prose sẵn có.)
  **3 tầng đã sửa:** (1) mô tả tool `present` — trích dẫn theo TYPE, kèm hệ quả thật *"không truyền
  `sources` thì card ra KHÔNG có chip"* (D-159: nói đúng mức cơ chế, để agent hiểu vì sao phải
  truyền thay vì tự bù bằng cách gõ vào văn); (2) `MAIN_SKILL` (VỎ tự viết, không đụng LAB);
  (3) SKILL labpack credit+legal + 2 mục vào `roles/credit/SKILL.present.md` (file VỎ D-36, append
  SAU CÙNG = chỉ dẫn gần nhất, mà nó chỉ dạy `metric`, im lặng về `document`).
  **ĐO SAU FIX (repro thật, 2 lần vì LLM không tất định):** cả 2 lần **PASS** — có `sources`
  (5 tool / 4 tool), content **0 tên tool · 0 enum thô · 0 id nội bộ**. Negative control: chấm lại
  **card lỗi gốc** bằng CÙNG thước → vẫn **ĐỎ 8 chỗ** (thước siết đúng luật, không phải nới cho qua).
  **Neo máy:** `tests/test_present_document_citation_t301.py` (6 test TẤT ĐỊNH khoá nội dung prompt,
  không cần LLM) — chạy lần đầu ĐỎ vì bắt được **chỗ thứ hai người viết bỏ sót** (`MAIN_SKILL` còn
  một câu "trích số + nguồn" nữa ở mục khác). **Cách đổi:** sửa lại chữ trong 3 file lời dặn.
  **Ghi để architect soi (đổi-prompt-agent):** đây chỉ thêm/sửa hướng dẫn **TRÌNH BÀY**, KHÔNG đổi
  luật nghiệp vụ, KHÔNG đổi bộ tool. Nhưng nó CÓ đổi mặt bằng prompt của credit/legal như vụ
  `ops_my_applications` — nếu certify lại thì đây là biến số cần biết.


- **D-173 · Cửa khách FAIL-CLOSED cho nhãn tool: chưa có nhãn Việt duyệt → ẨN dòng, không hiện tên
  thô, không tự chế chữ** (T30-1 cụm FE, 25/8; FAIL từ E2E phần 1 S30) — **quyết gì:**
  `toolLabel()` fallback `?? raw` là fail-OPEN — đúng cho cửa ngân hàng (N3 vỏ-mù, RM thà thấy tên
  thô hơn khoảng trắng), nhưng là chính cái rò ở cửa khách (khách thấy `present_form`, badge "MCP").
  Giải: GIỮ `toolLabel` nguyên (không đổi hành vi cửa ngân hàng), thêm `hasToolLabel`/
  `customerToolText` cho call-site hướng-ra-khách hỏi-trước-mới-hiện; áp ở TraceBlock + ticker +
  bong bóng lobby 3D + SubAgentView (khách: nhãn Việt, ẩn JSON tham số/kết quả; kết-quả-hiện-được
  phân biệt bằng KIỂU dữ liệu `typeof reason === 'string'`, không đoán nội dung). Ca mọi-bước-bị-ẩn
  dùng câu team-lead cấp: "Chi tiết các bước xử lý nội bộ không hiển thị với tài khoản khách hàng."
  **3 nhãn mới cấp** (nguyên văn, khoá bằng test chống sửa lặng lẽ): present_form="Mở biểu mẫu hồ
  sơ" · purpose_resolve="Xác định mục đích vay" · ops_my_applications="Tra cứu hồ sơ vay của quý
  khách". **Cách đổi:** thêm nhãn = thêm dòng TOOL_LABEL (chữ qua team-lead); muốn khách thấy tên
  thô thì đọc lại FAIL T30-1 trước. Neo: glossary/TraceBlock/SubAgentView tests (sabotage 4 chiều).

- **D-175 · `restart-server.sh` canonical-hoá: :8888, DEV_SKIP_AUTH không-bao-giờ-mặc-định, tự mang
  env sống (T30-3).** **Quyết gì:** viết lại script restart theo đúng lệnh canonical CLAUDE.md §1
  (D-38/D-74): `:8888` · `--reload` · `--timeout-graceful-shutdown 5`.
  **Vì sao:** bản cũ là **DI TÍCH thời trước D-74** và **nói SAI về chính hệ** — đúng lớp lỗi
  "hệ tự mô tả sai về mình". Chạy nó gây 3 hậu quả, cả 3 đều ÂM THẦM:
  (1) dựng **:8000** trong khi cửa thật là **:8888** → "restart xong" mà server đang phục vụ vẫn là
  bản cũ, người đo tin vào kết quả của một tiến trình khác; (2) **không mang `FIXED_OTP_ACCOUNTS`**
  — biến này KHÔNG nằm trong `.env`, chỉ sống trong tiến trình, nên **kill là mất vĩnh viễn**, OTP
  demo chết (đội đã ăn đúng blocker này một lần); (3) **mặc định `DEV_SKIP_AUTH=1`** → **mọi request
  thành admin** (D-39) mà không ai bấm gì. Cái (3) nguy nhất: hệ vẫn "chạy", chỉ là **không còn auth**.
  **3 luật bản mới:** (A) lệnh start lấy nguyên văn canonical — lệch là bug, không phải chi tiết;
  (B) `DEV_SKIP_AUTH` **không bao giờ mặc định, không bao giờ được mang tự động** từ tiến trình cũ —
  ai cần phải truyền tường minh, và script in cảnh báo đỏ + dừng 3s; (C) chụp `/proc/<pid>/environ`
  **TRƯỚC** kill (D-157) rồi **mang lại** biến app đang sống.
  **Mang env: derive từ SOURCE, không gõ tay** (gõ tay chính là nguồn drift kế tiếp). Ưu tiên giá
  trị shell gọi > giá trị cũ (không đè bản mới bằng bản cũ).
  ⚠️ **Giới hạn khai đúng mức (D-159):** phép derive bắt 3 khuôn — `os.environ.get("X")` ·
  `os.getenv("X")` · `_env_bool("X")`. Biến đọc qua helper KHÁC sẽ **không** được mang; thêm helper
  thì phải thêm khuôn. *(Bản đầu của chính task này chỉ grep 1 khuôn theo DÒNG → trượt
  `GOOGLE_OAUTH_REDIRECT_URI` (khai xuống dòng) và **cả 4 biến đi qua `_env_bool`** gồm chính
  `DEV_SKIP_AUTH`. Sửa bằng python quét cả file: 22 → **27** biến. Bài học: "tự cập nhật" là một
  LỜI HỨA — phải đo xem nó phủ tới đâu trước khi viết ra.)*
  **Kill: soát bằng `ss`, không tin `pkill`** — cmdline reload-worker KHÔNG chứa chữ "uvicorn" nên
  pattern trượt nó; pkill báo sạch mà port vẫn bị giữ (án worker mồ côi). Còn giữ port sau kill -9 →
  **DỪNG, không dựng chồng**.
  **Soát ca live trước kill** (giữ từ bản cũ, nói rõ hậu quả hơn): restart giết subagent in-flight →
  task `failed` reason `server restart`, người đang đo phải đo lại từ đầu.
  **Đo:** `bash -n` sạch; khối derive chạy thật ra 27 biến; 3 tính chất an toàn test bằng snapshot
  giả — `FIXED_OTP_ACCOUNTS` **được mang** · `DEV_SKIP_AUTH` **không bị mang** · biến shell mới
  **không bị đè** bằng bản cũ. **Chưa chạy end-to-end** (sẽ giết server tester đang dùng) — cú chạy
  thật đầu tiên là lần restart doorbell, có người trực.
  **Cách đổi:** sửa `PORT`/lệnh start trong script.

  **THÊM (T30-3b — mục preflight `so-script-vs-canonical`, team-lead duyệt):** đọc lệnh CANONICAL từ
  **CLAUDE.md §1** (nguồn sự thật) rồi so với `restart-server.sh` — **không gõ cứng `8888`** trong
  check, vì gõ cứng thì chính mục check thành chỗ drift thứ ba. Parser đọc khối backtick **trải
  nhiều dòng** (lệnh canonical xuống dòng giữa chừng — parser-theo-dòng trượt đúng chỗ đó, đã dính
  một lần trong cùng ngày). Bắt 4 kiểu lệch: PORT lệch · thiếu cờ canonical · `--reload` mà thiếu
  `--timeout-graceful-shutdown` (D-74: cặp đi liền, tách ra là wedge server) · **không tìm thấy
  canonical trong CLAUDE.md** — phải NÓI RÕ, vì im lặng nghĩa là xoá lệnh khỏi CLAUDE.md thì check
  tự xanh vĩnh viễn.
  **Chứng minh ĐỎ ĐƯỢC (T28-10):** 6 test `tests/test_preflight_canonical_drift_t303b.py` bơm drift
  giả vào ĐÚNG hàm preflight gọi, gồm 1 test kiểm mục mới **đã được nối vào `main()`** (bẫy
  `check_fixed_otp_env`: viết xong quên nối → bảng vẫn xanh). Đo: mục máy-kiểm 8 → **9**, bảng
  `9/9 PASS`.
  **Phát hiện kèm — do CHÍNH TAO gây, đã sửa:** mục `Khoá LAB` đang **ĐỎ** vì `LOCK_EXPECTED=17`
  trong khi thực tế **29** test (tất cả đều PASS — khoá lành, chỉ con số ghim là cũ). Delta +12 khớp
  **chính xác** phần T29-4b tao thêm vào `test_lab_sync_lock_legal_retrieval.py` (2 → 14 test).
  Preflight đỏ từ lúc đó mà **không ai thấy, vì preflight KHÔNG nằm trong suite** → bài học: check
  ngoài suite chỉ đỏ khi có người bấm; thêm test vào file khoá thì phải bấm preflight.
  **ĐÃ ĐỔI (team-lead duyệt):** `LOCK_EXPECTED` thành **ngưỡng SÀN (`>=`)** — rủi ro cần canh là
  *ai đó XOÁ khoá* (sàn vẫn bắt), còn đẳng thức kêu cả khi THÊM khoá hợp lệ → treadmill, đúng cái
  vừa xảy ra. Thông điệp fail đổi theo: *"pass N < SÀN — nghi có khoá bị GỠ"*.
  **Dòng cho runbook:** *thêm test vào file khoá thì BẤM PREFLIGHT* — preflight không nằm trong
  suite nên nó là **check ngủ**: chỉ đỏ khi có người bấm.

  **THÊM (T30-3c — 2 lỗi tester bắt khi soi cú restart thật):**
  **(1) Máy quét env TRƯỢT `SHB_DOORBELL_URL`** — `doorbell.py` đọc qua **hằng số có tên**
  (`_URL_ENV = "SHB_DOORBELL_URL"` rồi `os.environ.get(_URL_ENV)`), regex chỉ khớp literal ngay sau
  `.get(` nên không thấy. Nghĩa là: lần restart sau chỉ gõ `scripts/restart-server.sh` trần thì
  **chuông TẮT ÂM THẦM** — đúng lớp lỗi script này viết ra để triệt, và nó nằm trong vùng mù của
  chính script. **Chọn sửa MÁY QUÉT, không sửa `doorbell.py`:** tester đề xuất đổi thành literal cho
  khớp tiền lệ `SHB_EMBED_ORIGINS` (rẻ, đúng), nhưng `_URL_ENV` là hằng-số-có-tên = thực hành TỐT;
  bắt codebase gõ literal cho vừa regex là **để đuôi vẫy chó**, và chỉ vá 1 biến chứ không vá lớp.
  Đổi sang **AST**: resolve `Name` → hằng chuỗi module-level. Đo: **22 → 27 → 31** biến, và
  `SHB_DOORBELL_URL` giờ bắt được. ⚠️ Giới hạn còn lại (khai đúng mức): tên biến dựng ĐỘNG lúc chạy
  (nối chuỗi/f-string/đọc dict) vẫn không dò được — đừng khai báo env kiểu đó.
  **(2) `tower_url` của chuông trỏ cổng chết** — `http://localhost:5173/tower/...`: sai CẢ port
  (5173 ≠ **5555** canonical) LẪN host (`localhost` ≠ `127.0.0.1`, D-151 — vite bind IPv4-only).
  Không chặn giao dịch, nhưng hỏng **đúng tính năng chuông sinh ra để làm**: bấm-link-đi-duyệt.
  Sửa default `app_url()` **và** `FRONTEND_URL` (cùng họ, tìm ra khi sweep — `FRONTEND_URL` là URL
  **redirect trình duyệt** sau callback Google, sai port là khách rơi vào cổng chết sau khi đăng
  nhập xong; comment cũ *"cookie theo host, không phân biệt port → localhost OK"* đúng về cookie
  nhưng đó không phải toàn bộ việc). PROD set env tường minh nên đổi default chỉ chạm dev/test.
  **KHÔNG sửa `GOOGLE_OAUTH_REDIRECT_URI`** (default còn `localhost:**8000**`, cùng họ drift): nó là
  **hợp đồng với hệ NGOÀI** (Google Console) — đổi phía mình mà Console đăng ký khác là gãy đăng
  nhập. Cửa external/one-way → báo, không tự quyết.
  **KHÔNG sửa `.env`**: nó đang có `APP_URL=<domain PROD>` — dùng chung file env prod cho phiên dev
  local là vấn đề VẬN HÀNH, đề nghị tách `APP_URL` dev riêng; không phải việc của code.
  **Neo máy:** 2 test trong `tests/test_preflight_canonical_drift_t303b.py` — port kỳ vọng **DERIVE
  từ CLAUDE.md §1** (`--port 5555 --strictPort`), không gõ cứng, để chính test không thành chỗ drift kế.
  **Bẫy gặp khi kiểm ngược (ghi để người sau đỡ mất 15 phút):** khôi phục file bằng `cp` làm mtime
  source **trùng khít** mtime `.pyc` → Python tin **bytecode CŨ**, `inspect.getsource` in ra code MỚI
  mà hàm chạy vẫn code CŨ. Test đỏ sau khi đã khôi phục đúng. Dùng `sed` sửa 2 chiều thay `cp`, hoặc
  dọn `__pycache__` trước khi kết luận.
