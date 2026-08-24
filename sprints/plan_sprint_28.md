# Sprint 28 — Plan (kickoff 25/8, LỆNH SẾP: polish UI/UX · gap PR-9 · audit hệ thống · performance)

**Hình sprint: KHẢO SÁT TRƯỚC (phase 1, song song, ~1 lượt/người) → FIX THEO FINDINGS (phase 2,
lead chấm điểm ưu tiên từ 3 báo cáo rồi dispatch).** Đừng vừa quét vừa sửa — quét cho trọn đã.

Gap PR-9 (lead đã rà handoff/03): nhóm A 4/4 xong · shadow/embed/chuông xong. CÒN: de-jargon UI
(→ gộp T28-1) · case/phút metric (→ gộp T28-3 đề xuất) · prompt-catalog-GATED (món lớn cuối —
phase 2 design-first nếu sếp muốn) · case_intake (giữ "xem sau").

## Phase 1 — 3 cuộc quét song song

### T28-1 (frontend) — QUÉT UI/UX toàn flow, chưa sửa gì
Chrome thật (127.0.0.1), đi trọn 3 flow: KHÁCH (landing → login → chat → canvas/bảng việc →
notification) · ADMIN Tower (tất cả tab: queue/audit/agents/compare/assessments/story/surface/
shadow) · EMBED (host demo). Ghi findings vào `sprints/evidence/t28-1/UIUX-FINDINGS.md`, mỗi mục:
màn hình · vấn đề · mức (P1 chữ-đè/vỡ-layout/không-đọc-được ; P2 khó-hiểu/jargon-nội-bộ-lộ-ra-màn-
khách [ý de-jargon PR-9: giữ 3D landing, bớt thuật ngữ máy ở màn làm việc] ; P3 thẩm-mỹ) · đề xuất
sửa 1 dòng. Soát cả: dark/light 2 chiều, trạng thái loading/empty/error từng màn, chuỗi "[đã ẩn…]"
hiển thị có tử tế không, responsive các breakpoint ControlTower. KHÔNG sửa trong lượt quét.

### T28-2 (backend) — QUÉT AUDIT-COVERAGE: hành động nào KHÔNG để vết?
Liệt kê MỌI hành động thay đổi trạng thái quan trọng và đối chiếu vết audit thật (bảng nào, đủ
ai-lúc-nào-cái-gì không): decide/disburse (có receipts/approvals) · **ĐỔI KNOB assumptions** (nghi
KHÔNG vết — đây là câu thanh tra hỏi đầu tiên: "ai đổi ngưỡng, lúc nào?") · login/OTP · tạo/xoá
conversation · seed/reseed · surface · gated replay. Output `sprints/evidence/t28-2/AUDIT-GAPS.md`:
bảng hành-động × vết × thiếu-gì × đề xuất (ghi-thêm-vết hay chấp-nhận-ghi-sổ). Chỉ ĐỌC code+DB.

### T28-3 (tester) — ĐO PERFORMANCE baseline, chưa tối ưu gì
Số p50/p95 (n≥20/endpoint, cửa sổ D-141b, in điều kiện đo): GET conversations list/detail ·
agent-surface (nghi NẶNG: chạy AST-scan mỗi request?) · shadow-agreement · audit story · ready ·
OTP request. Thời gian 1 lượt chat end-to-end (gửi→done, ca ngắn). FE: bundle size app chính +
widget (đã có 386KB) + thời gian vite build. DB: bật log slow query hoặc EXPLAIN vài query nóng
nếu rẻ. Output `sprints/evidence/t28-3/PERF-BASELINE.md`: bảng số + TOP-3 chậm nhất kèm nghi-phạm.
Kèm đề xuất metric "case/phút" (ý PR-9): đo được từ data sẵn có không, 1 dòng.

## Phase 2 — lead tổng hợp 3 báo cáo → chấm ưu tiên → dispatch fix (P1 hết, P2 chọn lọc, P3 nếu rẻ)
Ứng viên đã biết trước: audit-vết-đổi-knob (nếu đúng là thiếu — fix ưu tiên cao nhất sprint) ·
de-jargon màn khách · cache agent-surface nếu đo ra nặng. Prompt-catalog-GATED: chỉ design-first
nếu sếp gật riêng.

## Luật: cửa sổ D-141/141b như cũ (T28-3 cần server yên — 2 lane kia CHỈ ĐỌC nên phối hợp dễ:
frontend quét browser KHÔNG sửa file trong lúc tester đo; lead điều phối mốc).
