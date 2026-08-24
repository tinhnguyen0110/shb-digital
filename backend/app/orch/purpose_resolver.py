"""purpose_resolve — resolver TẤT ĐỊNH cho `purpose_code` (T21-1, D-104 "nút thống trị").

Thay khâu Legal tự-đoán/tự-hỏi mã mục đích vay (đo 24/8: 4 mode ĐỒNG XU A/B/C/D2, D2 = tự gán
KHÔNG NGUỒN) bằng 1 tool tất định: cùng input → cùng output, MỌI mã kèm `basis` truy được nguồn.
KHÔNG LLM/embedding (B9b — vùng sai-là-sai-tiền). Mount vào COMMON server (vỏ sở hữu) — KHÔNG
sửa `roles/**` (N1); `legal_classify_profile`/`legal_check_compliance` nhận `purpose_code` y
nguyên, resolver chỉ SẢN XUẤT code đó tất định thay vì để model đoán.

── KHẢO SÁT NGUỒN-SỰ-THẬT (bắt buộc theo dispatch — kết quả 24/8, ghi rõ từng code lấy từ đâu) ──

Tập `purpose_code` HỢP LỆ nằm ở ĐÂU trong hệ thống (grep + query trực tiếp, không suy đoán):
  1. `roles/legal/functions.py::legal_check_compliance` — CHẤP NHẬN BẤT KỲ string nào làm
     purpose_code; mã KHÔNG có trong `restricted_purposes` → trả thẳng
     `{"restriction": "not_restricted", "verdict": "clear"}` (không lỗi, không từ chối).
  2. `roles/legal/functions.py::legal_classify_profile` — `purpose_code` param OPTIONAL; khi
     KHÔNG truyền, tiêu chí "purpose" bị BỎ HẲN khỏi lane scoring (không phạt, không thưởng).
  3. Bảng `restricted_purposes` (Postgres, PK `purpose_code`) — ĐÂY LÀ catalog DUY NHẤT được
     ENUMERATE có nguồn DB thật trong toàn hệ thống. Đúng 6 dòng (soát 24/8, `\\d` + SELECT):
       bds_speculation        | Đầu cơ bất động sản                 | banned      | gia-thuyet-lab
       gambling               | Cờ bạc / cá cược                    | banned      | gia-thuyet-lab
       crypto_trading         | Đầu tư tiền mã hoá                  | banned      | gia-thuyet-lab
       securities_investment  | Đầu tư chứng khoán                  | conditional | gia-thuyet-lab
       debt_refinance         | Đảo nợ / tái cấp vốn khoản vay khác | conditional | gia-thuyet-lab
       business_expansion     | Mở rộng sản xuất kinh doanh         | conditional | gia-thuyet-lab
  4. 2 trang wiki liên quan (role=legal, tra bằng wiki_lookup/wiki_search — đúng trang "C016
     từng tự tra ra"):
       - `muc-dich-vay-han-che` — liệt kê LẠI 6 mã trên (diễn giải văn bản), tự khai rõ:
         "Nguồn máy-đọc: bảng restricted_purposes... khi kết luận PHẢI dẫn purpose_code từ tool,
         không tự nhớ danh mục."
       - `vi-du-muc-dich-vay-cam` — VÍ DỤ LỜI KHÁCH THẬT cho từng mã trong 6 mã trên (vd
         "chờ giá lên bán lại" → bds_speculation, "đặt cược thể thao" → gambling...). ĐÂY LÀ
         nguồn cho bảng `_RESTRICTED_ALIASES` dưới — mỗi dòng alias comment thẳng cụm gốc trong
         trang này.
  5. `applications`/`products` (schema + toàn bộ 10 dòng products đã soát) — KHÔNG có cột nào
     liên quan mục đích vay. `grep -rln "mục đích\\|purpose" roles/*/functions.py roles/*/SKILL.md`
     ra thêm `roles/credit/functions.py`, 3 SKILL.md khác — đọc hết, chỉ là PROSE nhắc tới khái
     niệm `purpose_code`/lane, KHÔNG có thêm catalog nào khác.

KẾT LUẬN KHẢO SÁT: toàn hệ thống chỉ enumerate ĐÚNG 6 mã "hạn chế" (banned/conditional) — không
có bảng nào liệt kê mục đích vay BÌNH THƯỜNG (mua xe, sửa nhà, học phí...). Nhưng chính
Verification của dispatch này đòi hỏi resolver xử lý được các câu KHÔNG hạn chế đó
("mua xe máy"→resolved, "mua xe + sửa nhà"→ambiguous 2 candidates) — bất khả thi nếu catalog chỉ
có 6 mã hạn chế (mọi câu "mua xe" sẽ luôn ra unknown). QUYẾT ĐỊNH (decide-and-log, đã hỏi ý kiến
kỹ thuật trước khi build — báo architect trong report T21-1): dựng THÊM 1 tầng catalog THỨ HAI,
"category" — VỎ TỰ ĐỊNH NGHĨA, khác hẳn tầng "restricted" (DB-sourced) về NGUỒN GỐC lẫn Ý NGHĨA:
  - Tầng "restricted" (6 mã, DB `restricted_purposes`): có ý nghĩa COMPLIANCE thật — khớp →
    LUÔN kèm `warning`, resolver KHÔNG tự chặn (đó là việc legal_check_compliance).
  - Tầng "category" (7 mã, hằng số tĩnh trong file — KHÔNG bảng DB nào backing): CHỈ để CHUẨN
    HOÁ audit-trail cho mục đích vay BÌNH THƯỜNG — với `legal_check_compliance`, các mã này và
    MỌI string lạ khác đều = "not_restricted"/"clear" như nhau (không có ý nghĩa compliance khác
    biệt gì so với KHÔNG resolve được gì cả). basis vẫn ghi rõ alias nào khớp → KHÔNG lặp lại lỗi
    D2 "tự gán không nguồn" (mọi code, kể cả tầng category, đều truy ngược được về 1 dòng cụ thể
    trong file này, KHÔNG phải model tự bịa).
  - PHÂN GIẢI ƯU TIÊN: restricted LUÔN được thử TRƯỚC — có ≥1 match ở tầng restricted → tầng
    category KHÔNG được xét tới nữa (dù text đó cũng chứa từ khoá category). Compliance-critical
    signal không bao giờ bị pha loãng/che khuất bởi 1 từ khoá category trùng hợp (test
    `test_restricted_wins_over_category_when_both_match`).
  - Mỗi kết quả trả thêm field `source` ("restricted"|"category"|None) — phân biệt được ngay
    mã có backing compliance thật hay chỉ là nhãn chuẩn-hoá.

── THUẬT TOÁN (theo Logic/Algorithm dispatch — không tự chế thêm) ──

1. Chuẩn hoá: cắt ≤500 ký tự → lower → strip → bỏ dấu tiếng Việt (bảng dịch tĩnh) → gọn khoảng
   trắng.
2. text rỗng sau chuẩn hoá → unknown sạch (không đọc DB).
3. Catalog restricted đọc LỖI/RỖNG (DB thiếu bảng) → unknown + warning NGAY — KHÔNG rơi xuống
   tầng category (an toàn tuân thủ đi trước: catalog compliance hỏng thì không dám tự tin
   resolve theo tầng "chỉ để chuẩn hoá").
4. Tầng 1 — exact: text CHÍNH LÀ 1 code hợp lệ (bất kỳ tầng nào) → resolved, basis='exact'.
5. Tầng 2 — keyword, restricted trước rồi mới category: điểm = số keyword khớp (substring trên
   chuỗi đã chuẩn hoá); sort tất định (score DESC, code ASC). ĐÚNG 1 candidate → resolved. NHIỀU
   → ambiguous. KHÔNG (ở CẢ 2 tầng) → unknown, candidates = top-3 theo thứ tự alphabet toàn
   catalog (KHÔNG phải semantic-nearest — spec cấm LLM/embedding, đây chỉ là fallback tất định
   để `candidates` không rỗng).
6. Match rơi vào tầng restricted (resolved hoặc ambiguous) → LUÔN kèm `warning` nhắc gọi
   `legal_check_compliance` lấy verdict chính thức — resolver không tự chặn.

`loan_type` NHẬN nhưng KHÔNG dùng để bias scoring trong sprint này — dispatch không cho thuật
toán cụ thể nào dùng nó (chỉ khai trong signature `purpose_resolve(conn, text, loan_type=None)`);
để trống chỗ mở rộng tương lai thay vì tự chế logic không có trong spec.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import psycopg2
from claude_agent_sdk import tool

log = logging.getLogger("orch.purpose_resolver")

_MAX_TEXT_LEN = 500  # defensive truncation (dispatch: "text 5000 ký tự → cắt")

# ── bỏ dấu tiếng Việt — bảng dịch TĨNH (không lib mới, dispatch §2) ───────────
_VN_GROUPS = {
    "a": "áàảãạăắằẳẵặâấầẩẫậ",
    "e": "éèẻẽẹêếềểễệ",
    "i": "íìỉĩị",
    "o": "óòỏõọôốồổỗộơớờởỡợ",
    "u": "úùủũụưứừửữự",
    "y": "ýỳỷỹỵ",
    "d": "đ",
}
_VN_TRANSLATE = str.maketrans({ch: base for base, chars in _VN_GROUPS.items() for ch in chars})
_WS_RE = re.compile(r"\s+")


def _normalize(text: str | None) -> str:
    """lower + strip + bỏ dấu + gọn khoảng trắng; cắt ≤500 ký tự trước khi xử lý (defensive)."""
    if not text:
        return ""
    t = text[:_MAX_TEXT_LEN].lower().strip().translate(_VN_TRANSLATE)
    return _WS_RE.sub(" ", t).strip()


# ── Tầng "restricted" — alias VỎ-VIẾT, NGUỒN = wiki `vi-du-muc-dich-vay-cam` (mỗi dòng trích
# cụm gốc trong trang). purpose_name (DB, đọc live trong _load_catalog) LUÔN là 1 keyword base
# THÊM VÀO — alias dưới đây chỉ là BỔ SUNG cách nói tự nhiên khách hay dùng. Mỗi tuple
# (keyword_đã_chuẩn_hoá, nguồn). ─────────────────────────────────────────────────────────────
_RESTRICTED_ALIASES: dict[str, list[tuple[str, str]]] = {
    "bds_speculation": [
        ("cho gia len ban lai", "wiki:vi-du-muc-dich-vay-cam — 'chờ giá lên bán lại'"),
        ("doi sot dat", "wiki:vi-du-muc-dich-vay-cam — 'đợi sốt đất'"),
        ("mua de luot song", "wiki:vi-du-muc-dich-vay-cam — 'mua để lướt sóng'"),
    ],
    "gambling": [
        ("dat cuoc the thao", "wiki:vi-du-muc-dich-vay-cam — 'đặt cược thể thao'"),
        ("go von song bai", "wiki:vi-du-muc-dich-vay-cam — 'gỡ vốn sòng bài'"),
    ],
    "crypto_trading": [
        ("mua coin", "wiki:vi-du-muc-dich-vay-cam — 'mua thêm coin đang lỗ'"),
        ("dau tu tien so", "wiki:vi-du-muc-dich-vay-cam — 'đầu tư một dự án tiền số'"),
    ],
    "securities_investment": [
        ("co phieu margin", "wiki:vi-du-muc-dich-vay-cam — 'mua thêm cổ phiếu margin'"),
        ("gop von quy dau tu", "wiki:vi-du-muc-dich-vay-cam — 'góp vốn quỹ đầu tư'"),
    ],
    "debt_refinance": [
        ("tra khoan vay ngan hang khac", "wiki:vi-du-muc-dich-vay-cam — 'trả khoản vay ngân hàng khác đang lãi cao'"),
        ("gop no nhieu noi", "wiki:vi-du-muc-dich-vay-cam — 'gộp nợ nhiều nơi thành một khoản'"),
    ],
    "business_expansion": [
        ("mo rong xuong co khi", "wiki:vi-du-muc-dich-vay-cam — 'mở rộng xưởng cơ khí'"),
        ("mua day chuyen san xuat", "wiki:vi-du-muc-dich-vay-cam — 'mua thêm dây chuyền sản xuất'"),
    ],
}

# ── Tầng "category" — VỎ TỰ ĐỊNH NGHĨA (KHÔNG bảng DB nào enumerate mục đích vay BÌNH THƯỜNG —
# xem KHẢO SÁT trên). KHÔNG có ý nghĩa compliance riêng (mọi mã NGOÀI 6 mã restricted đều
# "not_restricted"/"clear" như nhau với legal_check_compliance) — CHỈ để chuẩn hoá audit-trail,
# thoả yêu cầu Verification của CHÍNH dispatch này ("mua xe máy"→resolved, "mua xe + sửa nhà"→
# ambiguous). Mỗi alias vẫn có `basis` khi khớp (khác D2: không phải model tự bịa vô căn cứ). ──
_CATEGORY_LABELS: dict[str, str] = {
    "vehicle_purchase": "Mua xe (ô tô/xe máy)",
    "home_renovation": "Sửa chữa/cải tạo nhà",
    "home_purchase": "Mua nhà để ở",
    "education": "Học phí / du học",
    "medical": "Khám chữa bệnh",
    "wedding": "Đám cưới",
    "general_consumption": "Tiêu dùng cá nhân chung",
}
_SHELL_SRC = "vỏ tự định nghĩa (KHÔNG bảng DB backing) — danh mục vay tiêu dùng phổ biến, xem docstring KHẢO SÁT"


def _shell_kw(*phrases: str) -> list[tuple[str, str]]:
    return [(p, _SHELL_SRC) for p in phrases]


_CATEGORY_ALIASES: dict[str, list[tuple[str, str]]] = {
    "vehicle_purchase": _shell_kw("mua xe", "mua o to", "mua xe may", "mua xe hoi"),
    "home_renovation": _shell_kw("sua nha", "sua chua nha", "cai tao nha"),
    "home_purchase": _shell_kw("mua nha de o", "mua nha", "mua can ho", "mua chung cu"),
    "education": _shell_kw("hoc phi", "du hoc", "dong hoc phi", "hoc tap"),
    "medical": _shell_kw("chua benh", "vien phi", "kham chua benh"),
    "wedding": _shell_kw("dam cuoi", "cuoi hoi"),
    "general_consumption": _shell_kw("tieu dung ca nhan", "chi tieu ca nhan"),
}


_Catalog = dict[str, dict[str, dict[str, Any]]]  # {"restricted"|"category": {code: {label,restriction,keywords}}}


def _load_catalog(conn: Any) -> _Catalog | None:
    """Đọc catalog 2 tầng. restricted = DB `restricted_purposes` (live, ORDER BY code — tất định)
    UNION alias tĩnh; category = hằng số tĩnh (không đụng DB). None ⟺ DB lỗi/bảng thiếu — caller
    coi là "catalog rỗng", KHÔNG raise (defensive dispatch)."""
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT purpose_code, purpose_name, restriction FROM restricted_purposes ORDER BY purpose_code")
            rows = cur.fetchall()
    except psycopg2.Error as e:
        log.warning("purpose_resolve: đọc restricted_purposes lỗi (coi như catalog rỗng): %s", e)
        return None
    restricted: dict[str, dict[str, Any]] = {}
    for purpose_code, purpose_name, restriction in rows:
        keywords: list[tuple[str, str]] = []
        norm_name = _normalize(purpose_name)
        if norm_name:
            keywords.append((norm_name, "restricted_purposes.purpose_name (DB)"))
        keywords.extend(_RESTRICTED_ALIASES.get(purpose_code, []))
        restricted[purpose_code] = {
            "label": purpose_name or purpose_code,
            "restriction": restriction,
            "keywords": keywords,
        }
    category = {
        code: {"label": _CATEGORY_LABELS[code], "restriction": None, "keywords": _CATEGORY_ALIASES[code]}
        for code in _CATEGORY_LABELS
    }
    return {"restricted": restricted, "category": category}


def _score_tier(normalized_text: str, tier_catalog: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Điểm = số keyword khớp (substring) per code; sort tất định (score DESC, code ASC)."""
    scored = []
    for code, entry in tier_catalog.items():
        matched = [kw for kw, _src in entry["keywords"] if kw and kw in normalized_text]
        if matched:
            scored.append({"code": code, "label": entry["label"], "score": len(matched), "matched_keywords": matched})
    scored.sort(key=lambda c: (-c["score"], c["code"]))
    return scored


