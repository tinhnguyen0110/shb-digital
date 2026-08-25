# T28-10 — verify độc lập FE-build trong `demo_preflight.py` (tester)

## 1. Chạy trọn 1 lần, độc lập

```
uv run --directory backend python ../scripts/demo_preflight.py
```
**Máy kiểm được: 8/8 PASS. Cần mắt người: 7 mục. EXIT=0.** Khớp CHÍNH XÁC kỳ vọng team-lead
("8/8 · 7 MANUAL · EXIT=0"). Đếm tay 15 dòng kết quả trong output thật (8 PASS + 7 MANUAL), không
suy từ tóm tắt cuối.

Mục mới: `✅ PASS FE build (npm run build) — bundle được, exit 0` (máy-kiểm, đúng vị trí trong nhóm
PASS) và `👁 MANUAL Responsive breakpoint` (đúng nhóm MANUAL, không đỏ exit).

## 2. Bằng chứng side-effect thật (không chỉ tin script tự báo)

```
ls frontend/dist/ → thật có, mtime khớp giờ chạy (07:26)
git check-ignore frontend/dist frontend/tsconfig.tsbuildinfo → cả 2 đều gitignored
git status --short | grep dist → RỖNG (không lộ ra ngoài)
```
Xác nhận: `npm run build` THẬT SỰ chạy (không phải giả lập), ghi đĩa đúng chỗ đã khai, không rò
rỉ vào git. Khớp docstring: "Đây là mục DUY NHẤT của preflight có GHI đĩa."

## 3. Đọc diff — wording không hứa quá (đúng tinh thần D-159)

Docstring đầu file đổi từ **"THUẦN ĐỌC"** (tuyệt đối) sang khai rõ **2 ngoại lệ**: (1) pytest 3
file khoá LAB, (2) `npm run build` ghi `frontend/dist/` + `tsbuildinfo`. Đúng bài học vừa sửa ở
T28-4b (tính từ tuyệt đối "APPEND-ONLY" là chỗ cần đo trước khi ship) — áp dụng nhất quán ở đây,
không lặp lại lỗi cũ trong file khác.

`check_frontend_build()`: PASS → máy-kiểm (đúng, ảnh hưởng exit code). `check_responsive_reminder()`:
MANUAL — docstring giải thích ĐÚNG lý do (viewport cố định, `resize_window` no-op ở môi trường
này) thay vì giả vờ đo được. Không thấy cụm nào tuyên bố mạnh hơn cơ chế thật.

## 4. Nhánh đỏ — đọc code, KHÔNG dựng lại (theo đúng chỉ dẫn team-lead)

Đọc `check_frontend_build()`: `returncode != 0` → lấy 3 dòng cuối `stderr+stdout`, record FAIL với
fix-hint rõ ràng ("KHÔNG diễn với app chính vỡ build"). Có bọc `TimeoutExpired` (240s) và `OSError`
(npm không chạy được) — 2 nhánh lỗi phụ đều record FAIL đúng tên mục, không để exception rơi tự
do (khớp cơ chế try/except tổng ở `main()` — dù không rơi tới đó, có lớp bảo vệ kép).

## VERDICT: PASS

8/8 + 7 MANUAL + EXIT=0 khớp đúng kỳ vọng, side-effect ghi đĩa xác nhận thật (không chỉ tin khai),
wording đúng tinh thần D-159 (không còn "thuần đọc" hứa quá), đọc code nhánh đỏ đủ tin cậy — không
cần dựng lại fixture theo đúng chỉ dẫn.
