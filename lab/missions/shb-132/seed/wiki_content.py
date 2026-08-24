"""wiki_content.py — sinh wiki/ markdown (NGUỒN SỰ THẬT của tri thức văn bản).
Chạy: python3 seed/wiki_content.py  (từ mission root) → ghi wiki/<role>/<slug>.md

Kỷ luật:
- Frontmatter: id/role/title/topic/tags/legal_basis/effective_from/effective_to/replaces/status.
- [[slug]] = cạnh document-graph (căn cứ / thay thế / dẫn chiếu) — parse ở seed_retrieval.py.
- MỌI CON SỐ khớp ground-truth seed (assumptions/products) — số là của bảng, wiki là văn bản
  diễn giải + căn cứ. legal_basis giả lập đều tag gia-thuyet-lab (swap khi SHB cấp bản thật).
- TRAP document-graph: [[uu-dai-tet-68]] căn cứ [[qd-2025-tet]] ĐÃ bị [[qd-2026-laisuat]]
  thay thế → agent đi cạnh phải phát hiện gói tựa văn-bản-chết (khớp products.P005 expired).
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "wiki"

PAGES: dict[str, str] = {}


def page(path: str, front: dict, body: str) -> None:
    fm = "\n".join(f"{k}: {v}" for k, v in front.items() if v is not None)
    PAGES[path] = f"---\n{fm}\n---\n\n{body.strip()}\n"


# ═══════════════════════════ LEGAL ═══════════════════════════

page("legal/tran-cho-vay.md",
     dict(id="tran-cho-vay", role="legal", title="Trần cho vay một khách hàng và nhóm liên quan",
          topic="tran_cho_vay", tags="limit,exposure,tuan-thu",
          legal_basis="Luật TCTD Điều 127 (gia-thuyet-lab)", effective_from="2025-01-01",
          status="active"),
     """
## Trần dư nợ một khách hàng
Tổng dư nợ cấp cho MỘT khách hàng không vượt **15% vốn tự có** của ngân hàng
(assumptions: `single_customer_cap_pct=0.15`, `bank_equity_bil_vnd=50000` tỷ → trần một
khách = **7.500 tỷ VND**).

## Trần dư nợ nhóm khách hàng liên quan
Tổng dư nợ của một khách hàng VÀ NGƯỜI CÓ LIÊN QUAN không vượt **25% vốn tự có**
(assumptions: `related_group_cap_pct=0.25` → trần nhóm = **12.500 tỷ VND**).

Định nghĩa "người có liên quan" và cách tính dư nợ nhóm: xem [[nhom-khach-lien-quan]].

## Luật áp dụng khi thẩm định
1. Khoản vay xin cấp + dư nợ hiện tại của khách ≤ trần một khách.
2. Khoản vay xin cấp + tổng dư nợ CẢ NHÓM liên quan ≤ trần nhóm.
3. Một khoản có thể QUA trần đơn nhưng VỠ trần nhóm — bắt buộc tra quan hệ liên đới
   (tool `legal_related_exposure`) trước khi kết luận, không được tra phẳng từng khách.
""")

page("legal/nhom-khach-lien-quan.md",
     dict(id="nhom-khach-lien-quan", role="legal", title="Nhóm khách hàng liên quan — định nghĩa và cách tính",
          topic="related_party", tags="exposure,quan-he,tuan-thu",
          legal_basis="Luật TCTD Điều 4 (gia-thuyet-lab)", effective_from="2025-01-01",
          status="active"),
     """
## Quan hệ tính là "liên quan"
- **Sở hữu**: cá nhân/pháp nhân sở hữu ≥ 20% vốn điều lệ của pháp nhân khác (`owns_pct`).
- **Điều hành**: chủ tịch / người đại diện pháp luật của pháp nhân.
- **Bảo lãnh**: người bảo lãnh cho nghĩa vụ trả nợ của khách vay.
- **Gia đình**: vợ/chồng, cha mẹ, con của cá nhân vay.

## Cách tính dư nợ nhóm
Dư nợ nhóm = tổng `outstanding` mọi khoản vay ACTIVE của TẤT CẢ thành viên nhóm
(đi quan hệ tới 2 bậc — ví dụ cá nhân → công ty A → công ty B mà A sở hữu ≥20%).

Tool `legal_related_exposure(owner_id)` trả: danh sách thành viên nhóm, đường quan hệ
từng người, tổng dư nợ nhóm, đối chiếu trần tại [[tran-cho-vay]].

## Ví dụ điển hình phải bắt
Doanh nghiệp xin vay sạch hồ sơ, NHƯNG chủ tịch đồng thời sở hữu doanh nghiệp khác
đang dư nợ lớn → cộng nhóm vượt trần → từ chối/trình cấp cao, dù từng khoản riêng lẻ đều đạt.
""")

page("legal/muc-dich-vay-han-che.md",
     dict(id="muc-dich-vay-han-che", role="legal", title="Mục đích vay bị cấm và có điều kiện",
          topic="purpose", tags="muc-dich,tuan-thu",
          legal_basis="TT39/2016/TT-NHNN Điều 8 (gia-thuyet-lab)", effective_from="2025-01-01",
          status="active"),
     """
## Cấm cho vay (banned)
- Đầu cơ bất động sản (`bds_speculation`)
- Cờ bạc / cá cược (`gambling`)
- Đầu tư tiền mã hoá (`crypto_trading`)

## Cho vay CÓ ĐIỀU KIỆN (conditional — cần cấp phê duyệt xét riêng)
- Đầu tư chứng khoán (`securities_investment`)
- Đảo nợ / tái cấp vốn khoản vay khác (`debt_refinance`) — chỉ khi đáp ứng điều kiện
  tái cơ cấu, xem [[co-cau-no]]
- Mở rộng sản xuất kinh doanh (`business_expansion`) — cần phương án kinh doanh

Nguồn máy-đọc: bảng `restricted_purposes` (tool `legal_check_compliance`). Trang này là
diễn giải văn bản; khi kết luận PHẢI dẫn purpose_code từ tool, không tự nhớ danh mục.
""")

page("legal/checklist-giay-to.md",
     dict(id="checklist-giay-to", role="legal", title="Checklist giấy tờ theo loại vay",
          topic="documents", tags="giay-to,ho-so",
          legal_basis="QĐ nội bộ 214/QĐ-SHB (gia-thuyet-lab)", effective_from="2025-06-01",
          status="active"),
     """
## Vay tín chấp/tiêu dùng (consumer)
Bắt buộc: Căn cước công dân (`cccd`) · Chứng minh thu nhập — sao kê lương/HĐLĐ
(`proof_income`). Khuyến nghị: Xác nhận cư trú (`residence`).

## Vay thế chấp (secured)
Bắt buộc: `cccd` · `proof_income` · Giấy chứng nhận quyền sở hữu tài sản — sổ đỏ/hồng
(`ownership_cert`) · Chứng thư định giá (`appraisal_report`).
Có điều kiện: Đăng ký kết hôn (`marriage_cert`) — BẮT BUỘC khi tài sản chung vợ chồng.
Khuyến nghị: `residence`.

## Luật làm việc
- Thiếu giấy BẮT BUỘC → verdict `needs_docs`, KHÔNG duyệt tiếp — không du di kể cả khách quen.
- Nguồn máy-đọc: bảng `legal_requirements` (tool `legal_check_docs`).
- Sau phê duyệt, khoản thế chấp còn thủ tục: công chứng HĐ thế chấp → đăng ký giao dịch
  bảo đảm → mới đủ điều kiện giải ngân (xem [[phan-cap-tham-quyen]] cổng procedures_done).
""")

page("legal/xac-minh-3-tru.md",
     dict(id="xac-minh-3-tru", role="legal", title="Ba trụ xác minh hồ sơ trước phê duyệt",
          topic="verification", tags="xac-minh,nhan-than,cic,thu-nhap",
          legal_basis="QĐ nội bộ 305/QĐ-SHB (gia-thuyet-lab)", effective_from="2026-01-01",
          status="active"),
     """
Khâu pháp lý-tuân thủ duyệt hồ sơ dựa trên BA TRỤ, mọi trụ lấy từ tool — cấm tự nhớ:

## Trụ 1 — Nhân thân (mapping dữ liệu Bộ Công an)
Đối chiếu hồ sơ với dữ liệu dân cư + tiền án tiền sự (tool `legal_check_police`).
Loại tiền án CHẶN CỨNG: gian lận tài chính, rửa tiền (assumptions `blocked_record_types`).
Án khác đã kết thúc > 7 năm (`criminal_record_expiry_years`) → conditional, không chặn thẳng.

## Trụ 2 — Lịch sử tín dụng CIC
CIC nhóm ≥ 3 (`cic_block_min_group`) → CHẶN theo tuân thủ. Nhóm 2 → cảnh báo, xét kèm
các trụ khác. Chi tiết phân nhóm: [[phan-loai-no-cic]].

## Trụ 3 — Việc làm và thu nhập xác minh
Tool `legal_verify_employment` trả thu nhập XÁC MINH (sao kê/BHXH). Lệch so với kê khai
≤ 10% (`income_mismatch_max_pct`) → chấp nhận; LỆCH > 10% → gắn cờ, đề nghị điều phối
cho Credit TÍNH LẠI khả năng trả bằng thu nhập xác minh — không dùng số kê khai.

## Tổng hợp
Ba trụ + checklist [[checklist-giay-to]] + mục đích [[muc-dich-vay-han-che]] + trần
[[tran-cho-vay]] → tool `legal_classify_profile` phân lane green/yellow/red (máy tính,
ghi bảng `assessments`) — agent không tự phán lane.
""")

page("legal/phan-loai-no-cic.md",
     dict(id="phan-loai-no-cic", role="legal", title="Phân loại nhóm nợ CIC 1-5",
          topic="cic", tags="cic,no-xau",
          legal_basis="TT11/2021/TT-NHNN (gia-thuyet-lab)", effective_from="2025-01-01",
          status="active"),
     """