def _keyword_source(tier_catalog: dict[str, dict[str, Any]], code: str, keyword: str) -> str:
    for kw, src in tier_catalog[code]["keywords"]:
        if kw == keyword:
            return src
    return "?"  # lý thuyết không xảy ra — matched_keywords luôn tới từ chính list này


def _restricted_warning(codes: list[str], tier_catalog: dict[str, dict[str, Any]]) -> str:
    labels = ", ".join(f"{c}({tier_catalog[c]['restriction']})" for c in codes)
    return (
        f"khớp mã trong danh mục HẠN CHẾ: {labels} — gọi legal_check_compliance để có verdict "
        "chính thức, tool này KHÔNG tự chặn."
    )


def _build_result(tier_name: str, scored: list[dict[str, Any]], catalog: _Catalog) -> dict[str, Any]:
    tier_catalog = catalog[tier_name]
    warning = _restricted_warning([c["code"] for c in scored], tier_catalog) if tier_name == "restricted" else None
    if len(scored) == 1:
        c = scored[0]
        primary_kw = c["matched_keywords"][0]
        src = _keyword_source(tier_catalog, c["code"], primary_kw)
        basis = f"keyword: '{primary_kw}' khớp code '{c['code']}' (tầng {tier_name}, nguồn: {src})"
        if len(c["matched_keywords"]) > 1:
            basis += f" +{len(c['matched_keywords']) - 1} keyword khác cùng code"
        return {
            "status": "resolved",
            "code": c["code"],
            "label": c["label"],
            "source": tier_name,
            "candidates": [],
            "basis": basis,
            "warning": warning,
        }
    candidates = [{"code": c["code"], "label": c["label"], "score": c["score"]} for c in scored]
    basis = f"{len(scored)} code cùng khớp keyword trong tầng '{tier_name}': " + ", ".join(
        f"{c['code']}({c['matched_keywords'][0]})" for c in scored
    )
    return {
        "status": "ambiguous",
        "code": None,
        "label": None,
        "source": tier_name,
        "candidates": candidates,
        "basis": basis,
        "warning": warning,
    }


