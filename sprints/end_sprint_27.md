# Sprint 27 — End (25/8 ~02:25 → ~04:15, cron; sprint thứ 4 của đêm)

**Theme:** EMBED TRƯỞNG THÀNH + DEMO-SẴN-SÀNG. **Commit:** `29916dd` (T27-1) · `a662824` (T27-4)
· `6982232` (T27-2+3) · `068e451` (OTP-blocker) · `{{docs}}`. **D-156→D-158.**

## Số liệu
- **BE: 835/16/0** (sau lô OTP-fix) · **FE: 445 vitest** · preflight **13 mục (7 máy-kiểm + 6
  MANUAL)** · widget build deterministic — hash trùng 2 bên độc lập (`bbc0c04a`).
- **2 nợ cũ trả xong:** types.ts (S23) + per-root config (S25 phase 3).

## Kết quả
- T27-1: types.ts → 9 module domain, 0 call-site sửa, export 61=61.
- T27-2: per-root config — defect token-bị-đè S25 giải tận gốc; 2 widget khác cấu hình chạy
  song song (network thật ×3); guard phase-2a gỡ có kiểm chứng ý định.
- T27-3: cảnh báo ca-lệch-surface (thiếu→im · lạ→nêu-đúng-tên · không chặn).
- T27-4: `scripts/demo_preflight.py` — runbook A thành MỘT LỆNH; MANUAL-không-đỏ-exit; phân
  biệt skip-vì-DB với lệch-LAB-thật (đính chính giả định plan bằng đo chiều hỏng).
- **OTP-blocker (ngoài plan):** server thiếu `FIXED_OTP_ACCOUNTS` từ 01:27 mà health/ready
  vẫn xanh — sửa gốc + hint + preflight tự vá lỗ + runbook; D-157 (chụp /proc trước kill).

## Bài học sprint (đều đã thành luật/test)
1. D-157: restart-đổi-env phải chụp env cũ; pkill-sót-worker-spawn_main (án D-74 biến thể 3).
2. D-158 (bổ sung D-140): "sang task kế" chỉ khai khi đã chạm việc — hai kiểu im lặng trông
   y hệt nhau từ ngoài.
3. Đếm-số-mục thay vì đọc-chữ-PASS (hàm-viết-quên-nối); hỏi-thẳng-server thay vì đọc env shell.

## Sổ ngoại lệ — không mục mới. CHỜ SẾP — không đổi (loan_type ×2 · seed-notes ×2 · backup · ngày demo).

## Trạng thái backlog sau S27
Các mục còn lại ĐỀU phụ thuộc quyết định sếp hoặc ngày demo: demo-hardening (cần ngày) · bảng
phụ semantic-search (cần duyệt primitive) · loan_type (cần 2 câu nghiệp vụ) · cross-origin
probe 3b + token-refresh 3b (đáng làm sau khi có phản hồi dùng thật) · sổ bóng chỉ tích hữu cơ.
→ **Theo §7: hết backlog tự-quyết-được — đội DỪNG tự-kickoff, chờ sếp.** Cron chuyển sang chế độ
canh-nhẹ (xử báo cáo lặt vặt, không mở sprint mới).
