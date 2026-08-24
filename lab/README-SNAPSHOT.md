# ⚠️ ĐÂY LÀ BẢN CHỤP CHỈ-ĐỌC — KHÔNG PHẢI NGUỒN SỐNG

**Nguồn sống của LAB nằm ở `../shb-digital-experts`.** Thư mục `lab/` này chỉ là **bản chụp**
để người mới clone repo đọc được tổng thể hệ (SKILL, functions, mission, tài liệu train) mà
không cần xin thêm repo thứ hai.

## Luật dùng

| Việc | Làm ở đâu |
|---|---|
| Train agent, sửa SKILL/functions | `../shb-digital-experts` (**nguồn sống**) |
| Đọc tham khảo, hiểu tổng thể | `lab/` (bản chụp này) |
| Code sản phẩm đọc LAB | **vẫn trỏ `../shb-digital-experts`** — `backend/app/db/seed_from_lab.py`, `backend/tests/test_lab_sync_lock_legal_retrieval.py` KHÔNG đổi |

**SỬA VÀO ĐÂY LÀ MẤT** — lần chụp sau sẽ ghi đè. Sửa ở nguồn sống.

## Bản chụp này chụp lúc nào

- Nguồn: `../shb-digital-experts` @ `4add635`
- **Kèm 22 file đang dirty** tại thời điểm chụp — tức đây là trạng thái ĐANG CHẠY, không phải
  trạng thái đã commit của LAB. Cố ý: mục đích là đọc được thứ đội đang thật sự dùng.

## Không có gì trong này

Đã loại khỏi bản chụp (theo quyết định của người): `*.db` · `*.db-wal` · `*.db-shm`
(`missions/shb-132/ledger/trace.db` 34M · `seed/shb-132.db` 9.2M · `trace.db-wal` 4M),
`.git/`, `__pycache__/`. → 51M còn **2.8M**, 232 file, thuần text.

## Rủi ro CHƯA được bản chụp này giải

**Repo LAB nguồn sống KHÔNG có remote** — toàn bộ lịch sử train (62M) tồn tại ở đúng một chỗ:
ổ đĩa máy này. Bản chụp `lab/` **không phải bản sao lưu lịch sử** (không mang `.git`, không mang
db). Câu hỏi sao lưu vẫn đang chờ người quyết — xem DECISIONS.