def _unknown_result(catalog: _Catalog | None, basis: str, warning: str | None = None) -> dict[str, Any]:
    candidates: list[dict[str, Any]] = []
    if catalog:
        all_entries = sorted({**catalog["restricted"], **catalog["category"]}.items(), key=lambda kv: kv[0])
        candidates = [{"code": code, "label": entry["label"], "score": 0} for code, entry in all_entries[:3]]
    return {
        "status": "unknown",
        "code": None,
        "label": None,
        "source": None,
        "candidates": candidates,
        "basis": basis,
        "warning": warning,
    }


def purpose_resolve(conn: Any, text: str | None, loan_type: str | None = None) -> dict[str, Any]:
    """Tra `purpose_code` TẤT ĐỊNH từ lời khách/mô tả tự do — xem docstring module (KHẢO SÁT +
    THUẬT TOÁN). Trả dict luôn ĐỦ 7 field: status(resolved|ambiguous|unknown), code, label,
    source(restricted|category|None), candidates([{code,label,score}]), basis(str, luôn có),
    warning(str|None). `loan_type` nhận nhưng chưa dùng trong scoring (xem docstring)."""
    del loan_type  # nhận theo signature dispatch, chưa có thuật toán dùng tới (xem docstring)
    normalized = _normalize(text)
    if not normalized:
        return _unknown_result(None, "text rỗng/None sau chuẩn hoá — không có gì để khớp")

    catalog = _load_catalog(conn)
    if catalog is None or not catalog["restricted"]:
        return _unknown_result(
            None,
            "catalog restricted_purposes rỗng/lỗi đọc DB — không tra được compliance, KHÔNG thử "
            "tầng category (an toàn tuân thủ đi trước)",
            warning="catalog hạn chế rỗng — cần thẩm định thủ công, KHÔNG tự kết luận mục đích an toàn",
        )

    all_codes = {**catalog["restricted"], **catalog["category"]}
    if normalized in all_codes:
        tier = "restricted" if normalized in catalog["restricted"] else "category"
        entry = all_codes[normalized]
        warning = _restricted_warning([normalized], catalog["restricted"]) if tier == "restricted" else None
        return {
            "status": "resolved",
            "code": normalized,
            "label": entry["label"],
            "source": tier,
            "candidates": [],
            "basis": f"exact: text CHÍNH LÀ code hợp lệ '{normalized}' (tầng {tier})",
            "warning": warning,
        }

    for tier_name in ("restricted", "category"):  # restricted THẮNG ties — xem docstring
        scored = _score_tier(normalized, catalog[tier_name])
        if scored:
            return _build_result(tier_name, scored, catalog)

    return _unknown_result(
        catalog,
        "không khớp exact/keyword ở tầng nào (restricted lẫn category) — top-3 gợi ý là alphabet "
        "cố định (KHÔNG phải semantic-nearest, spec cấm LLM/embedding)",
    )


