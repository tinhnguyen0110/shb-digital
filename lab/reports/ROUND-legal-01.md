# ROUND-legal-01 — án auditor đối-kháng (18/7, ~45 call, 0 CRITICAL / 2 MEDIUM / 2 LOW)

Biên lai đầy đủ: tin nhắn tool-auditor-legal 06:2x. PASS đáng giá: biên 2tỷ ±1 đồng chuẩn,
SQL-injection sạch (parameterized), double-write append đúng, disputed→red, 3 trụ khớp DB 100%.

## Án + bản án (tầng TOOL cả 4 — ghi TRƯỚC khi thi hành)

1. **ÁN-L-F1 (MEDIUM) — assumption chết `criminal_record_expiry_years`**: code không dùng
   record_year → án 2015 và án 2026 ra cùng flag. SỬA: phân nhánh theo tuổi án
   (age ≥ expiry → `criminal_conditional_expired` "quá hạn N năm, có thể đã xoá án tích";
   age < expiry → `criminal_recent` "án CHƯA quá hạn — thẩm định kỹ"). Cả 2 vẫn yellow
   (người xem), chỉ khác flag — chính sách giả-thuyết-tag, mentor chưa cho chi tiết.
2. **ÁN-L-F2 (MEDIUM) — B0xx không bao giờ green/auto**: employment luôn yellow vì DN không có
   bản ghi. PHÁN: đây là CHỦ-ĐÍCH-HOÁ chứ không phải sửa-cho-green — thực tế ngân hàng khoản vay
   DN luôn qua người duyệt; lab chưa có tầng xác minh tài chính DN (BCTC). SỬA: criterion đổi
   detail rõ "DN: chưa có cơ chế xác minh tài chính DN — DN luôn qua người duyệt (chính sách lab,
   giả-thuyết-tag)" + mô tả tool khai asymmetry cá-nhân/DN. Hành vi giữ nguyên, hết "âm thầm".
3. **ÁN-L-F3 (LOW-MED) — owner-mismatch tài sản bị hạ cấp lẫn với thiếu giấy**: dùng-nhầm-tài-sản-
   người-khác = tín hiệu gian (di sản án F1 Credit). SỬA: classify bắt code
   `collateral_owner_mismatch` từ docs/credit → criterion RIÊNG {key: collateral_ownership,
   level: RED} → lane red / reject_recommended (vẫn là đề xuất — người quyết cuối).
4. **ÁN-L-F4 (LOW) — purpose_code rỗng ra clear**: `if purpose_code:` falsy lọt.
   SỬA: strip + rỗng → invalid_param (đồng bộ cách chặn enum).

## Nghĩa vụ regression sau fix
Smoke 5 cửa (C004 auto / C027+COL08 human / C018 red / C017 yellow / C001 yellow-null) +
biên 2tỷ ±1 + 4 repro của auditor + 3 ca biên DSCR. Xong mới sang ⑤ ra đề.
