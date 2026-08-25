# Plan Sprint 29 — bịt nốt 2 lỗ audit phụ + cắt metrics tại nguồn (25/8, tự-kickoff)

**Nguồn thẩm quyền:** trục "audit hệ thống" sếp giao ở S28 — đây là phần backlog nảy sinh từ
chính cuộc quét đó (`end_sprint_28.md §Backlog`), thuần tự-quyết đảo được, không đụng cửa
external/one-way. Sprint NHỎ có chủ đích: 3 task, xong là dừng chờ sếp (backlog còn lại toàn
mục CHỜ SẾP: ngày demo/demo-hardening · loan_type ×2 · seed-notes ×2 · backup LAB ·
prompt-catalog-GATED).

## T29-1 (backend) — xoá conversation: vết phải ghi AI XOÁ
Lỗ (T28-2): DELETE conv giữ audit (D-67 1-tx) nhưng KHÔNG ghi ai bấm xoá. Hướng: thêm cột/bảng
vết theo đúng khuôn D-159 (lời hứa dừng ở mức cơ chế kiểm được — danh tính ở đây là USER ĐĂNG
NHẬP tầng app, KHÁC db_user PG: app biết thật "ai", được phép nói "ai"). Test: xoá qua API →
vết mang user id + thời điểm; authz không đổi.

## T29-2 (backend) — login: sự kiện vào/ra có vết
Lỗ (T28-2): login/logout không để vết nào. Hướng: bảng `auth_events(user_id, event, at, source)`
ghi ở đường OTP + Google + logout — QUAN SÁT bên lề (best-effort như sổ bóng D-135, KHÔNG
fail-closed: đăng nhập không được chết vì sổ vết hỏng — NGƯỢC với D-159 và phải ghi rõ vì sao:
knob là nút tiền, login là cửa vào; chặn cửa vào toàn hệ vì sổ phụ hỏng là tự bắn chân).
Không ghi OTP/token/secret vào vết — chỉ sự kiện.

## T29-3 (backend + frontend nhỏ) — metrics cắt tại nguồn theo role
Nâng D-161: response cho role `customer` KHÔNG mang cost/token/model/tool-rank ngay từ server
(hết "DevTools vẫn thấy"). Admin/RM giữ nguyên. FE không đổi hành vi (đã ẩn sẵn — cờ D-161 giữ
làm phòng-thủ-2-lớp). Test: cùng ca, 2 role, so field-set response; shape-lock admin không đổi.

## Gate
Như mọi sprint: tester 100% từng task → architect-role đọc trọn + cấp số D-16x → commit theo
task → push private. Số baseline: BE 840/16/0 · FE 475.
