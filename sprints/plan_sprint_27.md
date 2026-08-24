# Sprint 27 — Plan (kickoff 25/8 ~02:25, cron; lô không-phụ-thuộc-quyết-định-sếp)

**Theme:** EMBED TRƯỞNG THÀNH + DEMO-SẴN-SÀNG-BẤT-KỂ-NGÀY. Backlog nguồn: end_sprint_26 §Backlog.
KHÔNG làm trong sprint này (chờ sếp): bảng phụ semantic-search (primitive) · loan_type thi hành ·
tích luỹ sổ bóng nhân tạo (bơm data kịch bản để lấy % đẹp là nói dối bằng số — chỉ tích luỹ hữu cơ).

## Task

### T27-1 (frontend, làm TRƯỚC) — tách `types.ts` theo domain
457 LOC → các module theo domain (api-contract / ui-state / audit / embed...), re-export giữ path
cũ. Điều kiện kích hoạt S23 đã thoả (đợt refactor chủ đích, FE đang lặng). Bài học D-153 áp:
grep đủ tập import thật (kể cả tên private) trước khi chốt export. Refactor thuần — 0 assert sửa.

### T27-2 (frontend, sau T27-1) — Embed phase 3a: per-root config
Gỡ giới hạn "một cấu hình cho cả trang": config (apiBase/token) theo TỪNG root/instance —
`api/client.ts` + `sseFetch` nhận config theo lời gọi (context per-root), guard S25 đổi từ
"diff-config NÉM" thành "mỗi instance tự mang config". ĐỔI KIẾN TRÚC có kiểm soát: giữ nguyên
hành vi single-instance + same-config (2 test cũ pass nguyên); EMBED.md cập nhật. Câu hỏi scope
→ [BLOCKER], đừng tự mở rộng (vd token-refresh per-instance = phase 3b).

### T27-3 (frontend, nhỏ) — cảnh báo gắn-ca-lệch-surface
Widget mount({convId}) đọc `conversation.surface` (shape lồng D-149): nếu ≠ 'embed' → hiện 1 dòng
cảnh báo nhỏ trong widget ("ca này thuộc bề mặt đầy đủ — một số hướng dẫn có thể nhắc tới màn
hình không có ở đây"), KHÔNG chặn. Backlog S26 mục 2.

### T27-4 (backend) — `scripts/demo_preflight.py`: runbook A thành MỘT LỆNH
Tự động hoá 9 ô tick checklist A của `handoff/07-runbook-demo.md`: server :8888 duy nhất + health
+ ready 4/4 · embed libs import được · HF cache có model · knobs đúng kịch bản (in giá trị, người
đối chiếu) · khoá LAB 17/17 (chạy 3 file lock) · port 5555 sống + cờ mock (đọc được thì kiểm,
không thì in hướng dẫn kiểm tay) · cảnh báo OTP-rate-limit (in nhắc, không kiểm được) · doorbell
env trạng thái · số ca "Ca nhúng" rác. Output: bảng PASS/FAIL/MANUAL từng mục, exit code theo
PASS-tất-cả-mục-máy-kiểm-được. THUẦN ĐỌC — không sửa gì, không ghi DB (trừ SELECT).
Đây là biến runbook-giấy thành runbook-máy: ngày diễn chạy 1 lệnh biết ngay thiếu gì.

### T27-5 (tester) — verify cuốn chiếu + tổng duyệt preflight
Verify từng task; riêng T27-4: chạy preflight trên máy thật ở CẢ trạng thái lành lẫn trạng thái
bẩn tự dựng (tắt HF cache path? đổi knob? — chọn 2-3 ca rẻ) xem nó BÁO ĐÚNG thiếu gì, không
xanh-giả. T27-2: đánh lại 5 ca guard cũ + ca mới 2-instance-2-config phải CHẠY ĐƯỢC (hành vi mới).

## Cửa sổ/luật: D-140/141/141b như cũ. FE làm T27-1→2→3 tuần tự; BE độc lập T27-4; tester cuốn chiếu.
