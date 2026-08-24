# Sprint 20 — Plan

**Objective:** Routing **per-ROLE**: mỗi phòng ban (credit/legal/products/operations) có thể chạy
provider/model RIÊNG, config được không đụng code — mở đường cho tương lai "mỗi role một model
train riêng / mức chi phí riêng" (lệnh user 24/8). Ví dụ đích: credit chạy model tinh (thẩm định
khó nhất), products chạy model rẻ (gợi ý gói), legal chạy model on-prem `local` (chủ quyền dữ
liệu pháp lý) — trong CÙNG một ca.

**Theme:** Thêm đúng MỘT chiều (role) vào ma trận routing có sẵn — không phát minh hệ config mới.

**Baseline test count:** 600 BE / 336 FE (tại kickoff 24/8 — sau T21-1 + leak-fix FE).

---

## Hiện trạng — cái gì ĐÃ CÓ (đọc code 24/8, không đoán)

Ma trận routing hiện tại có 3 chiều, THIẾU chiều role:

| Chiều | Cơ chế | Ở đâu |
|---|---|---|
| Server default | `SHB_PROVIDER` env → `effective_default()` | `providers.py` (D-45) |
| Per-conversation | `conv.provider` + `conv.model` (UI ModelSelect per-turn) | D-45b (c), S15 |
| Per-provider sub | `sub_model:` trong `providers.yaml` (vd wrap → `gpt-5.4-mini`) | D-45b, fix sub-chết-câm |
| **Per-ROLE** | **❌ CHƯA CÓ** — `SUB_MODEL = "haiku"` là hằng chung mọi role | `main_session.py:38` |

Seam đã mở sẵn: `_build_sub_options(task, provider_env, model)` NHẬN model/env từ ngoài;
`run_sub_turn` đang resolve qua `conv_provider_env`/`conv_sub_model` rồi truyền vào — chỉ cần
thay 2 dòng resolve, không đụng cấu trúc.

## Thiết kế (architect chốt — implementer không tự chế)

### Config đặt ở đâu: providers.yaml (bền) + env (thí nghiệm nhanh) — KHÔNG file mới

**Lớp bền** — thêm section top-level vào `configs/providers.yaml`:
```yaml
# Per-ROLE routing (S20): role nào KHÔNG khai = đi chain cũ (conv provider → sub_model → haiku).
# provider PHẢI tồn tại trong registry trên — sai tên → server KHÔNG BOOT (validate startup).
# KHUYẾN NGHỊ khai CẢ CẶP provider+model — khai provider trần thì model rơi về sub_model của
# provider đó (thiếu nốt → SUB_MODEL haiku alias, có thể 502 với provider ngoài nhà Claude —
# đúng bệnh wrap T12-5 đã trả giá).
role_models:
  # credit:   {provider: claude-cli, model: sonnet}    # ví dụ: thẩm định = model tinh
  # products: {provider: zai,        model: glm-4.5-flash}  # gợi ý gói = rẻ
  # legal:    {provider: local,      model: "qwen3:8b"}     # pháp lý = on-prem
```
**Lớp env** (đè yaml, cho thí nghiệm không sửa file):
`SHB_ROLE_PROVIDER_CREDIT` / `SHB_ROLE_MODEL_CREDIT` (uppercase tên role).

Vì sao không đặt trong `roles/<role>/`: routing là việc VỎ (chạy bằng gì), `roles/` là việc LAB
(nghiệp vụ là gì) — trộn vào là mời drift qua ranh N1. Vì sao không file config mới: providers.yaml
đã là nguồn sự thật routing duy nhất (D-45), thêm file thứ hai = hai nguồn sự thật.

### Chuỗi ưu tiên (cụ thể-thắng-chung, từng chiều một)

