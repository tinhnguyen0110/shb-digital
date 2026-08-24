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
| `06-an-so.md` | **Những gì hệ này VẪN CHƯA BIẾT** — 10 ẩn số, mỗi cái ghi rõ biết gì / không biết gì / cách rẻ nhất để biết / hậu quả nếu đoán sai | **Đọc ngay sau `01`** — đây là chỗ dễ ngã nhất |
| `07-runbook-demo.md` | **Checklist trước/trong giờ diễn + bảng sự cố nhanh** — mọi mục đều từ sự cố/số đo thật (warm-up model, rate-limit OTP, bẫy mock FE, knob chính sách) | Người cầm máy ngày demo đọc TRƯỚC GIỜ DIỄN |

## Ba câu tóm tắt cả phiên

1. **Hệ đã đi trọn hành trình đầu-cuối lần đầu tiên** (khách nộp → thẩm định → phiếu → người
   duyệt → giải ngân → biên nhận), và có số liệu thời gian thật cho từng chặng.
2. **Bốn sprint đóng trong hai ngày** (S18→S21) cộng đợt dọn nợ S22, trong đó verdict "không
   chứng minh được" của S18 được **lật thành chứng minh được** ở S21 sau khi dọn xong thứ che
   khuất phép đo.
3. **Luận điểm sản phẩm được chốt**: *một agent sống được trong ngân hàng không phải vì nó
   thông minh, mà vì cái harness, cái tool nó được phép dùng, và cái data nó được phép chạm.*
   Từ luận điểm đó ra thước quyết định cho mọi việc kế tiếp.

## Trạng thái chốt lúc viết handoff (cập nhật ~15:45 ngày 24/8)

- HEAD `cfcf10c`, S22 đã push `private` (remote `origin` khoá push từ 19/7).
- BE **634 pass / 1 fail phụ-thuộc-thứ-tự** (xem `01`), FE **348 pass**, ruff sạch, LAB 17/17 (xem `01` — số 20 cũ stale).
- Sổ quyết định **D-1 → D-119**.
- Sprint đóng: S1→S22 + đợt eval 23-8.
- **S23 ĐANG CHẠY** — màn hình cho thấy CÁI LỒNG. Chi tiết `03-pr9-danh-gia.md` + `02-nhat-ky-phien.md`.
- **Cập nhật ~18:10 24/8:** baseline SẠCH mới **701 pass / 16 skip / 0 fail (717 collected)** —
  3-run tester + solo backend-2 khớp tuyệt đối (thay số 634 cũ ở dòng trên). Lô S23 đã
  tester-100%, đang chờ architect gate+commit. Ẩn số #2 ĐÓNG, #11 hạ cấp (xem `06`).

## Nếu chỉ có 2 phút, đọc đúng 3 thứ này

1. **Luận điểm** (`04`): *agent sống được trong ngân hàng nhờ CÁI LỒNG, không nhờ BỘ NÃO* —
   có bằng chứng: bench cho thấy phanh giữ trên CẢ HAI kiến trúc, và model 9B on-prem chạy được
   vai Pháp lý với 6 tool thật.
2. **Thước quyết định** (`03`): *thu hẹp quyền agent hoặc làm dấu vết rõ hơn → LẤY; nới rộng thứ
   agent chạm được hoặc làm mờ ai đang cầm luật → BỎ.*
3. **Lớp lỗi tốn thời gian nhất** (`05`): phép đo sai trước đối tượng sai — 4 vòng săn một con
   bug **không hề tồn tại**. Ba dấu hiệu nhận ra sớm nằm ở `05 §A1`.
