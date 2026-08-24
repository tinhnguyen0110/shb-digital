# Sprint 20 — Sổ đóng (24/8/2026) — PER-ROLE ROUTING

**Verdict: ĐÓNG THÀNH CÔNG.** Ma trận routing thêm đúng MỘT chiều (role) — mỗi phòng ban chạy
được provider/model riêng trong CÙNG một ca, config không đụng code, role không khai =
byte-for-byte như cũ. Build SONG SONG đuôi S21 qua git worktree (D-107 giữ trọn — cây chính
0 lần bị save khi tester đang đo).

## 1. Đã ship

| Task | Commit | Nội dung |
|---|---|---|
| T20-1 | `7cb909a` | `role_sub_route(role, conv_provider) -> (env, model, source)` — luật CẶP (provider chốt TRƯỚC, model đọc `sub_model` của provider VỪA chốt — chống 502-wrap T12-5) · env `SHB_ROLE_{PROVIDER,MODEL}_<ROLE>` > yaml `role_models:` > conv > default · boot-refuse provider sai tên (raise lúc import, học D-100) · role gõ nhầm → warning+skip · `_known_role_names()` động theo `roles/`, không hardcode. +10 unit |
| T20-2 | `6f63d59` | `run_sub_turn` thay 2 dòng resolve bằng 1 hàm cặp · `route_source` vào metrics (jsonb `cost`) + `log_turn` · docs providers.yaml/.env.example/README (kèm caveat bench-baseline). +2 integration (chặn trước SDK, tiền lệ `test_orch_invariant`) |
| merge | `3f0c0e7` | branch `s20-routing` → master; suite chạy lại độc lập CẢ 2 cây |

**Test: 600 → 612 BE** (+12, architect tự chạy lại ở worktree LẪN cây chính sau merge). Ruff
check + format sạch. FE không đổi (336).

## 2. T20-3 — live mixed-provider: PASS trọn (tester, architect spot-check DB khớp từng số)

Conv `b06a6b54…` (C908, vay 150tr mua xe máy): **Credit → Legal → Products chạy TRỌN**, card
gói render đúng, 0 lỗi 502/hang. DB `tasks` — bằng chứng route per-role SỐNG:

| role | model (THẬT từ ResultMessage) | route_source | duration_ms | cost_usd |
|---|---|---|---|---|
| credit | claude-haiku-4-5 | `conv` | 39.447 | $0.0323 ✅ tin |
| legal | claude-haiku-4-5 | `conv` | 83.552 | $0.0729 ✅ tin |
| **products** | **glm-4.5-flash** | **`yaml-role`** | 74.373 | $0.1401 ⚠️ KHÔNG TIN (SDK tính giá Anthropic — caveat đã ghi yaml/README) |

Config-SAI verify 2 LỚP: test có sẵn PASS + tester TỰ viết script import module thật với yaml
độc → **raise ngay lúc import** (đúng cơ chế server boot, không phải giả lập). Bảng cost/latency
per-role (yêu cầu team-lead) query ra được từ đường T16-1 sẵn có — đúng "không build gì thêm,
chỉ chứng minh số hiện ra đúng chỗ".

**2 conv thử trước không chạm Products = hành vi ĐÚNG, không phải bug** (tester tự chẩn đúng):
C904 DSCR 1.158<1.2 → MAIN giữ luật "hợp gói ≠ duyệt vay"; C905 mục đích không khớp mã →
Legal dừng hỏi rõ (đúng hành vi S21 resolver vừa dạy). Phép đo đứng trên vai sprint trước.

## 3. Review — điểm đáng ghi

- **Đổi-phân-bố-input (mục cố định §C):** shape jsonb `cost` mới (`{"route_source":…}` có thể
  KHÔNG kèm `cost_usd`) — soát mọi consumer: CTE `cost.py` + `store_audit` đều guard
  `cost->>'cost_usd' IS NOT NULL` → không vỡ. PASS.
- **Invariant 1-event giữ:** `role_sub_route` raise (env sai tên) TRƯỚC connect → `_run_sub`
  bắt → `_report` finally+shield → vẫn đúng 1 event, MAIN được báo. Fail-loud không phá N1.
- `reload()` mỗi resolve là hành vi CŨ sẵn (3 call-site) — validation role_models tái chạy mỗi
  lần không phải chi phí mới.

## 4. Deviation + quan sát (D-111)

- **`route_source` gộp jsonb `cost`, KHÔNG cột mới/migration** (backend-2 decide-and-log,
  architect DUYỆT): cột này vốn là chỗ chứa field phụ không-schema-critical; đảo được (1
  migration nhỏ nếu muốn tách).
- **Quan sát tester (không chặn):** `cost` jsonb KHÔNG lưu tên PROVIDER — bảng per-role phải
  suy provider từ tên model. Điều kiện nâng cấp: khi cần lọc/nhóm theo provider bằng SQL thẳng
  → thêm `provider` vào cùng jsonb (1 dòng, cùng khuôn route_source).

## 5. Sổ ngoại lệ (§6b)

| Mục | Lý do | Xét lại |
|---|---|---|
| Debris 3 conv C9xx + assessment #231 (C904 red) #232 (C908 green) | C9xx ngoài vùng reset (chủ đích, như C902/C906); #232 là bằng chứng sống của T20-3 | Dọn tay nếu C904/C908 vào kịch bản demo |
| main_session.py 468 / store.py 599 LOC (>400) | Trên ngưỡng TỪ TRƯỚC sprint — diff S20 chỉ +14/+14, không phải thủ phạm | Refactor tách file = task riêng nếu user muốn |
| cost_usd provider ngoài = "ước tính" | Đặc tính SDK (tính giá Anthropic) — caveat ghi ở yaml + README + bảng T20-3 | Có bảng giá provider thật → nhân lại từ tokens |

## 6. Gate (pre-close đã tick trong message đóng — chép lại)

**Gate 1:** ☑ không endpoint mới (bề mặt API không đổi) ☑ integration cũ pass ☑ không
primitive ngoài SPEC (routing = mở rộng D-45 sẵn có, config-only) ☑ error format không đụng.
**Gate 2:** ☑ 12 unit/integration mới assert hành vi ☑ 600 cũ pass ☑ edge (role lạ/env sai/
yaml sai/không-khai/bare-provider) ☑ error path nói rõ (boot-refuse vs fail-loud vs warn-skip)
☑ ruff sạch ☑ không test tự-xác-nhận (T20-2 chặn trước SDK đọc options THẬT) ☑ PROD đo bằng
lệnh (LOC/jscpd/pylint — 2 file trên ngưỡng là nợ cũ, ghi §5).
**Gate 3:** ☑ số liệu tự chạy lại (suite 2 cây + spot-check DB từng số) ☑ đọc trọn function
☑ tester live + browser card render ☑ 612+336 ≥ 600+336 ☑ ngoài-scope ghi (§4 provider-trong-
cost) ☑ commit format ☑ invariant §15 giữ (1-event, N1) ☑ UNVERIFIABLE: không mục nào.

## 7. Sau S20 — HẾT hàng đợi build (D-109 queue trọn)

- **Endpoint on-prem m1 của user** (`http://100.101.124.18:11434` — 4 model, tool-use PASS
  architect tự test): cắm = config-only nhờ chính S20 (provider `m1` + `role_models.legal`) —
  việc kế tiếp ngay sau đóng sổ này.
- Chờ user: quirk hero-3D a/b/c · staleness-CHẶN · hai sổ D-97 · mp4×2/vercel.json · PR origin
  #7/#9 external · refactor 2 file >400 LOC (nếu muốn).
