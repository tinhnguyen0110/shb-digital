# _template — khuôn mở bài toán mới

Copy nguyên folder này thành `missions/<tên-bài-toán>/` rồi làm theo thứ tự:

1. **BRIEF.md** — copy đề bài gốc vào, repo tự chứa.
2. **config.yaml** — sửa tên mission; CHƯA override hằng số nào (override chỉ khi đo được
   trên bài toán thật, kèm ngày + lý do).
3. **SOURCES.md — TỰ EXPLORE nguồn BTC đưa** (bắt buộc trước phiên scaffold, quy trình lead
   chốt 10/7): nhận list API/data → GỌI THẬT từng cái lấy ví dụ mẫu request→response →
   ghi mục đích từng nguồn + đỡ nhóm câu nào → quét OVERVIEW data (phân bố, trap, null) →
   "làm được gì ngay" vài ví dụ → mục "không có trong đề" (giới hạn) + lỗ hổng đang mở.
   Note này để PAIR cùng nhìn — trả lời câu nào cũng chua "nguồn: #n".
4. **Đăng ký `../../registry.md`** — trạng thái `scaffolding`.
5. **PHIÊN SCAFFOLD với lead** (bắt buộc, không dựng mù — craft/05 §EPOCH-0):
   lead đóng vai business hỏi từng câu → main trả lời bằng TOOL THẬT → tool mọc theo nhu cầu
   lộ ra, ghi `scaffold/QA-LOG.md` + `scaffold/TOOL-GAP.md` → tốt nghiệp = trả lời trọn bộ
   câu cơ bản → chưng skill round-0 vào `skills/`.
6. Nếu cùng domain với mission cũ: copy `skills/` + `tools/` từ mission đó làm weight-init,
   ghi `init-from: <mission>@<version>` trong CERTIFY.md — certify cũ KHÔNG mang sang,
   phải re-certify trên loss bài này.

## Cấu trúc (tự chứa trọn bộ)

```
<tên-bài-toán>/
├── BRIEF.md          đề bài gốc
├── config.yaml       extends ../../configs/_base_.yaml + override có lý do
├── TARGET/           loss business — NGƯỜI GIỮ (hiệu chỉnh: ngày + lý do + case)
├── scaffold/         QA-LOG.md + TOOL-GAP.md — biên bản phiên pair-init
├── tools/            toolpack MỘT NGUỒN, 2 lớp (xem tools/README.md)
├── skills/           mỗi skill 1 folder: SKILL.md + versions/ + CERTIFY.md
├── seed/             seeder + validator phân bố + mock data
├── ledger/           HAI SỔ (train ≠ đo) + sổ ngoại lệ + sổ án điểm
└── system/           GOAL contracts (thì-hoàn-thành) + build/ — AI build, người curl gác
```
