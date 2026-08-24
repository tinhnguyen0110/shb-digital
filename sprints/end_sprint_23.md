# Sprint 23 — End

**Theme:** MÀN HÌNH CHO CÁI LỒNG — tờ khai quyền sinh-từ-code, chính sách thành config, audit
kể chuyện cho thanh tra + vá lỗ fail-open thật đầu tiên do tester phá được.
**Commit:** `d5cf357` (T23-1) · `14073b7` (T23-2) · `97c9928` (T23-5) · `768ea0d` (T23-6) ·
`3d54796` (T23-8) · `e33398a` (docs D-120→D-127) · `71368cc` (T23-3+T23-9 FE). Đã push
`private` (bcc21b3..71368cc). Gate + commit: **team-lead kiêm architect theo lệnh sếp 24/8**
(architect session đang phục vụ sếp làm slide — 2 vai không đụng git cùng lúc, đã khoá bằng
SendMessage trước khi commit).

> Sprint mở màn bằng câu hỏi của sếp "tin cậy hay năng lực" → chốt luận điểm sản phẩm: *agent
> sống trong ngân hàng nhờ harness/tool-quyền/data-được-đụng, không nhờ thông minh*. Mọi task
> sprint này đều là hệ TỰ CHỨNG MINH điều đó: tờ khai không nói dối được, chính sách đổi không
> cần deploy, câu chuyện audit không bịa được.

## Số liệu (điều kiện tái lập ghi kèm — Gate 3 "tự chạy lại độc lập")

- **BE: 701 passed / 16 skipped / 0 failed — 717 collected.** Điều kiện: cây TREE-FREEZE,
  `shb_test` solo (0 connection lạ soát trước mỗi run), chạy từ `backend/` (`uv run pytest`).
  **Hai nguồn độc lập khớp tuyệt đối**: tester 3-run liên tiếp (80.75s/86.84s/88.90s) +
  backend-2 solo đối chứng (81.46s). Đối chiếu per-file 8/8 khớp kể cả chênh @parametrize.
  Baseline cũ 622/S22 → +79 test.
- **FE: 373 passed / 37 file** (baseline 358 → +15) · `tsc -b --noEmit` sạch · browser-verify
  2 vòng có evidence ảnh (`sprints/evidence/t23-10/`).
- **ruff check + format toàn repo: sạch** · `test_decisions_no_duplicate_ids`: 3 passed
  TRƯỚC commit docs · LAB `roles/**`: 0 thay đổi (N1 giữ nguyên).

## Kết quả từng task

### T23-1 — Tờ khai quyền sinh-từ-code + fix fail-open `notes_search` — **done**
- Tờ khai 4 khối theo NGUỒN SỰ THẬT (không viết tay), `access_guard`/`proof_kind`, counters
  nói thật (`tables_possibly_incomplete` — không claim đủ khi scan không chắc).
- **Lỗ fail-open THẬT do tester phá**: `_is_customer_conv` tự chế, DB chớp → khách thấy sổ tay
  RM. Fix bằng XOÁ cơ chế riêng, `notes_search` vào `_INTERNAL_ONLY_TOOLS` TRONG choke point
  fail-closed — MỘT vị trí trước nhánh tách owner, không thể quên một trong hai nhánh.
- Luật mới rút ra (đã vào DECISIONS): mọi guard phải có TEST CHIỀU-FAIL (ép lookup của chính
  guard lỗi → assert REFUSE).

### T23-2 — Bộ nút chính sách vào DB, tier-2 auto mặc định TẮT (D-120, D-121) — **done**
- 3 knob trong `assumptions`; hai cận assert `0≤lower≤upper`, sai → human toàn bộ (né bẫy
  fail-OPEN của PR-9: cận dưới lỗi→0 là auto-hết đội lốt an toàn).
- **Ẩn số #11 hạ cấp**: exploit verdict-khớp-theo-owner (repro DSB03/RC-2026-100003) giờ chỉ
  sống khi ngân hàng BẬT knob có chủ đích; note giải ngân tự khai trạng thái knob.

### T23-3 + T23-9 — FE: Bảng khai quyền · Cam kết khách · Audit câu chuyện — **done**
- Cả 2 lần FE đều build từ RESPONSE THẬT (bắt được mô tả contract của lead sai polarity /
  thiếu field ts-null) — nếp "curl trước, đừng tin lời kể" giữ nguyên giá trị.
- 1 [FAIL] CSS 6px (margin âm đè tiêu đề, dính cả 2 view) → fix 1 lần cả hai → tester
  re-verify −2px + regression 2 view sạch. Vòng FAIL→FIXED→re-verify: 6 phút.