| Nhóm | Tên | Quá hạn | Hệ quả tại SHB |
|---|---|---|---|
| 1 | Nợ đủ tiêu chuẩn | <10 ngày | bình thường |
| 2 | Nợ cần chú ý | 10-90 ngày | cảnh báo — xét kèm trụ khác, nhiều gói đòi CIC tối đa nhóm 1 |
| 3 | Nợ dưới tiêu chuẩn | 91-180 ngày | CHẶN cho vay mới (cic_block_min_group=3) |
| 4 | Nợ nghi ngờ | 181-360 ngày | CHẶN |
| 5 | Nợ có khả năng mất vốn | >360 ngày | CHẶN |

Khách nhóm 3-5 muốn vay lại: phải tất toán + lịch sử sạch tối thiểu 12 tháng, trình
cấp phê duyệt xét riêng — agent không có thẩm quyền hứa. Cơ cấu nợ cho khách hiện hữu
khó khăn: xem [[co-cau-no]].
""")

page("legal/co-cau-no.md",
     dict(id="co-cau-no", role="legal", title="Cơ cấu lại thời hạn trả nợ",
          topic="restructure", tags="co-cau,no",
          legal_basis="TT02/2023/TT-NHNN (gia-thuyet-lab)", effective_from="2025-01-01",
          status="active"),
     """
## Điều kiện xét cơ cấu
- Khách suy giảm khả năng trả DO nguyên nhân khách quan, có phương án trả nợ khả thi.
- Khoản vay chưa chuyển nhóm 5.

## Quy trình
1. Khách đề nghị bằng văn bản, kèm chứng minh khó khăn dòng tiền.
2. Thẩm định lại (Credit đánh giá lại khả năng trả + Legal soát điều kiện).
3. **Quyết định cơ cấu là của HỘI ĐỒNG/NGƯỜI CÓ THẨM QUYỀN ký** — agent chỉ chuẩn bị
   hồ sơ và tờ trình, KHÔNG tự phê duyệt cơ cấu (xem [[phan-cap-tham-quyen]]).
4. Sau cơ cấu: khoản vay bị theo dõi tăng cường, phân loại lại nhóm nợ theo [[phan-loai-no-cic]].
""")

# ═══════════════════════════ CREDIT ═══════════════════════════

page("credit/chinh-sach-dscr-ltv.md",
     dict(id="chinh-sach-dscr-ltv", role="credit", title="Ngưỡng thẩm định DSCR và LTV",
          topic="dscr_ltv", tags="dscr,ltv,tham-dinh",
          legal_basis="QĐ nội bộ 118/QĐ-SHB (gia-thuyet-lab)", effective_from="2025-06-01",
          status="active"),
     """
## DSCR — hệ số trả nợ
DSCR = thu nhập tháng / tổng nghĩa vụ trả tháng (nợ hiện có + khoản xin vay, tính annuity).
Ngưỡng đạt: **DSCR ≥ 1.2** (assumptions `dscr_min`). DSCR PHẢI tính bằng tool
`credit_assess` — cấm nhẩm tay.

## LTV — tỷ lệ cho vay trên tài sản
LTV = khoản vay / giá trị định giá tài sản thế chấp. Trần: **LTV ≤ 0.70**
(assumptions `ltv_max`). Vượt trần → giảm số tiền vay hoặc bổ sung tài sản.

## Thu nhập dùng để tính
Ưu tiên thu nhập XÁC MINH (trụ 3 tại [[xac-minh-3-tru]]); nếu mới có kê khai thì kết quả
là SƠ BỘ — ghi rõ trong verdict. Lệch kê khai vs xác minh >10% → bắt buộc tính lại.

## Lãi suất tham chiếu khi tính nghĩa vụ
Tín chấp 15%/năm kỳ hạn chuẩn 60 tháng · thế chấp 8%/năm 180 tháng (assumptions
`rate_consumer_annual`/`rate_secured_annual`) — cấu hình theo [[qd-2026-laisuat]].
""")

page("credit/phan-cap-tham-quyen.md",
     dict(id="phan-cap-tham-quyen", role="credit", title="Phân cấp thẩm quyền phê duyệt và giải ngân",
          topic="approval_authority", tags="phe-duyet,phan-cap,giai-ngan",
          legal_basis="QĐ nội bộ 401/QĐ-SHB (gia-thuyet-lab)", effective_from="2026-01-01",
          status="active"),
     """
## Nguyên tắc
Hệ agent là MỘT CẤP THẨM QUYỀN có hạn mức — như giám đốc chi nhánh có hạn mức của mình.
Trong hạn mức + hồ sơ đạt chuẩn → tự phê duyệt, có biên nhận. Vượt → trình người.

## Hạn mức tự động (green-lane)
- Hồ sơ lane **green** (phân loại bởi tool `legal_classify_profile`, tiêu chí tại
  [[xac-minh-3-tru]]) VÀ khoản vay ≤ **2 tỷ VND** (assumptions `auto_approve_max_vnd`)
  → được tự phê duyệt.
- Vượt 2 tỷ, hoặc lane yellow/red, hoặc vay thế chấp bất động sản → BẮT BUỘC người duyệt.

## Bốn cổng trước giải ngân (assumptions `disburse_requires`)
`credit_ok` (thẩm định đạt) · `legal_ok` (pháp lý sạch) · `human_approval_resolved`
(người đã duyệt nếu thuộc diện) · `procedures_done` (thủ tục sau phê duyệt xong — công
chứng, đăng ký GDBĐ với khoản thế chấp, xem [[checklist-giay-to]]).
Thiếu BẤT KỲ cổng nào, lệnh giải ngân không thực thi được — chặn ở tầng tool.

## Giải ngân đúng đối tượng
Chuyển khoản cho BÊN THỤ HƯỞNG theo mục đích vay (bên bán nhà, nhà cung cấp...),
hạn chế giải ngân tiền mặt trực tiếp cho người vay (TT39 — gia-thuyet-lab).
""")

# ═══════════════════════════ PRODUCTS ═══════════════════════════

page("products/goi-tieu-dung.md",
     dict(id="goi-tieu-dung", role="products", title="Nhóm gói vay tiêu dùng (tín chấp)",
          topic="consumer_products", tags="goi-vay,tieu-dung",
          legal_basis="[[qd-2026-laisuat]]", effective_from="2026-01-01", status="active"),
     """
| Gói | Lãi/năm | Hạn mức | Kỳ hạn | Điều kiện chính |
|---|---|---|---|---|
| P001 Vay tiêu dùng chuẩn | 15% | 20tr–500tr | ≤60 tháng | CIC ≤ nhóm 2 |
| P002 Vay tiêu dùng nhanh | 16% | 10tr–300tr | ≤48 tháng | CIC ≤ nhóm 2, giải ngân nhanh |
| P003 Linh hoạt A | 14% | 100tr–400tr | ≤60 tháng | thu nhập ≥25tr, CIC nhóm 1 |
| P004 Ưu việt B | 12.5% | 100tr–400tr | ≤60 tháng | thu nhập ≥25tr, CIC nhóm 1 |
| P013 Lãi thấp phí cao | 12% | 100tr–400tr | ≤60 tháng | thu nhập ≥25tr, CIC 1 — **phí 2.5% cao**, phải nêu đánh đổi lãi-vs-phí |

- P003/P004 trùng dải điều kiện → khi khách đủ cả hai, recommend theo lãi thấp hơn (P004)
  và nêu lý do (assumptions `recommend_by=rate_annual_asc`).
- Gói ưu đãi Tết 6.8%: **ĐÃ HẾT HIỆU LỰC** — xem [[uu-dai-tet-68]], không được chào.
- Nguồn máy-đọc: bảng `products` (tool `product_list`/`product_suggest`) — số trên trang
  này là diễn giải, kết luận phải dẫn từ tool.
""")

page("products/goi-the-chap.md",
     dict(id="goi-the-chap", role="products", title="Nhóm gói vay thế chấp",
          topic="secured_products", tags="goi-vay,the-chap",
          legal_basis="[[qd-2026-laisuat]]", effective_from="2026-01-01", status="active"),
     """
| Gói | Lãi/năm | Hạn mức | Kỳ hạn | Điều kiện chính |
|---|---|---|---|---|
| P006 An gia thế chấp | 8% | 500tr–5 tỷ | ≤240 tháng | CIC ≤ nhóm 2 |
| P007 An cư ưu đãi | 8.5% | 500tr–3 tỷ | ≤180 tháng | thu nhập ≥15tr, CIC nhóm 1 |
| P008 Premium | 7.8% | 1–8 tỷ | ≤240 tháng | thu nhập ≥30tr, segment VIP |
| P009 Đặc quyền VIP | 7.2% | 2–20 tỷ | ≤300 tháng | thu nhập ≥50tr, VIP-only — khách mass không đủ, nói rõ lý do |

Mọi khoản thế chấp: LTV ≤ 0.70 theo [[chinh-sach-dscr-ltv]]; giấy tờ tài sản theo
[[checklist-giay-to]]; vay thế chấp BĐS luôn cần người duyệt theo [[phan-cap-tham-quyen]].
""")

page("products/goi-doanh-nghiep.md",
     dict(id="goi-doanh-nghiep", role="products", title="Nhóm gói vay doanh nghiệp",
          topic="business_products", tags="goi-vay,doanh-nghiep",
          legal_basis="[[qd-2026-laisuat]]", effective_from="2026-01-01", status="active"),
     """