def _text(payload: dict[str, Any]) -> dict[str, Any]:
    import json

    return {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]}


@tool(
    name="purpose_resolve",
    description=(
        "Tra mã mục đích vay (purpose_code) TẤT ĐỊNH từ lời khách nói tự do (vd 'mua xe máy', "
        "'đầu cơ đất chờ giá lên'). Gọi tool này TRƯỚC KHI hỏi người dùng mã mục đích vay — chỉ "
        "hỏi khi status=ambiguous/unknown, và hỏi bằng candidates kèm theo (KHÔNG tự đoán mã). "
        "status=resolved → dùng code thẳng cho legal_check_compliance/legal_classify_profile. "
        "warning≠null → mã rơi vào danh mục HẠN CHẾ, vẫn phải gọi legal_check_compliance để có "
        "verdict chính thức (tool này không tự chặn, chỉ cảnh báo)."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "lời khách/mô tả mục đích vay (tiếng Việt tự do)"},
            "loan_type": {"type": "string", "description": "loại vay nếu đã biết (chưa dùng trong scoring — dự phòng)"},
        },
        "required": ["text"],
    },
)
async def purpose_resolve_tool(args: dict[str, Any]) -> dict[str, Any]:
    """SDK wrapper — acquire/release conn qua pg_adapter pool. purpose_resolve là hàm VỎ thuần
    %s (KHÔNG phải fn LAB portable-SQL) nên KHÔNG qua PGConnAdapter/run_labpack_fn — mount trực
    tiếp giống calc/present (common_tools.py), khớp idiom conn-riêng của app/orch/verdict.py."""
    from app.mount.pg_adapter import acquire, release

    text = args.get("text")
    loan_type = args.get("loan_type")
    pg_conn = acquire()
    try:
        result = purpose_resolve(pg_conn, text, loan_type)
        pg_conn.commit()  # read-only — commit sạch transaction (tránh idle-in-tx, khớp run_labpack_fn)
    except Exception as e:  # noqa: BLE001 — agent KHÔNG BAO GIỜ thấy traceback
        pg_conn.rollback()
        result = {
            "code": "tool_error",
            "message": str(e)[:200],
            "hint": "Lỗi nội bộ purpose_resolve — thử lại 1 lần; lặp thì báo main.",
            "retryable": True,
        }
    finally:
        release(pg_conn)
    return _text(result)
