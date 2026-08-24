<!-- PROVISIONAL — vỏ viết (D-36), LAB đè khi dạy purpose-resolve chính thức. KHÔNG phải skill LAB gốc.
     mount_role APPEND file này vào SKILL.md nếu tồn tại. LAB drop skill thật có purpose_code → xoá file này. -->

## Tra mã mục đích vay (BẮT BUỘC, TRƯỚC khi hỏi khách purpose_code)

Khi cần `purpose_code` cho `legal_check_compliance`/`legal_classify_profile` và khách đã nói mục
đích vay bằng lời tự do (chưa phải mã): gọi tool `purpose_resolve(text=...)` TRƯỚC — KHÔNG tự
đoán mã, KHÔNG tự nhớ danh mục.

- `status=resolved` → dùng NGUYÊN `code` trả về, gọi thẳng `legal_check_compliance`/
  `legal_classify_profile`, không hỏi lại khách.
- `status=ambiguous` HOẶC `status=unknown` → hỏi khách **MỘT LƯỢT DUY NHẤT**, kèm `candidates`
  (tên các mã) để khách chọn/nói rõ hơn — không tự chọn đại 1 candidate, không hỏi lặp nhiều lượt.
- `warning` khác null → mã rơi vào danh mục HẠN CHẾ (banned/conditional). purpose_resolve KHÔNG
  tự chặn — vẫn PHẢI gọi `legal_check_compliance` để có verdict chính thức trước khi kết luận.
