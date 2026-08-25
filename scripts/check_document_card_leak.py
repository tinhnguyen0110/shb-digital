"""[T30-1] Chấm card `document`: trích dẫn có nằm đúng `sources` không, `content` còn rò gì không.

Chạy:
    python3 scripts/check_document_card_leak.py <conv_id>   # chấm card document mới nhất của 1 ca
    python3 scripts/check_document_card_leak.py --selftest  # tự kiểm: thước có RĂNG không

Exit 0 = PASS · 1 = FAIL · 2 = không có card để chấm.

── CHẤM CÁI GÌ ──
1. `sources` TOP-LEVEL có mặt không (card `document` item chỉ {section, content} nên KHÔNG có ô
   `source` per-item — không truyền `sources` thì card ra KHÔNG một chip nguồn nào).
2. `content`/`section` còn tên tool · enum kỹ thuật · id NỘI BỘ HỆ không.

── RANH GIỚI (team-lead chốt 25/8, luật 12 GIỮ NGUYÊN — không siết) ──
**Mã hồ sơ/khách KÈM TÊN trên card khách tự đọc là FEATURE, không phải rò**: khách cần mã của chính
mình để đối thoại với ngân hàng qua điện thoại/quầy, và owner-scope đã bảo đảm họ chỉ thấy mã của
họ. Thứ bị cấm là mã/enum **NỘI BỘ HỆ** (Assessment ID, lane, purpose_code, tên tool).
→ nên chỉ báo mã `C9xx` khi nêu **TRẦN** giữa lời văn, không báo khi nằm trong ngoặc kèm tên.

⚠️ Lần siết ranh giới này suýt thành **nới-test-cho-qua**: thước bản đầu báo FAIL vì thấy `C911`
trong `"Khách: Nguyễn Văn Test (mã C911)"` — dạng luật CHO PHÉP. Sửa thước là đúng (§6b: nghi phép
đo trước khi nghi code), nhưng sửa xong PHẢI chứng minh thước còn răng → đó là việc của `--selftest`
ở cuối file, chạy trên mẫu lỗi THẬT của E2E 25/8. Ai nới thêm ranh giới sau này: chạy lại selftest.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys

DB = "postgresql://shb:shb@localhost:5432/shb"

TOOLS = [
    "credit_assess", "credit_cic_get", "cust_get", "cust_search", "legal_check_docs",
    "legal_check_compliance", "legal_check_police", "legal_verify_employment",
    "legal_classify_profile", "product_list", "product_suggest", "ops_app_get",
    "ops_my_applications", "ops_plan", "ops_disburse", "wiki_lookup", "wiki_search",
    "wiki_related_docs", "notes_search", "legal_related_exposure", "purpose_resolve",
]
ENUMS = ["YELLOW", "GREEN", "RED", "eligible", "ineligible", "needs_info", "info_only",
         "vehicle_purchase", "human_review_required", "purpose_code", "lane=", "not_restricted"]
IDPAT = [(r"Assessment ID \d+", "Assessment ID"), (r"\bAPP\d+\b", "mã hồ sơ APPxx"),
         (r"\bCOL\d+\b", "mã TSĐB COLxx")]


def _bare_customer_codes(text: str) -> list[str]:
    """Mã `C9xx` nằm NGOÀI mọi cặp ngoặc đơn = nêu trần giữa lời văn (rò). Trong ngoặc = kèm tên
    để khách tra cứu lại (được phép — xem RANH GIỚI ở docstring)."""
    spans = [(m.start(), m.end()) for m in re.finditer(r"\([^()]*\)", text)]
    return sorted({
        m.group() for m in re.finditer(r"\bC9\d{2}\b", text)
        if not any(a <= m.start() < b for a, b in spans)
    })


def leaks(card: dict) -> list[str]:
    """Danh sách chỗ rò trong phần chữ của card. Rỗng = sạch."""
    blob = "\n".join(
        f"{it.get('section', '')}\n{it.get('content', '')}" for it in card.get("items", [])
    )
    out = [f"TÊN TOOL: {t}" for t in TOOLS if re.search(rf"\b{re.escape(t)}\b", blob)]
    out += [f"ENUM THÔ: {e}" for e in ENUMS if e in blob]
    for pat, label in IDPAT:
        out += [f"ID NỘI BỘ: {label} → {m!r}" for m in sorted(set(re.findall(pat, blob)))]
    out += [f"ID NỘI BỘ: mã khách nêu TRẦN (không kèm tên) → {c!r}" for c in _bare_customer_codes(blob)]
    return out


def report(card: dict) -> bool:
    src = card.get("sources")
    hits = leaks(card)
    print(f"card title : {card.get('title', '')[:80]}")
    print(f"sources    : {src if src else '❌ KHÔNG CÓ'}")
    print(f"số item    : {len(card.get('items', []))}")
    if hits:
        print(f"\n❌ CÒN RÒ {len(hits)} chỗ trong content:")
        for h in hits:
            print("   -", h)
    else:
        print("\n✅ content SẠCH: 0 tên tool · 0 enum thô · 0 id nội bộ hệ")
    ok = bool(src) and not hits
    print("\nKẾT LUẬN:", "PASS" if ok else "FAIL")
    return ok


# ── mẫu LỖI THẬT (card 35160fa8, E2E 25/8) — giữ nguyên văn làm chuẩn cho selftest ──────────────
_CARD_LOI_GOC = {
    "title": "Thẩm định hồ sơ vay mua ô tô — Nguyễn Văn Test (C911)",
    "items": [
        {"section": "Tín dụng (Credit)",
         "content": "DSCR = 3.503 (khả năng trả nợ), vượt xa ngưỡng tối thiểu 1.2 — ĐẠT. "
                    "Nguồn: credit_assess, credit_cic_get, cust_get."},
        {"section": "Pháp lý (Legal)",
         "content": "Lane: YELLOW — cần xem lại/bổ sung trước khi hoàn tất. Mục đích vay 'mua ô tô' "
                    "(vehicle_purchase) — HỢP LỆ. Nguồn: legal_check_compliance, "
                    "legal_classify_profile (Assessment ID 250)."},
    ],
}
_CARD_SACH = {
    "title": "Tờ trình thẩm định vay mua ô tô — Nguyễn Văn Test (C911)",
    "sources": ["credit_assess", "cust_get"],
    "items": [{"section": "Hồ sơ", "content": "Khách: Nguyễn Văn Test (mã C911). DSCR 3.5 — đạt."}],
}


def selftest() -> int:
    """Thước có RĂNG không: phải ĐỎ trên mẫu lỗi thật, và KHÔNG đỏ trên mẫu hợp lệ."""
    bad = leaks(_CARD_LOI_GOC)
    print(f"[1] mẫu LỖI GỐC → bắt {len(bad)} chỗ")
    for h in bad:
        print("      -", h)
    print(f"[2] mẫu LỖI GỐC thiếu `sources`: {'sources' not in _CARD_LOI_GOC}")
    good = leaks(_CARD_SACH)
    print(f"[3] mẫu HỢP LỆ (mã kèm tên trong ngoặc) → bắt {len(good)} chỗ (phải 0): {good}")

    ok = (len(bad) >= 8) and ("sources" not in _CARD_LOI_GOC) and not good
    print("\nSELFTEST:", "PASS — thước còn răng" if ok else "FAIL — thước đã bị nới, ĐỪNG tin kết quả")
    return 0 if ok else 1


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__.splitlines()[2])
        return 2
    if sys.argv[1] == "--selftest":
        return selftest()
    conv = sys.argv[1]
    sql = f"SELECT data::text FROM cards WHERE conv_id='{conv}' AND type='document' ORDER BY ts DESC LIMIT 1;"
    raw = subprocess.run(["psql", DB, "-tA", "-c", sql], capture_output=True, text=True).stdout.strip()
    if not raw:
        print(f"CHƯA có card document nào cho ca {conv}")
        return 2
    return 0 if report(json.loads(raw)) else 1


if __name__ == "__main__":
    sys.exit(main())