**Model cho sub của role R, conv provider P:**
1. env `SHB_ROLE_MODEL_<R>`
2. yaml `role_models.<R>.model`
3. `sub_model:` của provider ĐANG DÙNG (chain cũ D-45b — provider đang dùng = kết quả bước
   provider bên dưới, KHÔNG phải luôn là P)
4. `SUB_MODEL` (haiku)

**Provider (→ env SDK) cho sub của role R:**
1. env `SHB_ROLE_PROVIDER_<R>`
2. yaml `role_models.<R>.provider`
3. `conv.provider` (D-45b (c) — giữ nguyên cho role không khai)
4. server effective default

**Luật CẶP (chống bệnh 502-wrap):** resolve provider TRƯỚC, rồi model — bước 3 của model đọc
`sub_model` của provider VỪA RESOLVE (không phải của conv provider). Một hàm trả CẢ CẶP để không
bao giờ lệch nửa: 
`role_sub_route(role, conv_provider) -> (provider_env: dict, model: str|None, source: str)` — 
`source` = chuỗi debug ("env-role"/"yaml-role"/"conv"/"default") đưa vào log + task metrics.

### Validation lúc BOOT (học D-100: refuse, không warning)
- `role_models` chứa provider KHÔNG có trong registry → **raise lúc startup, không boot**, message
  chỉ rõ role nào/tên gì. Env `SHB_ROLE_PROVIDER_*` sai tên → raise Ở LẦN DISPATCH ĐẦU fail-loud
  (env đổi runtime được, không validate boot kịp — nhưng KHÔNG được rơi lặng về default).
- Tên role lạ trong `role_models` (gõ nhầm `credti`) → boot-warning + BỎ QUA entry (không raise —
  role list là động theo `roles/`, không hardcode; nhưng phải NHÌN THẤY).
- Model string KHÔNG validate (provider ngoài nhận tên tuỳ ý — đúng khẩu vị hiện tại).

### Ranh giới an toàn
- **MAIN không đổi** — MAIN đã có per-conv model (S15), không phải "role".
- Role không khai gì → hành vi **byte-for-byte như hôm nay** (chain cũ nguyên vẹn) — mặc định
  rỗng, tính năng tắt, giống khẩu vị FIXED_OTP_ACCOUNTS.
- Metrics per-task (T16-1) ĐÃ ghi model thật từ ResultMessage → bằng chứng route nào chạy nằm
  sẵn trong `tasks.cost/model`, thêm `route_source` vào metrics để đọc được "vì sao model này".
- ⚠️ Ghi vào docs: đổi role model làm **bench/eval baseline hết so sánh được** (REPORT S17 chạy
  1 model; ai bật role_models rồi đo phải ghi rõ config trong báo cáo — bài học errata 24/8).

---

## Tasks

### T20-1 — `role_sub_route` trong providers.py + validation boot
- **Assignee:** backend
- **Mô tả:** Hàm resolve cặp (env, model, source) theo chuỗi ưu tiên trên + parse section
  `role_models` + validate startup. Style khớp 3 hàm resolve hiện có (reload mỗi lần, log rõ).
- **Dependency:** none
- **Verification:** unit test ≥8: env đè yaml · yaml đè conv · conv đè default · cặp-không-lệch
  (role khai provider=wrap trần → model = `gpt-5.4-mini` của wrap, KHÔNG phải haiku) · provider
  sai tên trong yaml → raise boot · role gõ nhầm → warning + bỏ qua · env provider sai → fail-loud
  lần resolve đầu · không khai gì → (conv_env, conv_sub_model, "conv") y hệt chain cũ.

### T20-2 — nối `run_sub_turn` + metrics + docs
- **Assignee:** backend (dep T20-1)
- **Mô tả:** Thay 2 dòng resolve trong `run_sub_turn` bằng `role_sub_route(task.role, _cprov)`;
  `route_source` vào `save_task_metrics`; cập nhật `providers.yaml` (section mẫu comment như
  trên) + `.env.example` + 1 đoạn README.
