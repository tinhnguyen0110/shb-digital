# S28 phase 2 — tiêu chí đo TRƯỚC KHI THẤY CODE (tester, pre-register)

Viết lúc CHƯA task nào DONE, dựa trên nội dung dispatch team-lead gửi (6 task: T28-4..T28-9).
Cuốn chiếu — verify từng task ngay khi route sang, không chờ đủ lô.

---

## T28-4 (backend-2) — trigger PG `assumption_changes` vết đổi knob

- **Ca chính:** `UPDATE assumptions SET value=... WHERE key='tier2_auto_enabled'` (hoặc knob khác)
  trên `TEST_DATABASE_URL` (KHÔNG đụng DB chính) → SELECT lại bảng `assumption_changes` (hoặc tên
  bảng thật backend-2 đặt) → dòng mới PHẢI có `old_value` = giá trị TRƯỚC, `new_value` = giá trị
  SAU, đúng `key`, timestamp hợp lý.
- **`app_source` (hay tên cột tương đương) PHẢI là NULL/không suy diễn danh tính** — vì kết nối PG
  dùng chung 1 user (`shb`), trigger KHÔNG thể biết ai (người/tool nào) thực sự gõ UPDATE — nếu
  code/docstring/UI SUY RA hay NGỤ Ý "ai đổi" từ nguồn không đáng tin (vd hardcode "admin", hay
  đọc session var không tồn tại ở DB-level) → FAIL (giả mạo bằng chứng thanh tra, nguy hơn không
  có vết).
- **Soát wording docstring/comment:** không được viết kiểu "ghi lại AI đổi" nếu thực chất chỉ ghi
  "CÁI GÌ đổi, LÚC NÀO" — quá lời so với cái trigger thật làm được.
- **Ca đối chứng:** UPDATE 1 cột KHÔNG phải `value` (nếu bảng có cột khác) → KHÔNG được sinh dòng
  vết (trigger phải bắt đúng cột, không bắt bừa mọi UPDATE).
- **Fail-closed đã khai:** thử tình huống trigger lỗi (nếu dựng được rẻ) → UPDATE gốc có bị chặn
  theo hay vẫn qua? Dispatch nói "fail-closed" — nghĩa là trigger lỗi PHẢI chặn UPDATE gốc luôn
  (transaction rollback), không phải "UPDATE qua, vết thì mất". Verify bằng cách đọc định nghĩa
  trigger (BEFORE/AFTER, RAISE EXCEPTION khi nào) trước khi kết luận, không đoán từ tên biến.

## T28-5 (backend-2) — conv-detail bỏ 4-connect-tuần-tự