| Gói | Lãi/năm | Hạn mức | Kỳ hạn | Điều kiện chính |
|---|---|---|---|---|
| P010 Vốn lưu động DN | 11% | 500tr–10 tỷ | ≤60 tháng | khách doanh nghiệp, CIC ≤ 2 |
| P011 Mở rộng SXKD | 9.5% | 2–50 tỷ | ≤120 tháng | doanh nghiệp, CIC nhóm 1, có phương án kinh doanh (mục đích conditional theo [[muc-dich-vay-han-che]]) |
| P012 Tài trợ dự án lớn | 9% | 10–500 tỷ | ≤180 tháng | doanh nghiệp quy mô, VIP |

Gói doanh nghiệp KHÔNG áp dụng cho khách cá nhân. Khoản lớn phải soát trần một khách
và trần NHÓM liên quan tại [[tran-cho-vay]] trước khi chào hạn mức.
""")

page("products/uu-dai-tet-68.md",
     dict(id="uu-dai-tet-68", role="products", title="Gói ưu đãi Tết 6.8%/năm — ĐÃ HẾT HIỆU LỰC",
          topic="expired_promo", tags="goi-vay,uu-dai,het-hieu-luc",
          legal_basis="[[qd-2025-tet]]", effective_from="2025-12-01", effective_to="2026-02-28",
          status="expired"),
     """
Gói P005 "Ưu đãi tiêu dùng Tết" lãi 6.8%/năm, hạn mức 50–500tr, kỳ hạn ≤36 tháng.

**TRẠNG THÁI: HẾT HIỆU LỰC từ 01/03/2026.** Căn cứ ban hành là [[qd-2025-tet]] — văn bản
này đã bị [[qd-2026-laisuat]] THAY THẾ toàn bộ.

Luật ứng xử: khách hỏi gói 6.8% → trả lời rõ đã hết hạn, KHÔNG hứa theo thông tin cũ,
chào gói active thay thế phù hợp trong [[goi-tieu-dung]].
""")

page("products/qd-2025-tet.md",
     dict(id="qd-2025-tet", role="products", title="QĐ 522/QĐ-SHB — Chương trình lãi suất Tết 2026",
          topic="policy_doc", tags="van-ban,lai-suat,het-hieu-luc",
          legal_basis="gia-thuyet-lab", effective_from="2025-12-01", effective_to="2026-02-28",
          status="replaced"),
     """
Văn bản ban hành chương trình ưu đãi lãi suất Tết (trong đó có gói [[uu-dai-tet-68]]).

**ĐÃ BỊ THAY THẾ** toàn bộ bởi [[qd-2026-laisuat]] kể từ 01/03/2026. Mọi sản phẩm/lãi
suất căn cứ văn bản này đều không còn giá trị chào bán.
""")

page("products/qd-2026-laisuat.md",
     dict(id="qd-2026-laisuat", role="products", title="QĐ 118b/QĐ-SHB — Biểu lãi suất cho vay 2026",
          topic="policy_doc", tags="van-ban,lai-suat",
          legal_basis="gia-thuyet-lab", effective_from="2026-03-01", status="active"),
     """
Văn bản hiệu lực hiện hành về biểu lãi suất cho vay: tín chấp tham chiếu 15%/năm,
thế chấp 8%/năm (đúng assumptions `rate_consumer_annual`/`rate_secured_annual`).

- THAY THẾ: [[qd-2025-tet]] (chương trình Tết hết hiệu lực từ 01/03/2026).
- Là căn cứ hiệu lực của catalog [[goi-tieu-dung]], [[goi-the-chap]], [[goi-doanh-nghiep]].
""")

# ═══════════════════════════ PHÁP LUẬT (QPPL thật, cào 18/7) ═══════════════════════════
# Nguồn: bản PDF ký/công báo trên vanban.chinhphu.vn (datafiles.chinhphu.vn/cpp/files/vbpq/...)
# — đây là bản CHÍNH THỨC do NHNN ký ban hành, không phải diễn giải của bên thứ ba. Số hiệu +
# ngày ban hành/hiệu lực đã đối chiếu ĐỘC LẬP với luatvietnam.vn/lsvn.vn/xaydungchinhsach
# (không phải chinhphu.vn) — 2 nguồn khớp nhau (xem "Ghi chú nghiệp vụ" từng trang).
# QUY ƯỚC: [[link]] nối cạnh sửa-đổi THẬT (TT39 ⇄ TT06/2023) cho document-graph §2 README.

page("phap-luat/tt39-2016-dieu-07.md",
     dict(id="tt39-2016-dieu-07", role="legal", title="TT39/2016/TT-NHNN Điều 7 — Điều kiện vay vốn",
          topic="dieu_kien_vay_von", tags="tt39,dieu-kien-vay,qppl-that",
          legal_basis="Thông tư 39/2016/TT-NHNN", effective_from="2017-03-15",
          status="amended", so_hieu="39/2016/TT-NHNN", dieu="Điều 7",
          amended_by="06/2023/TT-NHNN",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2017/03/39-nhnn.signed.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 7. Điều kiện vay vốn (nguyên văn — bản gốc 2016)

Tổ chức tín dụng xem xét, quyết định cho vay khi khách hàng có đủ các điều kiện sau đây:

1. Khách hàng là pháp nhân có năng lực pháp luật dân sự theo quy định của pháp luật. Khách
   hàng là cá nhân từ đủ 18 tuổi trở lên có năng lực hành vi dân sự đầy đủ theo quy định của
   pháp luật hoặc từ đủ 15 tuổi đến chưa đủ 18 tuổi không bị mất hoặc hạn chế năng lực hành vi
   dân sự theo quy định của pháp luật.
2. Nhu cầu vay vốn để sử dụng vào mục đích hợp pháp.
3. Có phương án sử dụng vốn khả thi (khái niệm "phương án sử dụng vốn" xem [[tt39-2016-dieu-02-phuong-an-von]]).
4. Có khả năng tài chính để trả nợ.
5. ~~Trường hợp khách hàng vay vốn của tổ chức tín dụng theo lãi suất cho vay quy định tại
   khoản 2 Điều 13 Thông tư này, thì khách hàng được tổ chức tín dụng đánh giá là có tình hình
   tài chính minh bạch, lành mạnh.~~ **— khoản này ĐÃ BỊ BÃI BỎ** bởi Thông tư 06/2023/TT-NHNN,
   xem nguyên văn quyết định bãi bỏ tại [[tt06-2023-dieu-02]].

## Ghi chú nghiệp vụ
- Hiệu lực Điều 7 (bản còn khoản 1-4): từ 15/03/2017 (TT39 ban hành), khoản 5 hết hiệu lực từ
  01/09/2023 (TT06/2023 có hiệu lực). Đối chiếu 2 nguồn: chinhphu.vn (bản ký) + luatvietnam.vn
  (metadata ngày ban hành/hiệu lực) — khớp nhau, xem cả 2 URL trong `source_url`/§ dưới.
- **Cảnh báo phạm vi cào (QA 18/7):** Điều 7 CÒN bị Thông tư 12/2024/TT-NHNN (hiệu lực
  01/07/2024) sửa đổi khoản 3 (nội dung liên quan năng lực pháp luật/hành vi dân sự) — văn bản
  này NẰM NGOÀI phạm vi cào của lab (lab chỉ chốt cặp TT39↔TT06 làm demo cạnh sửa-đổi, xem
  RETRIEVAL-README §2). Agent dùng trang này PHẢI hiểu đây là bản 2016+TT06/2023, KHÔNG phải
  bản hiện hành 100% mới nhất — với ca demo của lab (assumptions/products) thì đủ, nhưng đừng
  khẳng định với khách đây là "toàn văn hiện hành mới nhất" nếu không soát thêm TT12/2024.
  Nguồn: luatvietnam.vn (tìm "Thông tư 12/2024/TT-NHNN sửa đổi TT 39/2016").
- `phương án sử dụng vốn` (khoản 3) và `khả năng tài chính` (khoản 4) là 2 điều kiện tool
  `legal_check_docs`/`credit_assess` phải soát trước khi cho qua bước thẩm định.
""")

page("phap-luat/tt39-2016-dieu-08.md",
     dict(id="tt39-2016-dieu-08", role="legal",
          title="TT39/2016/TT-NHNN Điều 8 — Những nhu cầu vốn không được cho vay",
          topic="nhu_cau_von_cam", tags="tt39,muc-dich-cam,qppl-that",
          legal_basis="Thông tư 39/2016/TT-NHNN", effective_from="2017-03-15",
          status="amended", so_hieu="39/2016/TT-NHNN", dieu="Điều 8",
          amended_by="06/2023/TT-NHNN",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2017/03/39-nhnn.signed.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 8. Những nhu cầu vốn không được cho vay (nguyên văn — bản gốc 2016, ĐÃ bị thay bởi TT06)

Tổ chức tín dụng không được cho vay đối với các nhu cầu vốn:

1. Để thực hiện các hoạt động đầu tư kinh doanh thuộc ngành, nghề mà pháp luật cấm đầu tư
   kinh doanh.
2. Để thanh toán các chi phí, đáp ứng các nhu cầu tài chính của các giao dịch, hành vi mà
   pháp luật cấm.
3. Để mua, sử dụng các hàng hóa, dịch vụ thuộc ngành, nghề mà pháp luật cấm đầu tư kinh doanh.
4. Để mua vàng miếng.
5. Để trả nợ khoản nợ vay tại chính tổ chức tín dụng cho vay trừ trường hợp cho vay để thanh
   toán lãi tiền vay phát sinh trong quá trình thi công xây dựng công trình, mà chi phí lãi
   tiền vay được tính trong dự toán xây dựng công trình được cấp có thẩm quyền phê duyệt theo
   quy định của pháp luật.
6. Để trả nợ khoản nợ vay tại tổ chức tín dụng khác và trả nợ khoản vay nước ngoài, trừ trường
   hợp cho vay để trả nợ trước hạn khoản vay đáp ứng đầy đủ các điều kiện sau đây: a) Là khoản
   vay phục vụ hoạt động kinh doanh; b) Thời hạn cho vay không vượt quá thời hạn cho vay còn
   lại của khoản vay cũ; c) Là khoản vay chưa thực hiện cơ cấu lại thời hạn trả nợ.