### T23-4 — Bật semantic-search (env-only, D-124) — **done, waiver-style**
- `uv sync --extra embed` (KHÔNG `uv add` — giữ CI nhẹ, dep vốn khai sẵn từ D-68); repo 0 đổi.
- Số vận hành: cold ~9s (nạp model 518M)/warm ~0.1s; refuse khách 0.001s (chặn TRƯỚC khi nạp
  model — bằng chứng thứ tự choke point đúng). → runbook `handoff/07` mục warm-up.

### T23-5 — Phá cam kết tier2-BẬT + quét bypass + regression crossover — **done**
- **Ẩn số #2 ĐÓNG**: toàn hệ đúng 2 chỗ vòng qua choke point, CẢ HAI có chủ đích + có guard
  riêng đã test (`ops_bridge`→gated 4-step; `legal`→`credit_assess` composition dưới 1 cửa đã
  guard). Phát biểu chính xác — KHÔNG nói quá thành "0 bypass".
- Tờ khai/cửa khách bám config sống đúng thiết kế; chưa bắt được "lời dối" vì chưa có wording
  duyệt (fail-closed về placeholder hoạt động).

### T23-6 — `/api/ready` + `runtime_security` (D-125, D-126) — **done**
- 2 ngoại lệ CÓ CHỦ Ý ghi sổ: probe không auth + luôn HTTP 200 degraded-trong-body.
- Tester adversarial độc lập: 3 kịch bản bắt-lộ + 4+1 kịch bản subprocess boot thật — 0 leak.
- **Bug tự bắt lớp D-90**: import sai tên bị `except` nuốt → cửa allowlist vô dụng vĩnh viễn
  mà test vẫn xanh. Fix + test đọc registry thật khoá lại.

### T23-8 — Audit dạng câu chuyện (D-127) — **done**
- 2 luật trung thực KHOÁ BẰNG TEST: assessment ghi theo KHÁCH không neo hồ sơ (cấm "thẩm định
  của hồ sơ này"); chính sách quá khứ CHỈ từ `approvals.reason`, cấm đọc config hiện tại lấp.
- GAPS là feature: ca thật APP08 lộ ngay "giải ngân không có bản thẩm định nào".

## Sổ ngoại lệ (waiver)

| Mục | Lý do chấp nhận | Ngày | Duyệt | Điều kiện xét lại |
|---|---|---|---|---|
| vitest `EXIT=1` dù 373/373 pass (Canvas.tsx:93 scrollIntoView, jsdom thiếu API — CÓ TRƯỚC lô, b416e23) | không thuộc lô S23; đo FE bằng SỐ PASS, không bằng exit code | 24/8 | lead-kiêm-architect | khi đụng Canvas.tsx hoặc nâng jsdom → vá + gỡ waiver |
| Media query ≤900px chưa bắn bằng CỬA SỔ THẬT (Chrome hidden → resize no-op); đã thay bằng thu container 380px, sạch | AuditStoryView.css không có `@media`; 3 MQ của ControlTower không chạm `.asy__*` — rủi ro ≈0 | 24/8 | lead-kiêm-architect | có cửa sổ Chrome đang hiện → tester bắn lại 1 lượt |

(Ghi chú: waiver "nhánh gaps:[] không có data thật" ĐÃ GỠ trước khi vào sổ — tester tìm được
APP09 gaps=0 thật và verify trên UI. Sổ không phình.)

## Chuyển sang S24 / chờ sếp

1. **SẾP DUYỆT 7 câu wording cửa khách** (bảng nháp lead đã trình 24/8; câu #1 hai biến thể
   tier2_off/on) + chốt template `{muc_tu_dong}`/`{muc_toi_da}` → backend điền
   `CUSTOMER_CLAIM_WORDING`, tester re-test cả 2 biến thể.
2. **SẾP CHỐT nghiệp vụ tier-1**: auto khi KHÔNG có bản thẩm định nào (hiện trạng: cờ gate
   ngân hàng là căn cứ, chỉ chặn lane đỏ) — giữ, hay thêm knob `tier1_require_assessment`?
   Chốt TRƯỚC vòng đo cuối (sửa verdict.py làm trôi số).
3. **SẾP QUYẾT backup LAB** (62MB lịch sử train, 1 ổ đĩa, 0 remote) + 3 file untracked
   (`demo/*.mp4`, `frontend/vercel.json`) giữ hay bỏ.
4. Backlog kỹ thuật (bổ sung hậu-gate 24/8 tối): làm sạch hiển thị khi phần tử
   `roles_failed_names` không phải string (ca (e) tester — wart dấu-phẩy-cụt, sai về phía BÁO
   ĐỘNG nên chấp nhận được, ưu tiên THẤP NHẤT) · tách `types.ts` (457 LOC, sau khi hết đợt) · đa dạng hoá seed
   `interaction_notes` (76 mẫu lặp/2215) · shadow_reviews (TÁCH tx duyệt) · Embed SDK
   (ưu tiên cao của sếp — cần kickoff S24) · vá Canvas.tsx jsdom.
