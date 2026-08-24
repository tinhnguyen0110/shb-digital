# Sprint 25 — Plan (kickoff 24/8 đêm, lead-kiêm-architect, full-auto theo lệnh sếp)

**Theme:** TRẢ NỢ KỸ THUẬT CÓ LÃI — đóng các finding S24 để lại, tách file phình, nâng embed
lên phase 2a, và MỞ ĐƯỜNG (design-first) cho bài loan_type.

Nguồn: end_sprint_24.md §Backlog. Mọi task đảo được; luật chung như CLAUDE.md + D-140/D-141.

## Task

### T25-1 (backend) — Đồng bộ validate model POST/PATCH
Finding frontend S24: `POST /api/conversations` NHẬN model rác (lượt sau mới chết ~4s),
`PATCH` cùng model trả `400 bad_model`. Tạo lọt, sửa chặn — lệch. Sửa: POST dùng CÙNG đường
kiểm với PATCH (một nguồn validate, không copy). Lưu ý: đường ép-lỗi của tester T24-4 dùng
chính lỗ này (model rác qua POST) — sau khi vá, cách ép lượt-lỗi tất định là qua PATCH? KHÔNG:
PATCH cũng chặn. Vậy phải giữ MỘT đường ép lỗi cho test/verify (vd model hợp lệ nhưng provider
chết) — TÌM và ghi vào báo cáo cách ép mới TRƯỚC khi vá, đừng vá xong mới phát hiện mất đồ nghề
đo. Integration test 2 chiều.

### T25-2 (backend) — conftest bỏ im lặng (thi hành D-141)
`tests/conftest.py:101`: bỏ `capture_output=True` nuốt log — in 1 dòng rõ khi auto-migrate
(`"[conftest] alembic upgrade head → shb_test (rev X→Y)"`; không đổi hành vi migrate). Thêm
1 dòng vào output khi rev KHÔNG đổi thì im (tránh noise). Test: chạy pytest thấy dòng log khi
có migration mới.

### T25-3 (backend) — Tách `agent_surface.py` (1048 LOC, waiver S24)
Tách theo KHỐI đã có sẵn trong file: `mount/agent_surface.py` (build 4 khối tờ khai) ·
`mount/customer_wording.py` (CUSTOMER_CLAIM_WORDING + render template + variants) ·
giữ `role_introspect.py` như đang có. LUẬT: refactor THUẦN — 0 đổi hành vi, mọi test hiện có
pass NGUYÊN VẸN không sửa assert (sửa import thì được); export lại tên cũ nếu test/FE import
path cũ. Gỡ waiver trong end_sprint khi xong.

### T25-4 (frontend) — Embed phase 2a
1. `mount({convId})` — gắn widget vào ca có sẵn (~5 dòng + test): nâng verify lượt-lỗi thành
   MỘT đường tự nhiên (điều kiện xét lại đã ghi khi đóng UNVERIFIABLE S24).
2. `mount({theme: 'light'|'dark'|'auto'})` — mặc định 'auto' (hành vi cũ).
3. Reload-mất-mạch: lưu conv_id vào localStorage theo apiBase, reload gắn lại ca cũ (khách
   idle 30' thì thôi — TTL đơn giản, ghi rõ trong EMBED.md).
4. (nếu còn sức) tách `types.ts` 457 LOC theo domain — điều kiện S23 đã cho phép khi có đợt
   refactor chủ đích; KHÔNG bắt buộc trong sprint này.

### T25-5 (backend, SAU T25-1/2/3) — System-prompt variant cho bề mặt widget
S24 quan sát: trợ lý trong widget mời "xem tờ trình trên canvas" — bề mặt không có canvas
(hứa thứ không tồn tại, họ D-128, nguồn = prompt). Hướng: conversations thêm cột `surface`
(default 'full'; widget tạo ca với 'embed' — FE T25-4 gửi kèm); MAIN system prompt thêm ĐÚNG
MỘT đoạn điều kiện khi surface='embed' ("bề mặt này không có canvas/bảng việc — trình bày trọn
trong lời nhắn, đừng mời xem nơi khác"). KHÔNG đổi prompt mặc định cho ca thường (bench khỏi
lệch). Test: ca embed prompt có đoạn đó, ca thường KHÔNG có. Phối hợp field với frontend qua lead.

### T25-6 (backend, DESIGN-FIRST — không code) — Hợp nhất nguồn loan_type 2 đường gated
Đề bài D-120: đường `disburse`/loan_id type-skip vì `loans` không có cột loại vay. VIẾT PROPOSAL
(1 file md trong sprints/): các phương án (thêm cột loans.loan_type + backfill seed? map qua
purpose? bỏ đường loan_id?), tác động lên ~30 money-test, rủi ro N1/LAB, khuyến nghị. Lead duyệt
xong mới code (có thể sang S26).

### T25-7 (tester) — vòng verify + 2 phép đo riêng
Verify từng task khi DONE theo nếp. Riêng: (a) T25-5 đo HÀNH VI thật — tạo ca embed hỏi câu dụ
canvas, bằng chứng dương là câu trả lời tự trọn vẹn, không nhắc canvas (đo cả ca thường làm đối
chứng: vẫn được nhắc canvas); (b) T25-1 xác nhận đồ-nghề-ép-lỗi mới dùng được trước khi cho vá merge.

## Trình tự + cửa sổ
BE queue: T25-1 → T25-2 → T25-3 → T25-5 → T25-6(md). FE song song T25-4. Tester verify cuốn chiếu.
Luật D-141 áp: ai đo thì người kia không pytest. Gate + commit theo task như S24.
