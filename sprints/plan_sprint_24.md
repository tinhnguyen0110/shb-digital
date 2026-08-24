# Sprint 24 — Plan (kickoff 24/8 tối, lead-kiêm-architect theo lệnh sếp "ok process đi")

**Theme:** LỜI HỨA THẬT + SỔ ĐỐI CHIẾU BÓNG + ĐƯỜNG NHÚNG — cửa khách hết placeholder, hệ bắt
đầu tự đo "máy đề xuất trùng người quyết bao nhiêu %", và trợ lý cắm được vào app ngoài.

**3 quyết định sếp chốt lúc kickoff** (qua "ok process" trên khuyến nghị lead trình — decide-and-log,
sếp lật được, chi tiết D-129/D-130):
1. Wording 7 câu cửa khách: DUYỆT theo bản nháp lead + template số `{muc_tu_dong}`/`{muc_toi_da}`
   sinh từ `policy_snapshot()` + thêm biến thể thứ 3 `bounds_invalid`.
2. Tier-1 auto khi chưa có bản thẩm định: GIỮ nguyên (cờ gate ngân hàng là căn cứ; chỉ chặn lane đỏ).
   Không thêm knob `tier1_require_assessment` — mở lại khi ngân hàng thật đòi.
3. Backup LAB + memory: VẪN TREO (cần tài khoản/ổ của sếp — ngoài tầm đội).

## Task

### T24-1 (backend) — Điền wording + máy render template
- `CUSTOMER_CLAIM_WORDING`: 6 key = claim_vi admin; key #1 (disburse) = dict 3 biến thể
  `tier2_off` / `tier2_on` / `bounds_invalid`. Nội dung 7 câu: NGUYÊN VĂN bảng lead trình sếp
  24/8 (chép trong dispatch — không tự biên tập lại).
- Render `{muc_tu_dong}`/`{muc_toi_da}` từ `policy_snapshot()` (format `_fmt_vnd_short`), chọn
  biến thể theo config sống (mở rộng `_tier2_variant` → 3 trạng thái, bounds_ok=False →
  `bounds_invalid`). Token template không resolve được → FAIL-CLOSED về placeholder (không ship
  câu còn `{...}` trần).
- Test: 3 trạng thái knob ra đúng 3 câu · số trong câu khớp DB · đổi knob số đổi theo ·
  không còn `[[WORDING-PENDING]]` khi đủ 7 câu · không token trần.

### T24-2 (tester) — Phá lời hứa THẬT (chạy sau T24-1 DONE)
- Re-test cửa khách cả 3 trạng thái config (off/on/bounds-invalid — nhớ restore) — giờ có chữ
  thật để bác bỏ: tìm mọi ca hệ làm khác lời hứa. Đặc biệt: câu 1b nói "thẩm định phủ đúng khoản
  vay" — đối chiếu với limitation D-120 (verdict theo owner) xem câu có hứa QUÁ những gì
  `_verdict_covers_amount` thật sự kiểm không.
- Số template vs DB: đổi `auto_approve_min` tạm → câu đổi theo (restore sau).
- Admin surface nhất quán với customer surface ở cùng trạng thái knob.

### T24-3 (backend, sau T24-1) — `shadow_reviews`: sổ đối chiếu bóng
- Mục tiêu: đo "máy đề xuất X, người quyết Y, trùng bao nhiêu %" — số liệu để ngân hàng
  quyết mở rộng phạm vi tự động. Nguồn ý tưởng PR-9, VIẾT TAY.
- **Luật cứng (bài học PR-9 + D-117):** ghi sổ bóng Ở NGOÀI transaction duyệt — best-effort,
  lỗi ghi sổ KHÔNG được chặn/rollback lệnh duyệt (ngược với biên nhận gated: biên nhận là dữ
  liệu quyết định nên cùng tx; sổ bóng là quan sát nên tách).
- Bảng mới `shadow_reviews` (PG, migration): application_id · machine_lane/verdict/amount tại
  thời điểm quyết · human_decision · decided_by · ts. Ghi tại điểm người quyết (approvals decide)
  VÀ điểm auto (để đo cả chiều "máy tự quyết có bị người lật sau không" — ghi machine, human NULL).
- API admin `GET /api/stats/shadow-agreement`: % trùng + đếm theo lane, envelope chuẩn.
- Test: quyết người trùng máy · nghịch máy · lỗi ghi sổ không chặn duyệt (ép insert fail) ·
  auto ghi machine-only. KHÔNG đụng gated.py/_gated_txn.

### T24-4 (frontend) — Embed SDK phase 1
- Đích: trợ lý NHÚNG được vào app ngoài (đường sếp chấm ưu tiên cao — "cắm vào app mobile").
- Phase 1 phạm vi HẸP: (a) build widget embeddable từ code chat hiện có (vite lib/iife entry
  riêng, 1 file JS) — host page gắn `<script>` + `<div id=...>` + `ShbAssistant.mount({el, apiBase,
  token})`; (b) 1 trang host demo tĩnh (`frontend/embed-demo.html` hoặc tương đương) chạy với
  :8888 thật; (c) tài liệu 10 dòng cách nhúng. KHÔNG đổi backend, KHÔNG auth mới — dùng JWT/OTP
  flow hiện có. Mock OFF. Câu hỏi scope → blocker, đừng tự mở rộng.

## Gate & flow
Như CLAUDE.md §6/§6a. Commit theo task, lead-kiêm-architect là committer. Tester giữ nếp
single-writer khi đo; đo lại số cuối trước khi xuất pptx deck.
