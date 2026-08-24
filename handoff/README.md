# HANDOFF — phiên team-lead 23–24/8/2026

Thư mục này ghi lại **phiên làm việc của team-lead** (session chính, proxy của user) trong
hai ngày 23–24/8/2026, đủ chi tiết để một người/agent tiếp quản không phải dò lại từ đầu.

## Đọc theo thứ tự nào

| File | Nội dung | Đọc khi |
|---|---|---|
| `01-trang-thai-hien-tai.md` | Hệ đang ở đâu, số liệu thật, ai đang làm gì, việc gì đang chờ ai | **Đọc trước tiên** |
| `02-nhat-ky-phien.md` | Chuyện gì đã xảy ra, theo trình tự, kèm lý do từng quyết định | Muốn hiểu vì sao hệ thành ra thế này |
| `03-pr9-danh-gia.md` | Mổ trọn nhánh phát triển song song PR#9: lấy gì, bỏ gì, vì sao | Trước khi đụng bất cứ thứ gì liên quan PR#9 |
| `04-luan-diem-san-pham.md` | Luận điểm sản phẩm user chốt + các lập luận dẫn tới nó | Trước khi quyết hướng đi hoặc viết deck |
| `05-bai-hoc-va-su-co.md` | Sự cố đã xảy ra và bài học đã trả giá | Trước khi lặp lại một loại việc đã từng hỏng |

## Ba câu tóm tắt cả phiên

1. **Hệ đã đi trọn hành trình đầu-cuối lần đầu tiên** (khách nộp → thẩm định → phiếu → người
   duyệt → giải ngân → biên nhận), và có số liệu thời gian thật cho từng chặng.
2. **Bốn sprint đóng trong hai ngày** (S18→S21) cộng đợt dọn nợ S22, trong đó verdict "không
   chứng minh được" của S18 được **lật thành chứng minh được** ở S21 sau khi dọn xong thứ che
   khuất phép đo.
3. **Luận điểm sản phẩm được chốt**: *một agent sống được trong ngân hàng không phải vì nó
   thông minh, mà vì cái harness, cái tool nó được phép dùng, và cái data nó được phép chạm.*
   Từ luận điểm đó ra thước quyết định cho mọi việc kế tiếp.

## Trạng thái chốt lúc viết handoff

- HEAD `26c837e`, đã push `private` (remote `origin` khoá push từ 19/7).
- BE **622 test pass**, FE **336 pass**, ruff sạch, 4 khoá đồng bộ LAB 20/20.
- Sổ quyết định **D-1 → D-119**.
- Sprint đóng: S1→S21 + đợt eval 23-8. **S22 đang chạy** (dọn nợ tài liệu/cấu hình).
- **S23 đã được duyệt, chờ architect nộp plan** — nội dung ở `03-pr9-danh-gia.md`.
