# Sprint 25 — End (24/8 đêm → 25/8 rạng sáng, full-auto + cron tự-vận-hành)

**Theme:** TRẢ NỢ KỸ THUẬT CÓ LÃI. **Commit:** `236bc65` (T25-2) · `f94e9b8` (T25-3) · `13d7a3c`
(T25-1+6b+8+5) · `929b0a7` (T25-4) · `{{docs}}`. Gate: lead-kiêm-architect. **D-142→D-151.**

## Số liệu (điều kiện tái lập kèm)
- **BE: 792 passed / 16 skipped / 0 failed** (81.8s, solo, mốc dừng-ghi 00:34:59, heads=1).
- **FE: 429 vitest** · widget build tái lập trùng hash `cc9d8db6` trên 2 máy độc lập.
- **Khoá LAB: 17/17, 0 skip** (5 role, 4 nhóm; lệnh tái tạo trong handoff/01 — số 20/20 cũ là
  stale từ S22, đã sửa).
- Đo hành vi (pre-registered, tiêu chí tasks-hết-running): **canvas thường 5/5 baseline → sau
  T25-5: embed 0/5, thường 3/5 còn nhắc (phép đo sống), kiểm-soát-âm 3/3, embed DÀI HƠN**
  (1786 vs 1487 ký tự — bác giả thuyết né-bằng-nói-cụt).
- Sổ bóng: dòng `skipped_no_source` THẬT đầu tiên (ca gated đường loan_id, reason khớp phiếu).

## Kết quả
- T25-1: validate parity POST/PATCH + quy trình 3-nhịp đồ-nghề-đo (D-142, D-150).
- T25-2: conftest tự khai auto-migrate + hỏng-kêu-to (D-147).
- T25-3: tách customer_wording (1048→836+285); bài shim-không-giữ-monkeypatch (D-148).
- T25-5: surface presentation-only 3 tầng ghi luật (D-146) + shape-lock 2 endpoint (D-149).
- T25-6b: type_check hiện hình + E vá có-data-không-đọc + **H1#4 vết kiểm toán** (D-143/D-144)
  — luật "lời hứa chỉ nói điều cơ chế kiểm" giờ phủ đủ 4 mặt: khách → admin → sổ bóng → audit.
- T25-8: choke-point chặn rò nội bộ ra message khách, kỹ thuật vào log (D-145).
- T25-4: embed 2a (convId/theme/reload-giữ-mạch/guard config) — **waiver S24 KÝ GỠ** bằng
  đường tự nhiên.

## Sự cố vận hành (đã đóng, có luật mới)
1. Baseline đo hỏng vì uvicorn --reload restart khi backend gõ code → **D-141b/D-151: cửa sổ
   đóng-băng-process, mốc giờ tường minh, tiêu chí tasks-done, tab-health, 127.0.0.1**.
2. Browser route nhầm sang máy Mac (2 extension cùng account) → select_browser theo deviceId.
3. Mâu thuẫn 2 phép đo surface-GET → CẢ HAI ĐÚNG ở 2 tầng shape (giả thuyết + phép bác, tester
   tự rút finding) → test khoá shape (D-149).

## Sổ ngoại lệ
| Mục | Trạng thái |
|---|---|
| `agent_surface.py` | GIỮ + HẠ MỨC (1048→836); tách Khối 1-3/4 = backlog S26 |
| (S23) vitest EXIT=1 Canvas.tsx · media-query window-hidden | giữ nguyên, điều kiện cũ |

## CHỜ SẾP (không chặn)
- 2 câu nghiệp vụ loan_type (LAB bổ sung được? lệch-loại có hợp lệ?) — proposal §6.
- Backup LAB + memory (1 ổ đĩa).

## Backlog S26 (kickoff kế tiếp — hướng sếp đã duyệt 25/8)
1. **Adapter chuông-cửa**: phiếu gated bắn webhook 5-field vô hại (không PII) ra hệ duyệt ngoài,
   quyết định quay về phanh — demo "ngân hàng không phải đổi gì". KHÔNG xây workbench RM.
2. Polish cửa-duyệt-hành-động-agent (Tower) phục vụ luận điểm trên.
3. Tách tiếp agent_surface Khối 1-3/4 (→≤400) · types.ts (FE lặng).
4. Tích luỹ sổ bóng → số "máy trùng người %" đầu tiên cho deck.
5. Đa dạng hoá seed interaction_notes · rà chuỗi nhạy cảm messages lịch sử.
6. Embed phase 3: per-root config · cảnh báo ca lệch surface.