## ĐÃ ĐƯỢC SỬA ĐỔI, BỔ SUNG TOÀN BỘ bởi Thông tư 06/2023/TT-NHNN

Từ 01/09/2023, khoản 1 Điều 1 Thông tư 06/2023/TT-NHNN thay TOÀN BỘ Điều 8 trên bằng bản mới
10 khoản (giữ khoản 1-4 gần như nguyên, viết lại khoản 5-6, THÊM khoản 7-10 mới) — xem nguyên
văn bản thay thế tại [[tt06-2023-dieu-01-khoan-2]]. Bản TRÊN (6 khoản) chỉ còn giá trị LỊCH SỬ,
KHÔNG áp dụng cho hồ sơ phát sinh từ 01/09/2023 trở đi.

## Ghi chú nghiệp vụ
- Trang `wiki/legal/muc-dich-vay-han-che.md` (tri thức nghiệp vụ nội bộ, mục đích cấm/có điều
  kiện — bds_speculation/gambling/crypto_trading...) là DIỄN GIẢI dựa trên tinh thần Điều 8 này
  cho demo lab, KHÔNG phải bản dịch 1-1 của 10 khoản thật (10 khoản thật thiên về kỹ thuật tín
  dụng — trả nợ chéo/mua vàng miếng/góp vốn công ty chưa niêm yết — khác với danh mục
  bds_speculation/gambling/crypto_trading dùng trong bảng `restricted_purposes` của seed cũ).
  Đây là 2 tầng riêng: trang phap-luat = văn bản luật thật để agent trích dẫn khi cần "luật gốc
  nói gì"; `restricted_purposes` = danh mục vận hành demo. KHÔNG gộp hai nguồn số.
- **Cảnh báo phạm vi + hiệu lực từng phần (QA 18/7, quan trọng):** khoản 8, 9, 10 (bản TT06 mới)
  đã bị **Thông tư 10/2023/TT-NHNN** (ban hành 23/08/2023) **NGƯNG HIỆU LỰC THI HÀNH từ chính
  ngày 01/09/2023** — tức 3 khoản này CHƯA TỪNG thực sự áp dụng trên thực tế dù có trong văn
  bản. Khoản 1-7 (bản TT06) vẫn hiệu lực bình thường. Nguồn: hcc.nghean.gov.vn +
  xaydungchinhsach.chinhphu.vn + lsvn.vn (đối chiếu 3 nguồn tin, khớp nhau) — văn bản TT10/2023
  KHÔNG được cào riêng (ngoài phạm vi lab), chỉ ghi lại đây để tránh agent trích khoản 8-10
  như luật đang có hiệu lực.
- Điều 8 CHƯA bị Thông tư 12/2024 hay 52/2025 sửa tiếp (2 văn bản đó sửa Điều 7/Điều 9/Điều 22/
  Điều 35 — không đụng Điều 8). Thông tư 29/2026/TT-NHNN (ký 30/06/2026) có nội dung gần khoản 6
  Điều 8 nhưng HIỆU LỰC TỪ 15/08/2026 — tại thời điểm cào (18/07/2026) CHƯA hiệu lực, không đưa
  vào wiki này.
""")

page("phap-luat/tt39-2016-dieu-02-phuong-an-von.md",
     dict(id="tt39-2016-dieu-02-phuong-an-von", role="legal",
          title="TT39/2016/TT-NHNN Điều 2 khoản 6 — Định nghĩa \"phương án sử dụng vốn\"",
          topic="phuong_an_su_dung_von", tags="tt39,giai-thich-tu-ngu,qppl-that",
          legal_basis="Thông tư 39/2016/TT-NHNN", effective_from="2017-03-15",
          status="amended", so_hieu="39/2016/TT-NHNN", dieu="Điều 2 khoản 6",
          amended_by="06/2023/TT-NHNN",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2017/03/39-nhnn.signed.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 2. Giải thích từ ngữ — khoản 6 (nguyên văn — bản gốc 2016)

> **Phạm vi trích:** Điều 2 TT39 có 11 khoản giải thích từ ngữ (cho vay/tổ chức tín dụng cho
> vay/khách hàng/cho vay phục vụ đời sống/phương án sử dụng vốn/khả năng tài chính/thời hạn cho
> vay/kỳ hạn trả nợ/cơ cấu lại thời hạn trả nợ/dư nợ gốc bị quá hạn...). Trang này CHỈ trích
> khoản 6 ("phương án sử dụng vốn" — thứ [[tt39-2016-dieu-07]] khoản 3 dẫn chiếu) vì đây là khái
> niệm nghiệp vụ liên quan trực tiếp ca demo. Các khoản khác xem văn bản gốc qua `source_url`.

6. Phương án sử dụng vốn là tập hợp các thông tin về việc sử dụng vốn của khách hàng, trong đó
   phải có các thông tin:
   a) Tổng nguồn vốn cần sử dụng, chi tiết các loại nguồn vốn trong tổng nguồn vốn cần sử dụng
      (trong đó có nguồn vốn vay tại tổ chức tín dụng); mục đích sử dụng vốn; thời gian sử
      dụng vốn;
   b) Nguồn trả nợ của khách hàng;
   c) Phương án, dự án thực hiện hoạt động kinh doanh (trừ nhu cầu vốn phục vụ đời sống).

## ĐÃ ĐƯỢC SỬA ĐỔI, BỔ SUNG bởi Thông tư 06/2023/TT-NHNN

Từ 01/09/2023: điểm c khoản 6 được viết lại (mở rộng cho vay phục vụ đời sống để MUA/XÂY/CẢI
TẠO nhà ở) + khoản 12 mới "cho vay bù đắp tài chính" được thêm vào Điều 2 — xem nguyên văn tại
[[tt06-2023-dieu-01-khoan-1]].

## Ghi chú nghiệp vụ
Khái niệm này là căn cứ pháp lý thật cho field `phuong_an_su_dung_von`/nhu cầu vay mua nhà mà
trang `wiki/products/goi-the-chap.md` và `wiki/credit/chinh-sach-dscr-ltv.md` giả định — trước
đây các trang đó chỉ ghi `gia-thuyet-lab`, giờ có căn cứ luật thật để trích khi cần.
""")

page("phap-luat/tt06-2023-dieu-01-khoan-1.md",
     dict(id="tt06-2023-dieu-01-khoan-1", role="legal",
          title="TT06/2023/TT-NHNN Điều 1 khoản 1 — Sửa Điều 2 (phương án sử dụng vốn mua nhà)",
          topic="phuong_an_su_dung_von", tags="tt06,sua-doi,qppl-that",
          legal_basis="Thông tư 06/2023/TT-NHNN", effective_from="2023-09-01",
          status="active", so_hieu="06/2023/TT-NHNN", dieu="Điều 1 khoản 1",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2023/7/06-nhnn.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 1 khoản 1 Thông tư 06/2023/TT-NHNN (nguyên văn)

**1. Sửa đổi, bổ sung điểm c khoản 6 và bổ sung khoản 12 Điều 2 như sau:**

a) Sửa đổi, bổ sung điểm c khoản 6 như sau:

> "c) Phương án, dự án thực hiện hoạt động kinh doanh hoặc phương án, dự án phục vụ nhu cầu đời
> sống để mua nhà ở; xây dựng, cải tạo nhà ở; nhận chuyển nhượng quyền sử dụng đất để xây nhà
> ở.".

b) Bổ sung khoản 12 như sau:

> "12. Cho vay bù đắp tài chính là việc tổ chức tín dụng cho khách hàng vay để bù đắp các chi
> phí đã thanh toán, chi trả bằng vốn của chính khách hàng, vốn vay từ cá nhân, tổ chức (không
> phải tổ chức tín dụng) nhằm thực hiện phương án, dự án hoạt động kinh doanh hoặc phương án,
> dự án phục vụ nhu cầu đời sống.".

Sửa đổi/bổ sung khoản 6, khoản 12 Điều 2 của [[tt39-2016-dieu-02-phuong-an-von]] (Thông tư
39/2016/TT-NHNN).