- **Verification:** integration: conv provider=claude-cli + env `SHB_ROLE_MODEL_CREDIT=sonnet` →
  task credit build options model=sonnet, task legal CÙNG CONV vẫn haiku (2 role 2 model trong 1
  conv — đúng đích đề bài) · bỏ env → cả hai như cũ (0 đổi hành vi mặc định).

### T20-3 — tester: live mixed-provider
- **Assignee:** tester (dep T20-2)
- **Verification:** 1 ca thật trên `:8888`: role products route sang zai (yaml), 3 role kia giữ
  claude-cli → chuỗi D-52 chạy trọn, card products vẫn render đúng, `tasks` metrics ghi đúng
  model/provider từng task (query DB đối chiếu), 0 lỗi 502/hang. Kèm 1 ca config SAI (provider
  không tồn tại trong yaml) → server từ chối boot với message rõ (test trên instance phụ/hàm
  validate trực tiếp — KHÔNG đụng server live).
  **+ CHI PHÍ/LATENCY per-role phải ĐỌC ĐƯỢC (team-lead, 24/8):** từ ca mixed-provider trên,
  trình bảng `role | model | provider | tokens | cost_usd | duration_ms` query từ `tasks` metrics
  (đường D-85/T16-1 có sẵn — task này KHÔNG build gì thêm, chỉ CHỨNG MINH số hiện ra đúng chỗ).
  Lý do tồn tại của S20 là "mỗi role một model" → câu hỏi đầu tiên của người vận hành là "role
  nào đắt/chậm bao nhiêu" — nếu bảng này không query ra được thì S20 chưa xong việc. Nhắc caveat
  có sẵn: `cost_usd` SDK tính theo giá Anthropic — KHÔNG TIN với provider ngoài (note
  providers.yaml), bảng phải ghi rõ cột cost chỉ tin được cho claude-cli/anthropic.

## Không làm trong sprint này
- ❌ UI chọn model per-role (FE) — config file/env đủ cho giai đoạn này; UI là sprint riêng nếu cần.
- ❌ Per-role cho MAIN — MAIN không phải role.
- ❌ Per-role max_turns/timeout/budget — cùng khuôn nhưng scope riêng, thêm sau 1 dòng nếu cần
  (thiết kế `role_models` entry là dict mở, thêm key không phá schema).
- ❌ Hot-reload role_models giữa phiên — `providers.reload()` mỗi resolve ĐÃ cho sửa yaml không
  restart (trừ validation boot); không thêm cơ chế watch.

<!-- Kickoff append khi đến lượt. -->

---

## Kickoff — 2026-08-24 (user lệnh "kích luôn" — chạy SONG SONG đuôi S21)

**Drift since plan:** (1) Chuỗi ưu tiên/hàm resolve GIỮ NGUYÊN như thiết kế — code đã đọc lại,
seam `_build_sub_options(task, env, model)` vẫn đúng chỗ; (2) S21 T21-2 (tester) ĐANG ĐO trên
`:8888` → **ràng buộc lease D-107: backend-2 build S20 trong GIT WORKTREE RIÊNG** (tiền lệ bench
S17) — cây chính CẤM save vào `backend/app/**` tới khi tester nhả; unit test chạy trong worktree
với `shb_test` (tester đo trên `shb` live — không đụng nhau); T20-2 integration + merge về cây
chính + T20-3 live chạy SAU khi tester xong. (3) Baseline 600/336.

**Plan revisions:** none — 3 task nguyên trạng (T20-3 đã có yêu cầu bảng cost/latency per-role
của team-lead từ trước kickoff).

**Final task list:**
- T20-1 → backend-2 (worktree) — `role_sub_route` + validate boot, ≥8 unit
- T20-2 → backend-2 (worktree → merge khi lease nhả) — nối run_sub_turn + metrics + docs
- T20-3 → tester (SAU T21-2 + merge) — live mixed-provider + bảng role|model|cost|duration
