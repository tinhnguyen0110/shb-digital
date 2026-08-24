# T27-4 — verify độc lập `demo_preflight.py` (tester, author≠checker)

Theo PREP.md §A + lệnh team-lead: đánh ca bẩn KHÁC 2 ca backend-2 đã tự thử (HF rỗng, DB hỏng
chung chung), soát đúng-TÊN-mục, MANUAL không đỏ exit, phục hồi + soát side-effect, và **thêm 1
mục lệnh: tự bẻ DB độc lập để xác nhận thông điệp skip-vì-DB hiện đúng** (không tin lời khai
backend-2 rằng nó "đỏ đúng").

## 0. Đính chính số liệu báo cáo backend-2 (team-lead nghi ngờ — XÁC NHẬN CÓ LỆCH)

Backend-2 khai "11 mục" và "6/6 + 6 MANUAL". Tự đếm trên **output thật** (ca lành, xem §1): tổng
đúng là **12 mục** (6 máy-kiểm PASS + 6 MANUAL) — khớp với "6/6 + 6 MANUAL" của chính nó, nhưng
**"11 mục" ở đầu báo cáo là SAI, đúng ra 12.** Đếm tay 12 dòng kết quả trong output dưới, không
suy diễn.

## 1. Ca LÀNH — baseline (mốc 02:38, trước khi ép bẩn)

```
uv run --directory backend python ../scripts/demo_preflight.py
```
12 mục: 6 PASS (Server :8888 duy nhất · BE health · Probe /api/ready · Thư viện embed · HF cache
ấm · Khoá LAB 17/17) + 6 MANUAL (Knob chính sách · FE :5555+mock · Chuông cửa TẮT · Ca rác 61 ·
OTP rate-limit · Mồi semantic-search). `EXIT=0`.

## 2. Ca bẩn 1 (MỚI, khác 2 ca backend-2 đã thử) — doorbell trỏ cổng không ai nghe

Cách ép: **chỉ override `SHB_DOORBELL_URL` cho ĐÚNG 1 lần gọi script** (không đụng server thật,
không restart, không sửa file) — script tự đọc `os.environ` trong tiến trình của chính nó nên
không cần khớp env server thật:
```
SHB_DOORBELL_URL=http://127.0.0.1:19999/doorbell uv run --directory backend python ../scripts/demo_preflight.py
```
Kết quả: **ĐÚNG 1 mục đổi** — `❌ FAIL Chuông cửa (doorbell) — BẬT → http://127.0.0.1:19999/doorbell
nhưng KHÔNG ai nghe`, đúng tên mục, đúng lý do, kèm fix đúng (`chạy scripts/doorbell_echo.py`). 11
mục còn lại y hệt baseline (không mục nào ăn theo). `EXIT=1` (đúng — vì mục FAIL này rơi vào nhóm
máy-kiểm-được, không phải MANUAL). Máy kiểm: 6/7 PASS, MANUAL 5.

**Đối chứng phục hồi:** chạy lại KHÔNG override gì → về ĐÚNG baseline (6/6 PASS, 6 MANUAL,
`EXIT=0`) — không side-effect từ ca ép (đúng kỳ vọng vì đây chỉ là override env của 1 tiến trình,
không ghi gì).

## 3. Ca bẩn 2 (LỆNH RIÊNG của team-lead — tự bẻ DB, không tin khai backend-2)

Cách ép: **chỉ override `DATABASE_URL` trỏ DB không tồn tại cho ĐÚNG 1 lần gọi** (xác nhận trước
`TEST_DATABASE_URL` không set nên nhánh override trong `conftest.py` không tự ý đổi lại) — không
đụng DB thật, không restart server, không tạo/xoá gì:
```
DATABASE_URL="postgresql://baduser:badpass@127.0.0.1:5432/nonexistent_db_t274" \
  uv run --directory backend python ../scripts/demo_preflight.py
```
Kết quả: **đúng 3 mục đổi, đúng tên** — `❌ Knob chính sách` ("không đọc được bảng assumptions"),
`❌ Khoá LAB` (**"14/17 pass, 3 SKIP — gần như chắc do DB chưa sẵn"** — ĐÚNG thông điệp
skip-vì-DB, KHÔNG phải thông điệp cũ sai "số test đã đổi thật"), `❌ Ca rác trong danh sách`
("không đọc được bảng conversations"). 3 mục MANUAL còn lại + phần PASS không đổi. `EXIT=1`.

→ **Xác nhận độc lập ĐÚNG cái đính chính backend-2 khai** (2/3 file lock mang `requires_db` →
DB hỏng → SKIP chứ không FAIL, và script phân biệt đúng "skip-vì-DB" khỏi "LAB lệch thật"). Không
tin lời khai — tự bẻ, tự đọc output, thấy đúng dòng chữ.

**Đối chứng phục hồi:** chạy lại KHÔNG override gì → về ĐÚNG baseline (6/6 PASS, 6 MANUAL,
`EXIT=0`). Soát thêm: **DB thật KHÔNG bị đụng** — query trực tiếp `SELECT count(*) FROM
assumptions` qua psql thật → 18 dòng, y nguyên (ca bẩn chỉ làm connection thất bại tới 1 DB string
không tồn tại, không hề chạm DB chính).

## 4. Luật A4 (MANUAL không đỏ exit) — xuyên suốt 3 lần chạy

Baseline: 6 MANUAL, `EXIT=0`. Ca bẩn 1: 5 MANUAL, `EXIT=1` (do 1 FAIL, không phải do MANUAL). Ca
bẩn 2: 4 MANUAL, `EXIT=1` (do 3 FAIL). Không lần nào MANUAL tự nó kéo exit non-zero — đọc `$?`
mỗi lần, không suy từ output nhìn mắt.

## VERDICT: PASS

Script "kiểm cái-dùng-để-kiểm" đúng nghĩa: ép đỏ đúng-tên-mục ở 2 ca bẩn ĐỘC LẬP (1 ca mới —
doorbell, 1 ca redo theo lệnh riêng — DB), cả 2 lần phục hồi sạch (đối chứng về đúng baseline,
DB thật không suy suyển), MANUAL không bao giờ đỏ exit code. Đính chính skip-vì-DB của backend-2
XÁC NHẬN ĐÚNG bằng phép đo của chính tao, không phải lời khai.

**1 lệch nhỏ ghi lại cho architect (không chặn T27-4):** báo cáo backend-2 ghi "11 mục" — số
đúng đếm trên output thật là **12** (6 PASS + 6 MANUAL, khớp với chính "6/6+6 MANUAL" nó tự khai
ngay sau đó). Không ảnh hưởng chức năng script (script tự đếm và in đúng số thật mỗi lần chạy),
chỉ là con số tường thuật sai trong lời báo cáo — sửa câu chữ báo cáo, không cần sửa code.