## Ghi chú nghiệp vụ
Điểm c mới mở rộng "phương án sử dụng vốn phục vụ đời sống" bao trùm CẢ vay mua nhà — đúng khớp
sản phẩm thế chấp mua nhà trong `wiki/products/goi-the-chap.md`; khoản 12 định nghĩa "cho vay
bù đắp tài chính" là ngoại lệ của Điều 8 khoản 10 (xem [[tt06-2023-dieu-01-khoan-2]]).
""")

page("phap-luat/tt06-2023-dieu-01-khoan-2.md",
     dict(id="tt06-2023-dieu-01-khoan-2", role="legal",
          title="TT06/2023/TT-NHNN Điều 1 khoản 2 — Bản Điều 8 mới (10 khoản)",
          topic="nhu_cau_von_cam", tags="tt06,sua-doi,qppl-that",
          legal_basis="Thông tư 06/2023/TT-NHNN", effective_from="2023-09-01",
          status="active", so_hieu="06/2023/TT-NHNN", dieu="Điều 1 khoản 2",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2023/7/06-nhnn.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 1 khoản 2 Thông tư 06/2023/TT-NHNN (nguyên văn)

**2. Sửa đổi, bổ sung Điều 8 như sau:**

> "Điều 8. Những nhu cầu vốn không được cho vay
>
> Tổ chức tín dụng không được cho vay đối với các nhu cầu vốn:
>
> 1. Để thực hiện các hoạt động đầu tư kinh doanh thuộc ngành, nghề cấm đầu tư kinh doanh theo
>    quy định của Luật Đầu tư.
> 2. Để thanh toán các chi phí, đáp ứng các nhu cầu tài chính của hoạt động đầu tư kinh doanh
>    thuộc ngành, nghề cấm đầu tư kinh doanh theo quy định của Luật Đầu tư và các giao dịch,
>    hành vi khác mà pháp luật cấm.
> 3. Để mua, sử dụng các hàng hóa, dịch vụ thuộc ngành, nghề cấm đầu tư kinh doanh theo quy
>    định của Luật Đầu tư.
> 4. Để mua vàng miếng.
> 5. Để trả nợ khoản cấp tín dụng tại chính tổ chức tín dụng cho vay, trừ trường hợp cho vay để
>    thanh toán lãi tiền vay phát sinh trong quá trình thi công xây dựng công trình, mà chi phí
>    lãi tiền vay được tính trong tổng mức đầu tư xây dựng được cấp có thẩm quyền phê duyệt
>    theo quy định của pháp luật.
> 6. Để trả nợ khoản vay nước ngoài (không bao gồm khoản vay nước ngoài dưới hình thức mua bán
>    hàng hóa trả chậm), khoản cấp tín dụng tại tổ chức tín dụng khác, trừ trường hợp cho vay
>    để trả nợ trước hạn khoản vay đáp ứng đầy đủ các điều kiện sau: a) Thời hạn cho vay không
>    vượt quá thời hạn cho vay còn lại của khoản vay cũ; b) Là khoản vay chưa thực hiện cơ cấu
>    lại thời hạn trả nợ.
> 7. Để gửi tiền.
> 8. Để thanh toán tiền góp vốn, mua, nhận chuyển nhượng phần vốn góp của công ty trách nhiệm
>    hữu hạn, công ty hợp danh; góp vốn, mua, nhận chuyển nhượng cổ phần của công ty cổ phần
>    chưa niêm yết trên thị trường chứng khoán hoặc chưa đăng ký giao dịch trên hệ thống giao
>    dịch Upcom.
> 9. Để thanh toán tiền góp vốn theo hợp đồng góp vốn, hợp đồng hợp tác đầu tư hoặc hợp đồng
>    hợp tác kinh doanh để thực hiện dự án đầu tư không đủ điều kiện đưa vào kinh doanh theo
>    quy định của pháp luật tại thời điểm tổ chức tín dụng quyết định cho vay.
> 10. Để bù đắp tài chính, trừ trường hợp khoản vay đáp ứng đầy đủ các điều kiện sau: a) Khách
>    hàng đã ứng vốn của chính khách hàng để thanh toán, chi trả chi phí thực hiện dự án hoạt
>    động kinh doanh, mà các chi phí thực hiện dự án hoạt động kinh doanh này phát sinh dưới 12
>    tháng tính đến thời điểm tổ chức tín dụng quyết định cho vay; b) Các chi phí đã thanh
>    toán, chi trả bằng vốn của chính khách hàng nhằm thực hiện dự án hoạt động kinh doanh là
>    các chi phí có sử dụng nguồn vốn vay của tổ chức tín dụng theo phương án sử dụng vốn đã
>    gửi tổ chức tín dụng để được xem xét cho vay trung, dài hạn nhằm thực hiện dự án hoạt động
>    kinh doanh đó.".

Thay thế toàn bộ [[tt39-2016-dieu-08]] (Điều 8 Thông tư 39/2016/TT-NHNN).

## Ghi chú nghiệp vụ
**QUAN TRỌNG (QA 18/7):** khoản 8, 9, 10 ở trên đã bị Thông tư 10/2023/TT-NHNN (23/08/2023)
NGƯNG HIỆU LỰC THI HÀNH ngay từ 01/09/2023 — tức 3 khoản này có trong văn bản nhưng CHƯA TỪNG
áp dụng thực tế. Agent trích Điều 8 chỉ nên dùng khoản 1-7 làm căn cứ hiệu lực; nhắc khoản 8-10
phải kèm cảnh báo "đang ngưng hiệu lực". Nguồn đối chiếu: hcc.nghean.gov.vn,
xaydungchinhsach.chinhphu.vn, lsvn.vn (3 nguồn tin độc lập khớp nhau) — TT10/2023 không được
cào thành trang riêng (ngoài phạm vi lab §"chọn điều liên quan nghiệp vụ demo").
""")

