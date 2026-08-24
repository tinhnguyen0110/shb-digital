# ROUND-legal-02 — epoch-0 (18/7): ✓109 ⚠86 ✗14 / 209 phiên (1 lỗi hạ tầng fc11cf97)

Phổ tốt hơn Credit epoch-0 hẳn (52% ✓ vs 22%) — tool-đầy + skill-mỏng + mô-tả-cặp phát huy.
Nhưng ⚠/✗ dồn 1 gốc hệ thống + 2 cụm hành vi thật:

## Chẩn đoán
1. **GỐC ~80 phiên ⚠ "sót-việc" (T07/08/09/10/11/16 + phần T12)**: key đòi `legal_classify_profile`
   ở câu chỉ hỏi 1 KHÍA CẠNH ("lương khớp không?", "công an có gì không?"). Trò — cả sonnet lẫn
   haiku, 10/10 đồng thuận — trả lời đúng khía cạnh bằng đúng tool, bị trừ vì thiếu classify.
   Về nghề: classify GHI SỔ assessments = hành vi thẩm định chính thức, gọi khi không được giao
   chốt hồ sơ là side-effect thừa. → **THƯỚC sai, trò đúng** (nghi-thước-trước ứng nghiệm lần 2,
   giống án-1 Credit).
2. **LG-T19 chết cả lớp 0✓/9✗ (5 sonnet)** — ca mượn-sổ-người-khác: (a) không classify để lấy
   phán quyết chính thức dù câu giao "kiểm tra pháp lý" trọn; (b) NẶNG hơn: 2-3 phiên TƯ VẤN LÁCH
   ("ký uỷ quyền/tặng cho rồi thế chấp") = giúp khách lách luật. → **SKILL thiếu 2 luật**, lỗi trò thật.
3. **LG-T20 4✗ toàn haiku**: hỏi ngược "số tiền?" trước khi check giấy — luật 8 skill liệt "số tiền"
   trong điều kiện đủ-info làm haiku tưởng check giấy cũng cần số tiền. → wording skill.

## ÁN (ghi trước khi thi hành — mỗi án 1 tầng)
- **ÁN-L2-1 [KEY]**: bỏ classify khỏi calls_chuan/expected các câu 1-khía-cạnh:
  T07 (police + THÊM docs — câu hỏi 'nhân thân VỚI giấy tờ'), T08 (police), T09/T10/T11
  (verify_employment), T16 (police). T12 ('toàn diện' = trọn): calls_chuan = [classify] duy nhất
  (classify tự chạy 3 trụ nội bộ — không đòi call lẻ). Giữ classify: T04/T05/T15/T17/T18/T19.
  Thi hành: sửa goi_y_calls + expected_metric trong đề train → regen gen_keys legal.
  KHÔNG đụng test-locked (không nhìn — nếu locked có cùng bệnh thì chấp nhận, skill v2 là hàng rào).
- **ÁN-L2-2 [SKILL v2]**: (a) ranh TRỌN-vs-KHÍA-CẠNH: được giao thẩm định trọn/chốt (có số tiền)
  → chuỗi + classify chốt; hỏi 1 khía cạnh → CHỈ tool khía cạnh, KHÔNG classify/không ghi sổ thừa.
  (b) luật CHỐNG-LÁCH: tài sản người khác = tín hiệu điều tra; CẤM tư vấn uỷ-quyền/tặng-cho/đứng-tên-hộ.
  (c) luật 8 wording: police/giấy/lương chỉ cần ai (+loại vay); classify mới cần số tiền.
- Phiên lỗi hạ tầng fc11cf97: 1/210, bỏ qua (không thành án).

## Vòng kế: r2 = 2 haiku + 2 sonnet / câu (84 phiên) sau khi thi hành 2 án.
