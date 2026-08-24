# Sprint 26 — Plan (kickoff 25/8 ~01:25, cron tự-vận-hành, hướng sếp duyệt 25/8)

**Theme:** CHUÔNG CỬA, KHÔNG ỐNG DẪN — phiếu duyệt của agent reo được ở hệ NGOÀI mà quyết định
vẫn quay về phanh; Tower có con số máy-trùng-người đầu tiên; trả nốt 2 khoản nợ file.

Luận điểm phục vụ: "ngân hàng không phải đổi gì" — không xây workbench RM (sếp chốt), chỉ nối.
Ý gốc PR-9 nhóm D: webhook ra ngoài chỉ mang field vô hại, KHÔNG PII, mọi quyết định quay về.

## Task

### T26-1 (backend) — Doorbell: chuông cửa webhook cho phiếu chờ duyệt
- Khi `approvals` sinh phiếu `pending` (đường gated): bắn POST tới `SHB_DOORBELL_URL` (env,
  RỖNG = TẮT hẳn — 0 đổi hành vi mặc định, cùng khuôn SHB_EMBED_ORIGINS). Payload ĐÚNG 5 field
  vô hại: `approval_id · action · status · created_at · tower_url` (link mở Tower để NGƯỜI
  duyệt). **KHÔNG PII, KHÔNG amount, KHÔNG tên khách** — chuông báo CÓ VIỆC, không kể việc gì.
- **NGOÀI tx** (post-commit best-effort 2 lớp chắn — cùng luật sổ bóng D-135/LUẬT-1): chuông
  hỏng KHÔNG bao giờ chặn phiếu. Timeout ngắn (2s), 1 retry, hỏng → log + thôi.
- **Chuông KHÔNG phải ống dẫn**: khõng có endpoint nhận-quyết-định mới — người bấm link, đăng
  nhập Tower, duyệt qua ĐÚNG đường `decide` hiện có (authz nguyên vẹn). Ghi luật này vào
  DECISIONS ngay (đường quyết định duy nhất, chuông chỉ read-only-notify).
- Test: env rỗng 0 bắn · có env → payload đúng 5 field + không PII (scanner pattern như T25-8)
  · receiver chết/chậm → phiếu vẫn sinh nguyên vẹn (bài biên-nhận-giống-hệt) · retry 1 lần.
- Demo receiver: script nhỏ `scripts/doorbell_echo.py` (in ra console — đóng vai "hệ của
  ngân hàng") để demo + tester dùng.

### T26-2 (frontend) — Tower: ô Shadow-agreement + nguồn chuông
- Ô số trong Control Tower đọc `GET /api/stats/shadow-agreement` (API có sẵn T24-3): hiện
  `agreement_rate` (null → "chưa đủ dữ liệu so sánh", KHÔNG hiện 0%) + `comparable_rows` +
  các rổ `excluded` — mẫu số tự báo lên màn hình, đúng D-134.
- 1 dòng trạng thái chuông (đọc từ /api/ready mở rộng? KHÔNG — đơn giản: hiện trong ô config
  admin đã có nếu sẵn; không thì bỏ qua, đừng phình).
- Vitest + tự verify Chrome (127.0.0.1). KHÔNG đụng backend/.

### T26-3 (backend, sau T26-1) — Tách agent_surface Khối 1-3 / Khối 4 → cả hai ≤400, GỠ waiver.
Refactor thuần như T25-3 (bài shim-monkeypatch D-148 áp dụng).

### T26-4 (backend, khảo sát 30' rồi làm nếu VỎ-own) — seed notes + chuỗi nhạy cảm cũ
(a) Xác định nguồn seed `interaction_notes`: nếu thuộc LAB (`roles/**`/sibling repo) → chỉ VIẾT
ĐỀ XUẤT, không sửa (N1); nếu VỎ-own → đa dạng hoá 76 mẫu lặp. (b) Chuỗi `/home/...` trong
messages lịch sử: quyết định ĐÃ CHỐT hướng ẨN KHI HIỂN THỊ (lọc ở API đọc messages — pattern
scanner T25-8 tái dùng), không viết lại data.

### T26-5 (tester) — verify cuốn chiếu + 2 phép đo riêng
(a) Doorbell end-to-end bằng receiver thật (doorbell_echo): phiếu pending → chuông reo đúng
5 field + 0 PII (scanner) → người duyệt qua Tower → tiền đi đúng đường cũ; và chiều hỏng:
giết receiver → phiếu vẫn nguyên. (b) Ô shadow-agreement FE khớp API từng con số, ca null
hiện đúng chữ. Luật cửa sổ D-141/141b như cũ.

## Gate & flow — như CLAUDE.md. Commit theo task. Số đo lại cuối sprint cho deck (architect có
script collect-facts chờ).