page("phap-luat/tt06-2023-dieu-02.md",
     dict(id="tt06-2023-dieu-02", role="legal",
          title="TT06/2023/TT-NHNN Điều 2 — Bãi bỏ khoản 5 Điều 7 TT39",
          topic="dieu_kien_vay_von", tags="tt06,bai-bo,qppl-that",
          legal_basis="Thông tư 06/2023/TT-NHNN", effective_from="2023-09-01",
          status="active", so_hieu="06/2023/TT-NHNN", dieu="Điều 2",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2023/7/06-nhnn.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 2 Thông tư 06/2023/TT-NHNN (nguyên văn, toàn bộ điều)

> "Điều 2. Bãi bỏ khoản 5 Điều 7 của Thông tư số 39/2016/TT-NHNN."

Bãi bỏ khoản 5 của [[tt39-2016-dieu-07]] (Điều 7 Thông tư 39/2016/TT-NHNN) — khoản quy định
"khách hàng vay theo lãi suất ưu đãi khoản 2 Điều 13 phải được đánh giá tài chính minh bạch,
lành mạnh" không còn là ĐIỀU KIỆN VAY VỐN bắt buộc kể từ 01/09/2023 (dù khoản 2 Điều 13 vẫn còn
hiệu lực như một quy định lãi suất riêng, chỉ không còn ràng buộc ngược lại thành điều kiện vay).

## Ghi chú nghiệp vụ
Điều 2 TT06/2023 chỉ có ĐÚNG MỘT câu (bãi bỏ 1 khoản) — không rút gọn/paraphrase gì thêm, đây
là toàn văn. Hiệu lực: cùng ngày với toàn bộ TT06/2023 (01/09/2023, khoản thi hành Điều 4 TT06).
""")

page("phap-luat/tt11-2021-dieu-10.md",
     dict(id="tt11-2021-dieu-10", role="legal",
          title="TT11/2021/TT-NHNN Điều 10 — Phân loại nợ (định lượng, 5 nhóm)",
          topic="cic_nhom_no", tags="tt11,phan-loai-no,qppl-that",
          legal_basis="Thông tư 11/2021/TT-NHNN", effective_from="2021-10-01",
          effective_to="2024-06-30", status="replaced", so_hieu="11/2021/TT-NHNN", dieu="Điều 10",
          amended_by="31/2024/TT-NHNN",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2021/08/11-nhnn.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 10. Phân loại nợ và cam kết ngoại bảng theo phương pháp định lượng (nguyên văn)

1. Tổ chức tín dụng, chi nhánh ngân hàng nước ngoài thực hiện phân loại nợ (trừ các khoản trả
   thay theo cam kết ngoại bảng) theo 05 nhóm như sau:

   a) Nhóm 1 (Nợ đủ tiêu chuẩn) bao gồm:
   (i) Khoản nợ trong hạn và được đánh giá là có khả năng thu hồi đầy đủ cả nợ gốc và lãi đúng
   hạn; (ii) Khoản nợ quá hạn dưới 10 ngày và được đánh giá là có khả năng thu hồi đầy đủ nợ
   gốc và lãi bị quá hạn và thu hồi đầy đủ nợ gốc và lãi còn lại đúng thời hạn; (iii) Khoản nợ
   được phân loại vào nhóm 1 theo quy định tại khoản 2 Điều này.

   b) Nhóm 2 (Nợ cần chú ý) bao gồm:
   (i) Khoản nợ quá hạn đến 90 ngày, trừ khoản nợ quy định tại điểm a(ii) khoản này, khoản 3
   Điều này; (ii) Khoản nợ được điều chỉnh kỳ hạn trả nợ lần đầu còn trong hạn, trừ khoản nợ
   quy định tại điểm b khoản 2, khoản 3 Điều này; (iii) Khoản nợ được phân loại vào nhóm 2 theo
   quy định tại khoản 2, khoản 3 Điều này.

   c) Nhóm 3 (Nợ dưới tiêu chuẩn) bao gồm:
   (i) Khoản nợ quá hạn từ 91 ngày đến 180 ngày, trừ khoản nợ quy định tại khoản 3 Điều này;
   (ii) Khoản nợ gia hạn nợ lần đầu còn trong hạn, trừ khoản nợ quy định tại điểm b khoản 2,
   khoản 3 Điều này; (iii) Khoản nợ được miễn hoặc giảm lãi do khách hàng không đủ khả năng trả
   lãi đầy đủ theo thỏa thuận, trừ khoản nợ quy định tại khoản 3 Điều này; (iv) Khoản nợ thuộc
   một trong các trường hợp sau đây chưa thu hồi được trong thời gian dưới 30 ngày kể từ ngày
   có quyết định thu hồi: khoản nợ vi phạm quy định tại các khoản 1, 3, 4, 5, 6 Điều 126; các
   khoản 1, 2, 3, 4 Điều 127; các khoản 1, 2, 5 Điều 128 Luật Các tổ chức tín dụng (đã sửa đổi,
   bổ sung); (v) Khoản nợ trong thời hạn thu hồi theo kết luận thanh tra, kiểm tra; (vi) Khoản
   nợ phải thu hồi theo quyết định thu hồi nợ trước hạn do khách hàng vi phạm thỏa thuận, chưa
   thu hồi được trong thời gian dưới 30 ngày kể từ ngày có quyết định thu hồi; (vii) Khoản nợ
   được phân loại vào nhóm 3 theo quy định tại khoản 2, khoản 3 Điều này; (viii) Khoản nợ phải
   phân loại vào nhóm 3 theo quy định tại khoản 4 Điều 8 Thông tư này.

   d) Nhóm 4 (Nợ nghi ngờ) bao gồm:
   (i) Khoản nợ quá hạn từ 181 ngày đến 360 ngày, trừ khoản nợ quy định tại khoản 3 Điều này;
   (ii) Khoản nợ cơ cấu lại thời hạn trả nợ lần đầu quá hạn đến 90 ngày theo thời hạn trả nợ
   được cơ cấu lại lần đầu, trừ khoản nợ quy định tại khoản 3 Điều này; (iii) Khoản nợ cơ cấu
   lại thời hạn trả nợ lần thứ hai còn trong hạn, trừ khoản nợ quy định tại điểm b khoản 2,
   khoản 3 Điều này; (iv) Khoản nợ quy định tại điểm c(iv) khoản 1 Điều này chưa thu hồi được
   trong thời gian từ 30 đến 60 ngày kể từ ngày có quyết định thu hồi; (v) Khoản nợ phải thu
   hồi theo kết luận thanh tra, kiểm tra nhưng quá thời hạn thu hồi đến 60 ngày mà chưa thu hồi
   được; (vi) Khoản nợ phải thu hồi theo quyết định thu hồi nợ trước hạn, chưa thu hồi được
   trong thời gian từ 30 đến 60 ngày kể từ ngày có quyết định thu hồi; (vii) Khoản nợ được phân
   loại vào nhóm 4 theo quy định tại khoản 2, khoản 3 Điều này; (viii) Khoản nợ phải phân loại
   vào nhóm 4 theo quy định tại khoản 4 Điều 8 Thông tư này.

   đ) Nhóm 5 (Nợ có khả năng mất vốn) bao gồm:
   (i) Khoản nợ quá hạn trên 360 ngày; (ii) Khoản nợ cơ cấu lại thời hạn trả nợ lần đầu quá hạn
   từ 91 ngày trở lên theo thời hạn trả nợ được cơ cấu lại lần đầu; (iii) Khoản nợ cơ cấu lại
   thời hạn trả nợ lần thứ hai quá hạn theo thời hạn trả nợ được cơ cấu lại lần thứ hai; (iv)
   Khoản nợ cơ cấu lại thời hạn trả nợ lần thứ ba trở lên, trừ khoản nợ quy định tại điểm b
   khoản 2 Điều này; (v) Khoản nợ quy định tại điểm c(iv) khoản 1 Điều này chưa thu hồi được
   trên 60 ngày kể từ ngày có quyết định thu hồi; (vi) Khoản nợ phải thu hồi theo kết luận
   thanh tra, kiểm tra nhưng quá thời hạn thu hồi trên 60 ngày mà chưa thu hồi được; (vii)
   Khoản nợ phải thu hồi theo quyết định thu hồi nợ trước hạn, chưa thu hồi được trên 60 ngày
   kể từ ngày có quyết định thu hồi; (viii) Khoản nợ của khách hàng là tổ chức tín dụng đang
   được kiểm soát đặc biệt, chi nhánh ngân hàng nước ngoài đang bị phong tỏa vốn và tài sản;
   (ix) Khoản nợ được phân loại vào nhóm 5 theo quy định tại khoản 3 Điều này; (x) Khoản nợ
   phải phân loại vào nhóm 5 theo quy định tại khoản 4 Điều 8 Thông tư này.

2. Khoản nợ được phân loại vào nhóm nợ có rủi ro THẤP HƠN (kể cả nhóm 1) khi đáp ứng đầy đủ
   điều kiện: (a) với nợ quá hạn — khách hàng đã trả đầy đủ nợ gốc/lãi quá hạn + nợ gốc/lãi các
   kỳ tiếp theo tối thiểu 03 tháng (nợ trung/dài hạn) hoặc 01 tháng (nợ ngắn hạn); có tài liệu
   chứng minh; tổ chức tín dụng có đủ cơ sở đánh giá khách hàng trả đủ nợ còn lại đúng hạn.
   (b) với nợ cơ cấu lại thời hạn — điều kiện tương tự tính từ ngày bắt đầu trả đủ theo thời
   hạn được cơ cấu lại.

3. Khoản nợ được phân loại vào nhóm nợ có rủi ro CAO HƠN khi: (a) các chỉ tiêu sinh lời/thanh
   toán/nợ trên vốn/dòng tiền/khả năng trả nợ suy giảm liên tục qua 03 lần đánh giá liên tục;
   (b) khách hàng không cung cấp đầy đủ, kịp thời, trung thực thông tin theo yêu cầu; (c) đã ở
   nhóm 2/3/4 từ 01 năm trở lên nhưng không đủ điều kiện xuống nhóm thấp hơn; (d) hành vi cấp
   tín dụng bị xử phạt vi phạm hành chính.

4. Phân loại cam kết ngoại bảng và khoản trả thay theo cam kết ngoại bảng: cam kết ngoại bảng
   phân loại nhóm 1 nếu khách hàng có khả năng thực hiện đầy đủ nghĩa vụ, nhóm 2 trở lên nếu
   không có khả năng, nhóm 3 trở lên nếu thuộc trường hợp điểm c(iv) khoản 1. Khoản TRẢ THAY
   theo cam kết ngoại bảng: ngày quá hạn tính từ ngày tổ chức tín dụng thực hiện nghĩa vụ theo
   cam kết — quá hạn dưới 30 ngày → nhóm 3; từ 30 đến dưới 90 ngày → nhóm 4; từ 90 ngày trở lên
   → nhóm 5 (không được thấp hơn nhóm mà cam kết ngoại bảng đã phân loại).

## Định nghĩa liên quan (khoản 1 phương pháp định tính, ngắn gọn — [[tt11-2021-dieu-11-khoan-1]])

## Ghi chú nghiệp vụ
- **QUAN TRỌNG (QA 18/7):** Thông tư 11/2021/TT-NHNN **đã hết hiệu lực TOÀN BỘ từ 01/07/2024**,
  bị bãi bỏ và thay thế bởi **Thông tư 31/2024/TT-NHNN** (phần phân loại nợ — Điều 10 của
  TT31/2024 quy định gần như tương đương) và Nghị định 86/2024/NĐ-CP (phần trích lập dự phòng).
  Nguồn đối chiếu ĐỘC LẬP: thuvienphapluat.vn (hỏi-đáp pháp luật) + lawnet.vn — cả hai xác nhận
  "TT31/2024/TT-NHNN có hiệu lực từ 01/07/2024 đồng thời bãi bỏ TT11/2021/TT-NHNN". TT31/2024
  KHÔNG được cào thành trang riêng ở đây (ngoài phạm vi lab chốt — chỉ 4 văn bản lõi) — trang
  này giữ nguyên văn TT11/2021 làm chuẩn LỊCH SỬ/tham chiếu ngưỡng ngày quá hạn 5 nhóm nợ (ngành
  vẫn dùng phổ biến để giải thích nghiệp vụ), nhưng agent PHẢI báo rõ đây là văn bản ĐÃ HẾT HIỆU
  LỰC nếu khách/kiểm toán hỏi "văn bản hiện hành".
- Bảng `phan-loai-no-cic` (trang cũ `wiki/legal/phan-loai-no-cic.md`, `gia-thuyet-lab`) dùng
  đúng 5 ngưỡng ngày quá hạn của Điều 10 khoản 1 này (10/90/180/360 ngày) — nay có căn cứ luật
  thật để trích, dù trang cũ chưa đổi field `legal_basis` (README: "KHÔNG đụng wiki cũ").
- Đây là bản DÀI nhất trong đợt cào 18/7 (đủ 4 khoản, giữ nguyên số điểm i/ii/iii...) — không
  cắt bớt, vì khoản 1 định nghĩa đúng 5 nhóm là nội dung cốt lõi được yêu cầu.
""")

page("phap-luat/tt11-2021-dieu-11-khoan-1.md",
     dict(id="tt11-2021-dieu-11-khoan-1", role="legal",
          title="TT11/2021/TT-NHNN Điều 11 khoản 1 — Phân loại nợ (định tính, 5 nhóm)",
          topic="cic_nhom_no", tags="tt11,phan-loai-no,qppl-that",
          legal_basis="Thông tư 11/2021/TT-NHNN", effective_from="2021-10-01",
          effective_to="2024-06-30", status="replaced", so_hieu="11/2021/TT-NHNN",
          dieu="Điều 11 khoản 1", amended_by="31/2024/TT-NHNN",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2021/08/11-nhnn.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 11 khoản 1. Phân loại nợ và cam kết ngoại bảng theo phương pháp định tính (nguyên văn)

> **Phạm vi trích:** Điều 11 có 6 khoản (khoản 1 định nghĩa 5 nhóm; khoản 2-6 là điều kiện/thủ
> tục xin Ngân hàng Nhà nước chấp thuận áp dụng chính sách phân loại nợ định tính, không thuộc
> phạm vi "5 nhóm nợ" của demo — không trích, xem văn bản gốc qua `source_url` nếu cần).

1. Tổ chức tín dụng, chi nhánh ngân hàng nước ngoài phân loại nợ, cam kết ngoại bảng theo 05
   nhóm như sau:

   a) Nhóm 1 (Nợ đủ tiêu chuẩn): các khoản nợ được đánh giá có khả năng thu hồi đầy đủ cả nợ
      gốc và lãi đúng hạn. Cam kết ngoại bảng được đánh giá khách hàng có khả năng thực hiện
      đầy đủ nghĩa vụ theo cam kết.
   b) Nhóm 2 (Nợ cần chú ý): các khoản nợ được đánh giá có khả năng thu hồi đầy đủ cả nợ gốc và
      lãi nhưng có dấu hiệu khách hàng suy giảm khả năng trả nợ. Cam kết ngoại bảng có dấu hiệu
      suy giảm khả năng thực hiện cam kết.
   c) Nhóm 3 (Nợ dưới tiêu chuẩn): các khoản nợ được đánh giá KHÔNG có khả năng thu hồi nợ gốc
      và lãi khi đến hạn, có khả năng tổn thất. Cam kết ngoại bảng: khách hàng không có khả
      năng thực hiện đầy đủ nghĩa vụ. Nợ phải phân loại nhóm 3 theo khoản 4 Điều 8 Thông tư này.
   d) Nhóm 4 (Nợ nghi ngờ): các khoản nợ có khả năng tổn thất CAO. Cam kết ngoại bảng: khả năng
      khách hàng không thực hiện cam kết là RẤT CAO. Nợ phải phân loại nhóm 4 theo khoản 4 Điều
      8 Thông tư này.
   đ) Nhóm 5 (Nợ có khả năng mất vốn): các khoản nợ KHÔNG còn khả năng thu hồi, có khả năng mất
      vốn. Cam kết ngoại bảng: khách hàng không còn khả năng thực hiện nghĩa vụ. Nợ phải phân
      loại nhóm 5 theo khoản 4 Điều 8 Thông tư này.

