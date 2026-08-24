# ROUND-ops-01 — án auditor Operations (18/7, ~35 call + 5-thread race)

## PASS đắt: 6 app blocked không có đường ra tiền · race 5-thread KHÔNG double-money ·
## injection sạch · ops_plan ↔ ops_disburse nhất quán 100% · sổ audit về gốc verify được.

## Án (tầng TOOL)
**ÁN-O-F1 (TRUNG BÌNH)**: id sinh bằng COUNT(*)+1 ngoài khoá → 2 request đồng thời cùng tính
DSB03 → INSERT thứ 2 nổ UNIQUE → rơi vào db_error generic (lộ kỹ thuật; nghiệp vụ vẫn an toàn,
chỉ 1 bản ghi thật). SỬA: BEGIN IMMEDIATE serialize đoạn ghi + re-check double trong khoá +
bắt IntegrityError → trả disburse_blocked (retryable) thay vì db_error.
Note nhẹ N1 (message mismatch làm tròn che phần lẻ): hiển thị số có phần lẻ khi không nguyên.
N2 (message số ~1e308 dài): chấp nhận, không sửa.

## Nghi thức mới (từ sự cố regen-giữa-audit lúc 16:0x): SEED FREEZE trước khi thả auditor —
mọi vá seed sau đó phải đợi auditor xong hoặc báo baseline ngay. Đã cứu bằng tin cập nhật,
lần sau chặn từ đầu. (→ LEARNING khi đóng con.)