- **KHÔNG tin số "trước/sau" backend-2 tự báo** — tự đo lại BẰNG ĐÚNG PHƯƠNG PHÁP đã dùng ở
  `sprints/evidence/t28-3/PERF-BASELINE.md` (script Python `urllib`+`http.cookiejar`, cùng conv_id
  test hoặc conv_id mới tương đương, cùng auth admin/admin). Team-lead chốt: **median 5 lần** đủ
  cho so sánh nhanh (không cần lại n=25 p50/p95 đầy đủ, nhưng nếu chênh lệch không rõ ràng thì
  nâng n lên cho chắc).
  - **Baseline đã có:** p50=65.0ms (n=25, xem PERF-BASELINE.md §TOP-3 #2).
  - **Kỳ vọng sau fix:** nếu đúng hướng "gather song song + pool", median mới phải RÕ RỆT thấp
    hơn — gần với endpoint list (14ms) hơn là 65ms cũ. Cải thiện <20% thì KHÔNG đạt kỳ vọng dispatch
    ("có số đo trước/sau" ngụ ý cải thiện đáng kể, không phải noise).
- **Đọc code xác nhận CƠ CHẾ đổi đúng như khai** (gather thật hay pool thật) — không chỉ tin số đo
  nhanh hơn mà không biết vì sao (số nhanh hơn có thể do cache OS/warm connection ngẫu nhiên).
- **Regression:** response SHAPE giữ nguyên (`{conversation, messages, tasks, cards}`) — đổi cơ chế
  gọi không được đổi field nào.

## T28-6 + T28-7 (frontend) — CustomerGuarantees + ẩn cụm cost/token/tool-call/ModelSelect theo role

- **Phiên KHÁCH** (`khach-demo@example.test`, browser đang ở admin — tự đổi phiên, logout thật rồi
  OTP `222222`): CustomerGuarantees hiển thị đọc từ `/api/agent-surface/customer` (không phải bản
  admin-only cũ) — verify bằng `read_network_requests` xem đúng endpoint được gọi, KHÔNG đọc UI
  đoán.
- **2 chuỗi wording NGUYÊN VĂN team-lead đã gửi (so khớp từng ký tự, kể cả dấu gạch dài "—"):**
  1. Tiêu đề khu vực: `Cam kết an toàn của trợ lý`
  2. Câu lỗi khi không tải được: `Chưa tải được nội dung cam kết. Anh/chị tải lại trang để xem —
     các giới hạn an toàn của trợ lý vẫn được hệ thống thi hành bình thường.`
  **Chấm ý nghĩa, không chỉ mặt chữ:** câu lỗi ĐƯỢC PHÉP nói "vẫn được thi hành" (phanh nằm
  server-side, không phụ thuộc hiển thị) — nếu FE tự ý đổi thành lời hứa MẠNH HƠN (kiểu "tuyệt đối
  an toàn", "không thể bị vượt qua") → FAIL wording (over-promise, đúng lớp lỗi H3/H4 đã bắt ở
  T24-2 trước đây — không lặp lại).
- **Cụm cost/token/tool-call + ModelSelect PHẢI ẨN** ở mọi màn khách chạm tới (chat, canvas nếu
  có). Kiểm bằng `read_page`/DOM query, không suy từ ảnh chụp màn hình.
- **Đối chứng ADMIN KHÔNG bị ẩn nhầm** — sau khi xong phiên khách, đổi lại phiên admin (hoặc mở
  tab riêng), xác nhận Control Tower/các view admin VẪN thấy đủ cost/token/tool-call/ModelSelect —
  đây là ca thử THEN CHỐT của T28-7 (ẩn theo ROLE, không phải ẩn toàn cục — code tắt nhầm khỏi
  admin là FAIL nặng, mất hẳn 1 tính năng vận hành).

## T28-11 (frontend, CHÈN sau T28-6, trước T28-8) — khối cam kết → dòng nhỏ + modal (lệnh sếp)

**CẬP NHẬT TIÊU CHÍ (đè lên phần CustomerGuarantees cũ ở T28-6):** khối 6 cam kết TO che chat →
sếp yêu cầu đổi hẳn UI. **ĐỪNG FAIL "khối cam kết biến mất khỏi đầu cột chat" — đây là CHỦ ĐÍCH.**

Ca chấm mới:
1. Chat KHÔNG bị che (khối cũ không còn chiếm chỗ đầu cột — verify bằng đo chiều cao/vị trí thật,
   không đoán mắt).
2. Dòng nhỏ muted `Trợ lý làm việc trong giới hạn ngân hàng cho phép · Xem cam kết an toàn` hiện
   NGAY CẢ KHI API lỗi (dòng nhỏ KHÔNG phụ thuộc gọi API — verify bằng chặn/lỗi hoá
   `getCustomerGuarantees` rồi soát dòng nhỏ vẫn còn).
3. Bấm mở popover/modal → đủ 6 câu NGUYÊN VĂN byte-exact (so với response thật `/api/agent-
   surface/customer`, không chỉ đếm số câu).
4. Embed CÙNG hành vi (dòng nhỏ + modal, không phải khối to như trước).
5. `wording_status` khác `'approved'` (vd `'draft'`) → MỞ MODAL mới thấy câu lỗi-tải (gộp mục 7
   T28-6 cũ vào đây — amendment giờ nằm ở modal, không phải khối tĩnh nữa).

## T28-8 (frontend) — header "— anh/chị vẫn có thể nhắn thêm" khi teamWorking

- Tạo/dùng 1 ca đang có sub-agent chạy (`teamWorking`=true tương đương trạng thái tasks running) →
  header PHẢI hiện đúng câu, và **ô nhập liệu THẬT SỰ còn gõ được** (không chỉ hiện chữ mà input
  bị khoá ngầm — kiểm `disabled` thật, không đọc text).
- Ca đối chứng: không có sub-agent chạy → KHÔNG hiện câu này (tránh hiện thừa gây khó hiểu).
- P3-2 header-trễ: "fix-nếu-rẻ" — nếu backend-2/frontend báo đã fix, verify độ trễ thật (đo bằng
  timestamp DOM cập nhật vs event gốc), không nhận lời khai "đã nhanh hơn".

## T28-9 (frontend) — embed demo host theme light + Lobby3D (canvas "Đội làm việc") bám theme

**SỬA LẠI sau khi đọc code thật (PREP gốc hiểu sai ý "nền 3D theo dark" — thực ra nghĩa là "nền 3D
BÁM THEO chế độ dark/light", KHÔNG PHẢI "giữ cứng màu dark").** `Lobby3D.tsx` là 3D trong tab "Đội
làm việc" của Canvas (KHÁC hẳn 3D hero ở landing page marketing — cái đó team-lead từng nói giữ
nguyên, không liên quan T28-9 này).

- `embed-demo.html`: `mount({..., theme: 'light'})` tường minh, khớp nền host tô cứng sáng — verify
  đọc code (đơn giản, không cần browser).
- `Lobby3D.tsx`: nền scene 3D đọc CSS custom property `--p1` TẠI NODE (không phải :root), có
  fallback khi đọc rỗng/lỗi, và có listener `themechange` để VẼ LẠI NGAY khi đổi theme lúc đang
  xem (không cần reload). Verify: (1) mount canvas ở light → màu nền khớp token light; (2) bấm
  toggle dark NGAY TRONG PHIÊN → nền 3D đổi màu THEO, không cần F5; (3) đọc `scene.background`/hex
  thật qua canvas hoặc qua hook debug nếu lộ được, không đoán từ ảnh chụp screenshot thuần — nếu
  không lấy được hex thật thì dùng đối chứng ảnh chụp 2 theme cạnh nhau + ghi rõ mức bằng chứng.

---

## Kỷ luật đo chung (không đổi từ PREP trước)
- 127.0.0.1, không localhost (D-151). Tab-health check trước khi quy kết wedge.
- Đối chứng dương ở MỌI phép đo có thể ra rỗng/0/ẩn-đúng (ẩn đúng khác ẩn-vì-lỗi-load).
- Không tin lời khai số liệu — tự đo lại nếu là con số (T28-4 vết, T28-5 latency).
- Wording 2 chuỗi T28-6: xin nguyên văn team-lead trước khi so khớp, không đoán.