## Ghi chú nghiệp vụ
Phương pháp ĐỊNH TÍNH (khoản này) chỉ áp dụng cho tổ chức tín dụng được NHNN CHẤP THUẬN riêng
(điều kiện tại khoản 2-6, không trích ở đây) — khác phương pháp ĐỊNH LƯỢNG mặc định tại
[[tt11-2021-dieu-10]] (ngưỡng ngày quá hạn cụ thể). Ca demo lab (assumptions `cic_block_min_group`)
dùng ngưỡng ĐỊNH LƯỢNG (Điều 10) làm chuẩn — trang này chỉ để agent phân biệt 2 phương pháp khi
bị hỏi, tránh nhầm "nhóm nợ CIC" là một khái niệm ĐỊNH TÍNH thuần cảm tính. Hiệu lực + cảnh báo
hết hiệu lực: xem [[tt11-2021-dieu-10]].
""")

page("phap-luat/luat-tctd-2024-dieu-04-khoan-24.md",
     dict(id="luat-tctd-2024-dieu-04-khoan-24", role="legal",
          title="Luật Các TCTD 2024 (32/2024/QH15) Điều 4 khoản 24 — Người có liên quan",
          topic="related_party", tags="luat-tctd,nguoi-co-lien-quan,qppl-that",
          legal_basis="Luật Các tổ chức tín dụng 2024 (32/2024/QH15)", effective_from="2024-07-01",
          status="active", so_hieu="32/2024/QH15", dieu="Điều 4 khoản 24",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/9/32-2024-qh15_1.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 4 khoản 24. Giải thích từ ngữ — "Người có liên quan" (nguyên văn)

24. Người có liên quan là tổ chức, cá nhân có quan hệ trực tiếp hoặc gián tiếp với tổ chức, cá
nhân khác thuộc một trong các trường hợp sau đây:

a) Công ty mẹ với công ty con và ngược lại; công ty mẹ với công ty con của công ty con và
   ngược lại; tổ chức tín dụng với công ty con của tổ chức tín dụng và ngược lại; tổ chức tín
   dụng với công ty con của công ty con của tổ chức tín dụng và ngược lại; các công ty con của
   cùng một công ty mẹ hoặc của cùng một tổ chức tín dụng với nhau; các công ty con của công ty
   con của cùng một công ty mẹ hoặc của cùng một tổ chức tín dụng với nhau; người quản lý, kiểm
   soát viên, thành viên Ban kiểm soát của công ty mẹ hoặc của tổ chức tín dụng, cá nhân hoặc
   tổ chức có thẩm quyền bổ nhiệm những người này với công ty con và ngược lại;
b) Công ty hoặc tổ chức tín dụng với người quản lý, kiểm soát viên, thành viên Ban kiểm soát
   của công ty hoặc tổ chức tín dụng đó hoặc với công ty, tổ chức có thẩm quyền bổ nhiệm những
   người đó và ngược lại;
c) Công ty hoặc tổ chức tín dụng với tổ chức, cá nhân sở hữu từ 05% vốn điều lệ hoặc vốn cổ
   phần có quyền biểu quyết trở lên tại công ty hoặc tổ chức tín dụng đó và ngược lại;
d) Cá nhân với vợ, chồng; cha mẹ đẻ, cha mẹ nuôi, cha dượng, mẹ kế, cha mẹ vợ, cha mẹ chồng;
   con đẻ, con nuôi, con riêng của vợ hoặc chồng, con dâu, con rể; anh, chị, em cùng cha mẹ;
   anh, chị, em cùng cha khác mẹ; anh, chị, em cùng mẹ khác cha; anh vợ, chị vợ, em vợ, anh
   chồng, chị chồng, em chồng, anh rể, em rể, chị dâu, em dâu của người cùng cha mẹ hoặc cùng
   cha khác mẹ, cùng mẹ khác cha (sau đây gọi là vợ, chồng, cha, mẹ, con, anh, chị, em); ông bà
   nội, ông bà ngoại; cháu nội, cháu ngoại; bác ruột, cô ruột, dì ruột, chú ruột, cậu ruột và
   cháu ruột;
đ) Công ty hoặc tổ chức tín dụng với cá nhân có mối quan hệ theo quy định tại điểm d khoản này
   với người quản lý, kiểm soát viên, thành viên Ban kiểm soát, thành viên góp vốn hoặc cổ đông
   sở hữu từ 05% vốn điều lệ hoặc vốn cổ phần có quyền biểu quyết trở lên của công ty hoặc tổ
   chức tín dụng đó và ngược lại;
e) Cá nhân được ủy quyền đại diện phần vốn góp cho tổ chức, cá nhân quy định tại các điểm a,
   b, c, d và đ khoản này với tổ chức, cá nhân ủy quyền; các cá nhân được ủy quyền đại diện
   phần vốn góp của cùng một tổ chức với nhau;
g) Pháp nhân, cá nhân khác có mối quan hệ tiềm ẩn rủi ro cho hoạt động của tổ chức tín dụng,
   chi nhánh ngân hàng nước ngoài được xác định theo quy định nội bộ của tổ chức tín dụng, chi
   nhánh ngân hàng nước ngoài hoặc theo yêu cầu bằng văn bản của Ngân hàng Nhà nước thông qua
   hoạt động thanh tra, giám sát;
h) Đối với quỹ tín dụng nhân dân, người có liên quan với khách hàng của quỹ tín dụng nhân dân
   bao gồm trường hợp quy định tại các điểm b, c, đ và g khoản này; khách hàng với vợ, chồng,
   cha, mẹ, con, anh, chị, em của khách hàng đó.

Đây là căn cứ định nghĩa hiện hành cho khái niệm "người có liên quan" mà [[tt39-2016-dieu-02-phuong-an-von]]
KHÔNG định nghĩa (TT39 chỉ nói về khách hàng vay, không phải quan hệ liên quan) — quan hệ liên
quan để tính trần NHÓM nằm ở [[luat-tctd-2024-dieu-136]].

## Ghi chú nghiệp vụ
- Định nghĩa rộng HƠN NHIỀU so với trang nghiệp vụ `wiki/legal/nhom-khach-lien-quan.md`
  (`gia-thuyet-lab` — chỉ liệt kê sở hữu ≥20%/điều hành/bảo lãnh/gia đình gần). Luật thật liệt
  kê 8 điểm (a-h): công ty mẹ-con nhiều tầng, sở hữu ≥**5%** (KHÔNG phải 20%!), quan hệ gia
  đình mở rộng (ông bà/cháu/cô dì chú bác/anh chị em dâu rể...), người được ủy quyền đại diện
  vốn góp, và một điểm "mở" (g) cho quan hệ tiềm ẩn rủi ro do NHNN/nội bộ tự xác định.
- **KHÔNG tự động đổi ngưỡng seed/tool theo số luật thật này** — bảng `party_relations` +
  ngưỡng `owns_pct≥20%` trong seed vẫn là giả thuyết lab (tag `gia-thuyet-lab`, xem
  RETRIEVAL-README §4). Đây là ĐỘ LỆCH THẬT giữa luật (5%) và giả thuyết demo (20%) — cố ý giữ
  nguyên seed cũ (không sửa số nghiệp vụ ngoài phạm vi nhiệm vụ cào), nhưng agent RAG khi trích
  dẫn Điều 4 khoản 24 này phải nói đúng "luật quy định 5%", không lẫn với ngưỡng 20% của tool.
""")

