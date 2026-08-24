# Sprint 24 — End (24/8 tối, ~4 giờ, full-auto theo lệnh sếp)

**Theme:** LỜI HỨA THẬT + SỔ ĐỐI CHIẾU BÓNG + ĐƯỜNG NHÚNG.
**Commit:** `6ae7bba` (T24-1+T24-6) · `a10f6a7` (T24-3) · `c1f98b9` (T24-5) · `7a06e76` (T24-4)
· `{{docs}}` (D-131→D-141 + evidence + đóng sprint). Gate + commit: lead-kiêm-architect.

## Số liệu (điều kiện tái lập kèm)
- **BE: 750 passed / 16 skipped / 0 failed (collect 766)** — tester 3-run giống hệt (hash cây
  `801f805b…` kẹp 2 đầu mỗi run, 0-connection, alembic `c7d1e93a54f2` không đổi). Vòng 1 ra
  4-fail XÁC ĐỊNH 3/3 (test cors reload phá identity class) → fix phía-gây → vòng 2 xanh.
- **FE: 407 vitest / typecheck sạch.** Widget build tái lập: 2 máy độc lập cùng ra sha256
  `9f508abe40fc60d7`.
- **Sổ bóng: 27 dòng end-to-end tái lập 2 lô độc lập** (21 loan_id + 6 application_id,
  baseline TRUNCATE-0). ⚠️ Cả 27 đều nhánh NGƯỜI-quyết — deck chỉ được nói "hook bắn thật ở
  nhánh người-quyết", KHÔNG nói "phủ 2 chiều".
- ruff sạch · dup-id 3 passed · `roles/**` 0 thay đổi (N1).

## Kết quả (chi tiết ở evidence + DECISIONS D-131→D-141)
- **T24-1+T24-6**: 7 câu wording khách + máy render từ config sống + mặt admin sửa cùng chuẩn.
  Chữ đi qua 3 vòng tester bẻ TRƯỚC khi ship (H1 chủ-ngữ-hồ-sơ · 3-phiếu-auto-rule bác "mọi đề
  xuất" · tạo→bịa). Bẫy thường trực: 2 cửa tờ khai không được nói ngược nhau (D-139).
- **T24-3**: sổ bóng 3 luật (ngoài-tx · mẫu-số-tự-báo · verdict_scope=owner). Schema 2 khoá từ
  phép đo 73/61/12. Test đắt nhất: biên nhận GIỐNG HỆT từng field dù sổ chết.
- **T24-5**: CORS allowlist, wildcard chặn tầng parse sau khi review-untrusted bắt lỗ THẬT
  (Starlette echo origin — comment gốc sai). 28 test 2 file, mutation-check 2 chiều.
- **T24-4**: widget nhúng 1 file chạy thật (OTP + stream + ca thật đối chiếu app chính);
  2 bug tự bắt vòng Chrome; CSS scope tại build sau FAIL tester (lỗi chỉ lộ trên host thật).

## Sự cố vận hành trong sprint (đều đã đóng, bài học vào DECISIONS/memory)
1. **Spawn nhầm backend-3** khi backend-2 đang trong lượt dài (im lặng 2.5h ≠ chết) → 2 backend
   song song, kill nhầm process sống, 2-head alembic. Dọn: stand-down → footprint → shutdown có
   sếp xác nhận. Công backend-3 được giữ (bản 1b, cụm CORS). → D-140 (luật [STATUS] 30 phút).
2. **conftest tự alembic khi có TEST_DATABASE_URL** — bài test thuần đọc markdown migrate cả DB,
   phá lời khai "chưa chạy DDL". → D-141 (cấm-ghi = cấm pytest; backlog bỏ im lặng conftest).
3. **Test cors reload phá identity class** → 4 test OTP vô tội đỏ xác định. Fix phía-gây +
   guard soát IDENTITY (không chỉ giá trị).

## Sổ ngoại lệ MỚI của S24
| Mục | Lý do | Ngày | Duyệt | Xét lại |
|---|---|---|---|---|
| `agent_surface.py` 1048 LOC (>400) | file lớn dần qua T23-1a→T24-6, giữa-sprint không tách | 24/8 | lead-kiêm-architect | S25: tách theo khối (surface build / wording / introspect) |

(UNVERIFIABLE lượt-lỗi-widget KHÔNG vào sổ — tester ĐÓNG bằng ghép 2 mảnh tự đo + xác minh mối
nối; nâng lên "một đường tự nhiên" khi widget nhận convId ở phase 2.)

## Backlog S25 (từ finding sprint này)
1. BE validate model lệch: POST /api/conversations NHẬN model rác, PATCH chặn 400 — đồng bộ.
2. conftest: bỏ capture_output im lặng khi auto-migrate (D-141).
3. Embed phase 2: `mount({convId})` (~5 dòng, nâng verify lượt-lỗi thành đường tự nhiên) ·
   system-prompt variant cho bề mặt widget (trợ lý đang hứa canvas không tồn tại — cùng họ
   D-128, nguồn là prompt) · theme param · reload-mất-mạch.
4. Tách `agent_surface.py` + `types.ts` (waiver S23).
5. Hợp nhất 2 đường gated về 1 nguồn loan_type (điều kiện tiên quyết cân nhắc bật tier-2 — D-120).
6. Đa dạng hoá seed interaction_notes (76 mẫu lặp/2215).
