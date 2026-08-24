# PROPOSAL T26-4(a) — `interaction_notes` lặp mẫu: nguồn thuộc LAB, VỎ không tự sửa

**Trạng thái:** ĐỀ XUẤT (N1 — nguồn thuộc LAB, VỎ chỉ được đề xuất). **Người viết:** backend ·
**Ngày:** 25/8 · **Nền:** D-08 (LAB seed read-only), plan S26 §T26-4(a).

---

## 1. Kết luận khảo sát: **LAB-own → KHÔNG sửa, chỉ đề xuất**

Đo trên `shb` (Postgres, VỎ):
```
interaction_notes: rows=2215 | distinct note_text=76 | distinct owner_id=35
```
Đo trên **chính nguồn LAB** (`shb-digital-experts/missions/shb-132/seed/shb-132.db`, mở `mode=ro`):
```
interaction_notes: rows=2215 | distinct note_text=76 | distinct owner_id=35
   lặp 71x: "Khách hỏi thủ tục ủy quyền giao dịch cho người thân."
   lặp 65x: "Khách gửi tiết kiệm 200tr kỳ hạn 6 tháng."
   lặp 64x: "Nhắc lịch trả nợ kỳ này, khách xác nhận sẽ chuyển đúng hạn."
```
**Hai con số TRÙNG KHÍT** ⇒ độ lặp KHÔNG do `seed_from_lab.py` sinh ra; nó **có sẵn trong LAB
seed**. `seed_from_lab.py:104` chỉ chép nguyên 7 cột sang PG, không nhân bản gì.

⇒ Theo N1/D-08, VỎ **không sửa** dữ liệu này. File này là phần "đề xuất" mà plan cho phép.

## 2. Vì sao đáng sửa (ở phía LAB)

`notes_search` là tool đọc **sổ tay RM** — dữ liệu nhạy nhất hệ (D-68), và là thứ demo hay dùng để
cho thấy "trợ lý nhớ được lịch sử tiếp xúc khách". Với 2215 dòng mà chỉ 76 câu khác nhau:
- **trung bình mỗi câu lặp ~29 lần**, nên hai khách bất kỳ rất dễ có ghi chú y hệt nhau → người
  xem demo có thể kết luận "dữ liệu giả" đúng lúc ta muốn họ tin điều ngược lại;
- **semantic-search (D-124) mất ý nghĩa**: 76 vector khác nhau cho 2215 dòng thì top-k gần như luôn
  trả về cùng một cụm, không phân biệt được khách — tính năng trông như hỏng trong khi nó đúng;
- ghi chú không tham chiếu gì tới **hồ sơ/khoản vay thật của chính khách đó**, nên không dựng được
  ca demo "RM ghi X, hệ thống đối chiếu ra Y".

## 3. Đề xuất cho LAB (không phải lệnh — LAB quyết)

1. **Nâng độ đa dạng lên ~1 câu/khách/tháng**: sinh theo TEMPLATE có tham số lấy từ chính hàng của
   khách đó (`applications.loan_type`, `loans.outstanding`, `customers.segment`) — ví dụ *"Khách hỏi
   lịch trả nợ khoản {loan_id}, dư nợ còn {outstanding}"*. Giữ giọng RM, chỉ đổi tham số.
2. **Neo thời gian theo mốc thật**: `ts` bám `applications.created_at` của cùng khách (trước/sau vài
   ngày) thay vì rải đều — để dòng thời gian trong demo đọc có nhân quả.
3. **Chừa ~5% ghi chú "xấu" có chủ đích** (viết tắt, thiếu chủ ngữ, sai chính tả) — hệ thật có, và
   nó làm phép đo retrieval trung thực hơn.
4. **Giữ nguyên 76 câu hiện có** làm nền: đây là thay đổi CỘNG THÊM, không viết đè — mọi test/eval
   đang neo vào câu cũ không được gãy.

## 4. Nếu LAB không nhận, VỎ làm được gì (đảo được, không phạm N1)

Không đụng bảng, chỉ **chọn mẫu khi demo**: chuẩn bị danh sách 3-5 `owner_id` mà ghi chú tình cờ ít
trùng nhất, dùng đúng những khách đó trong kịch bản trình diễn. Rẻ, không sửa dữ liệu ai, nhưng
**không** giải quyết vấn đề semantic-search — chỉ tránh được nó trên sân khấu.

## 5. Câu cần LAB/lead trả lời

1. LAB có kế hoạch làm giàu `interaction_notes` đời sau không? (Có → VỎ đợi, không làm gì.)
2. Nếu không, lead có muốn VỎ tự seed **bảng phụ riêng** (không đụng `interaction_notes`) để demo
   semantic-search? — đây là **thêm primitive**, cần duyệt theo SPEC §2, tao không tự làm.