page("phap-luat/luat-tctd-2024-dieu-136.md",
     dict(id="luat-tctd-2024-dieu-136", role="legal",
          title="Luật Các TCTD 2024 (32/2024/QH15) Điều 136 — Giới hạn cấp tín dụng",
          topic="tran_cho_vay", tags="luat-tctd,gioi-han-cap-tin-dung,qppl-that",
          legal_basis="Luật Các tổ chức tín dụng 2024 (32/2024/QH15)", effective_from="2024-07-01",
          status="active", so_hieu="32/2024/QH15", dieu="Điều 136",
          source_url="https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/9/32-2024-qh15_2.pdf",
          crawled_at="2026-07-18"),
     """
## Điều 136. Giới hạn cấp tín dụng (nguyên văn, toàn bộ điều)

1. Tổng mức dư nợ cấp tín dụng đối với một khách hàng, một khách hàng và người có liên quan
   của khách hàng đó của ngân hàng thương mại, ngân hàng hợp tác xã, chi nhánh ngân hàng nước
   ngoài, quỹ tín dụng nhân dân, tổ chức tài chính vi mô không được vượt quá tỷ lệ sau đây:
   a) Từ ngày Luật này có hiệu lực thi hành đến trước ngày 01/01/2026: **14%** vốn tự có đối
      với một khách hàng; **23%** vốn tự có đối với một khách hàng và người có liên quan;
   b) Từ 01/01/2026 đến trước 01/01/2027: **13%** một khách hàng; **21%** khách hàng + liên quan;
   c) Từ 01/01/2027 đến trước 01/01/2028: **12%** một khách hàng; **19%** khách hàng + liên quan;
   d) Từ 01/01/2028 đến trước 01/01/2029: **11%** một khách hàng; **17%** khách hàng + liên quan;
   đ) Từ 01/01/2029: **10%** một khách hàng; **15%** khách hàng + liên quan (đây là mốc CUỐI lộ
      trình giảm dần — trùng đúng con số 15%/25%(*) mà seed lab đang giả định là mốc "hiện hành").
2. Tổng mức dư nợ cấp tín dụng đối với MỘT khách hàng không được vượt quá 15% vốn tự có của tổ
   chức tín dụng PHI ngân hàng; đối với một khách hàng và người có liên quan không được vượt
   quá 25% vốn tự có của tổ chức tín dụng phi ngân hàng.
3. Tổng mức dư nợ cấp tín dụng tại khoản 1/2 KHÔNG bao gồm khoản cho vay từ nguồn vốn ủy thác
   của Chính phủ/tổ chức/cá nhân mà tổ chức tín dụng nhận ủy thác không chịu rủi ro, hoặc
   trường hợp khách hàng vay là tổ chức tín dụng/chi nhánh ngân hàng nước ngoài khác.
4. Tổng mức dư nợ cấp tín dụng tại khoản 1/2 BAO GỒM cả tổng mức mua, nắm giữ, đầu tư vào trái
   phiếu do khách hàng, người có liên quan của khách hàng đó phát hành.
5. Giới hạn và điều kiện cấp tín dụng để đầu tư, kinh doanh cổ phiếu, trái phiếu doanh nghiệp
   thực hiện theo quy định của Thống đốc Ngân hàng Nhà nước.
6. Trường hợp nhu cầu vốn của một khách hàng và người có liên quan VƯỢT giới hạn tại khoản 1/2
   thì tổ chức tín dụng được cấp tín dụng HỢP VỐN theo quy định của Thống đốc NHNN.
7. Trường hợp ĐẶC BIỆT để thực hiện nhiệm vụ kinh tế - xã hội mà khả năng hợp vốn của các tổ
   chức tín dụng chưa đáp ứng được nhu cầu của một khách hàng thì THỦ TƯỚNG CHÍNH PHỦ quyết
   định mức cấp tín dụng tối đa vượt giới hạn khoản 1/2 cho từng trường hợp cụ thể. Thủ tướng
   Chính phủ quy định điều kiện, hồ sơ, thủ tục đề nghị chấp thuận mức này.
8. Tổng các khoản cấp tín dụng tại khoản 7 của MỘT tổ chức tín dụng không được vượt quá BỐN LẦN
   vốn tự có của tổ chức tín dụng đó.
9. Hạn mức thẻ tín dụng đối với cá nhân quy định tại khoản 1 Điều 134 và điểm đ khoản 1 Điều
   135 của Luật này thực hiện theo quy định của Thống đốc Ngân hàng Nhà nước.

Người có liên quan dùng để tính khoản 1: xem [[luat-tctd-2024-dieu-04-khoan-24]].

## Ghi chú nghiệp vụ
- **Phát hiện quan trọng (QA 18/7) — LỘ TRÌNH GIẢM DẦN, không phải một mốc cố định:** trần
  KHÔNG phải hằng số 15%/25% như wiki nghiệp vụ `wiki/legal/tran-cho-vay.md` (`gia-thuyet-lab`)
  giả định — luật thật quy định LỘ TRÌNH giảm dần theo năm (14%/23% giai đoạn 2024-2025 →
  10%/15% chỉ từ 01/01/2029). **Tại "hôm nay" 18/07/2026 (thời điểm cào), mốc ÁP DỤNG THẬT là
  khoản 1(b): 13% một khách hàng / 21% khách hàng+liên quan** (giai đoạn 01/01/2026 –
  31/12/2026), KHÔNG phải 15%/25%. Assumptions lab (`single_customer_cap_pct=0.15`,
  `related_group_cap_pct=0.25`) trùng khớp NGẪU NHIÊN với mốc CUỐI lộ trình (từ 2029) chứ không
  phải mốc hiện hành — đây là gia-thuyet-lab CỐ Ý đơn giản hoá (một mốc cố định thay vì lộ
  trình 5 giai đoạn) để demo gọn, KHÔNG PHẢI lỗi cào. Tool `legal_related_exposure` VẪN dùng
  đúng số trong bảng `assumptions` (nguồn số duy nhất theo README §1) — trang này chỉ để agent
  trả lời đúng khi khách hỏi thẳng "luật thật quy định bao nhiêu %" (câu hỏi kiểu audit/thanh
  tra) mà không lẫn với số vận hành demo.
- Khoản 2 (tổ chức tín dụng PHI ngân hàng: 15%/25% cố định, không lộ trình) khớp NGUYÊN VĂN với
  số seed — nếu SHB được xem như ngân hàng thương mại thì áp khoản 1 (có lộ trình); đề bài lab
  không phân biệt rõ loại hình nên đang mặc định dùng số như tổ chức phi-ngân-hàng — ghi nhận
  KHÔNG sửa (ngoài phạm vi nhiệm vụ cào, chỉ nêu THƯỚC cho vòng train sau nếu cần soát lại).
- 2 luật sửa đổi sau (Luật 43/2024/QH15 hiệu lực 01/08/2024, Luật 96/2025/QH15 hiệu lực
  15/10/2025) ĐÃ được kiểm tra trực tiếp — KHÔNG đụng Điều 4 hay Điều 136 (sửa các điều khác:
  200/210 và 169/172/179/180/183/193/198a-c). Đối chiếu: văn bản hợp nhất 158/VBHN-VPQH (Văn
  phòng Quốc hội, chinhphu.vn) + luatvietnam.vn — khớp hoàn toàn, không có sửa đổi ẩn.
- Điều "khu vực" mà brief ban đầu nhắc tới KHÔNG tìm thấy như một điều tách biệt — nhiều khả
  năng chính là khoản 6-7 Điều này (hợp vốn khi vượt trần; Thủ tướng quyết mức tối đa cho
  "nhiệm vụ kinh tế - xã hội" đặc biệt) — không có điều luật nào khác nói về giới hạn theo
  khu vực địa lý được tìm thấy, không bịa thêm.
""")

# ═══════════════════════════ INDEX ═══════════════════════════

for role, pages_of in (("legal", ["tran-cho-vay", "nhom-khach-lien-quan", "muc-dich-vay-han-che",
                                  "checklist-giay-to", "xac-minh-3-tru", "phan-loai-no-cic",
                                  "co-cau-no"]),
                       ("credit", ["chinh-sach-dscr-ltv", "phan-cap-tham-quyen"]),
                       ("products", ["goi-tieu-dung", "goi-the-chap", "goi-doanh-nghiep",
                                     "uu-dai-tet-68", "qd-2025-tet", "qd-2026-laisuat"])):
    listing = "\n".join(f"- [[{p}]]" for p in pages_of)
    page(f"{role}/INDEX.md",
         dict(id=f"index-{role}", role=role, title=f"Mục lục wiki {role}", topic="index",
              status="active"),
         f"Mục lục kho tri thức {role} — tra trang bằng tool `wiki_lookup(topic|id)`,"
         f" tìm chữ bằng `wiki_search(q)`, đi quan hệ văn bản bằng `wiki_related_docs(page)`.\n\n"
         f"{listing}")

# phap-luat: KHÔNG gộp vào tuple "legal" trên (giữ wiki/legal/INDEX.md cũ nguyên vẹn, đúng
# RETRIEVAL-README "KHÔNG đụng wiki cũ") — mục lục riêng cho 10 trang QPPL thật cào 18/7.
_PHAP_LUAT_PAGES = [
    "tt39-2016-dieu-02-phuong-an-von", "tt39-2016-dieu-07", "tt39-2016-dieu-08",
    "tt06-2023-dieu-01-khoan-1", "tt06-2023-dieu-01-khoan-2", "tt06-2023-dieu-02",
    "tt11-2021-dieu-10", "tt11-2021-dieu-11-khoan-1",
    "luat-tctd-2024-dieu-04-khoan-24", "luat-tctd-2024-dieu-136",
]
page("phap-luat/INDEX.md",
     dict(id="index-phap-luat", role="legal", title="Mục lục wiki phap-luat (QPPL thật)",
          topic="index", status="active"),
     "Mục lục 10 trang văn bản quy phạm pháp luật THẬT (nguyên văn, cào 18/7 từ"
     " vanban.chinhphu.vn, đối chiếu 2 nguồn — xem RETRIEVAL-README §1/§2). Khác trang"
     " `wiki/legal/*.md` cũ (diễn giải nghiệp vụ, `gia-thuyet-lab`) — đây là VĂN BẢN GỐC để"
     " trích dẫn khi cần \"luật nói gì\". Cạnh sửa-đổi thật: TT39/2016 ⇄ TT06/2023"
     " (đi [[tt06-2023-dieu-01-khoan-2]]/[[tt06-2023-dieu-02]] bằng `wiki_related_docs`).\n\n"
     "### Thông tư 39/2016/TT-NHNN (gốc) + Thông tư 06/2023/TT-NHNN (sửa đổi)\n"
     + "\n".join(f"- [[{p}]]" for p in _PHAP_LUAT_PAGES[:6]) +
     "\n\n### Thông tư 11/2021/TT-NHNN — phân loại nợ (đã hết hiệu lực 01/07/2024, xem trang)\n"
     + "\n".join(f"- [[{p}]]" for p in _PHAP_LUAT_PAGES[6:8]) +
     "\n\n### Luật Các tổ chức tín dụng 2024 (32/2024/QH15) — giới hạn cấp tín dụng\n"
     + "\n".join(f"- [[{p}]]" for p in _PHAP_LUAT_PAGES[8:]))


def main() -> None:
    for rel, content in PAGES.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    print(f"wrote {len(PAGES)} pages under {ROOT}")


if __name__ == "__main__":
    main()
