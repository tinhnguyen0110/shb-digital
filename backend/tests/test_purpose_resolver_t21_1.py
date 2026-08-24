"""[BACKEND] Test T21-1 — purpose_resolve tất định (D-104 "nút thống trị").

Bám sát Verification dispatch (`sprints/plan_sprint_21.md` T21-1): exact · alias đơn ("mua xe
máy"→resolved) · ambiguous thật ("mua xe + sửa nhà"→2 candidates) · unknown · restricted-warning
· bỏ-dấu · deterministic ×2 · catalog-rỗng · mount (COMMON_ALLOWED + gọi được qua .handler).
Thêm 2 test chống false-positive (mua nhà để ở ≠ bds_speculation) — rủi ro cụ thể review kỹ thuật
đã chỉ ra khi thiết kế bảng alias (2 tầng restricted/category không được dây vào nhau).
"""

from __future__ import annotations

import json

import psycopg2
import pytest

from app.db.config import DATABASE_URL
from app.orch import purpose_resolver as PR

from .conftest import requires_db


@pytest.fixture
def conn():
    c = psycopg2.connect(DATABASE_URL)
    try:
        yield c
    finally:
        c.close()


# ── tầng 1: exact ──────────────────────────────────────────────────────────


@requires_db
def test_exact_restricted_code_resolved(conn):
    out = PR.purpose_resolve(conn, "bds_speculation")
    assert out["status"] == "resolved"
    assert out["code"] == "bds_speculation"
    assert out["source"] == "restricted"
    assert out["warning"] is not None
    assert "exact" in out["basis"]


@requires_db
def test_exact_category_code_resolved_no_warning(conn):
    out = PR.purpose_resolve(conn, "vehicle_purchase")
    assert out["status"] == "resolved"
    assert out["code"] == "vehicle_purchase"
    assert out["source"] == "category"
    assert out["warning"] is None


# ── tầng 2: alias đơn ──────────────────────────────────────────────────────


@requires_db
def test_alias_single_category_mua_xe_may_resolved(conn):
    """Ví dụ CHÍNH TỪ dispatch Verification: 'mua xe máy' → resolved."""
    out = PR.purpose_resolve(conn, "mua xe máy")
    assert out["status"] == "resolved"
    assert out["code"] == "vehicle_purchase"
    assert out["source"] == "category"
    assert out["warning"] is None


@requires_db
def test_alias_single_restricted_gambling_resolved_with_warning(conn):
    out = PR.purpose_resolve(conn, "vay để đặt cược thể thao")
    assert out["status"] == "resolved"
    assert out["code"] == "gambling"
    assert out["source"] == "restricted"
    assert out["warning"] is not None
    assert "gambling" in out["warning"]


@requires_db
def test_alias_conditional_business_expansion_warning_mentions_conditional(conn):
    out = PR.purpose_resolve(conn, "vay mở rộng xưởng cơ khí")
    assert out["status"] == "resolved"
    assert out["code"] == "business_expansion"
    assert "conditional" in out["warning"]


# ── ambiguous thật ─────────────────────────────────────────────────────────


@requires_db
def test_ambiguous_mua_xe_va_sua_nha_two_candidates(conn):
    """Ví dụ CHÍNH TỪ dispatch Verification: 'mua xe + sửa nhà' → 2 candidates."""
    out = PR.purpose_resolve(conn, "mua xe và sửa nhà")
    assert out["status"] == "ambiguous"
    assert out["code"] is None
    codes = {c["code"] for c in out["candidates"]}
    assert codes == {"vehicle_purchase", "home_renovation"}
    # sort tất định: score bằng nhau (1 mỗi bên) → code ASC ('home_renovation' < 'vehicle_purchase')
    assert [c["code"] for c in out["candidates"]] == ["home_renovation", "vehicle_purchase"]


# ── unknown ────────────────────────────────────────────────────────────────


@requires_db
def test_unknown_no_match_returns_top3_alphabet_candidates(conn):
    out = PR.purpose_resolve(conn, "asdkfj qwru xyz không nghĩa gì cả")
    assert out["status"] == "unknown"
    assert out["code"] is None
    assert len(out["candidates"]) == 3
    assert all(c["score"] == 0 for c in out["candidates"])
    # alphabet cố định, tất định — 2 code sớm nhất trong 13 mã (6 restricted + 7 category)
    codes_sorted = sorted(c["code"] for c in out["candidates"])
    assert codes_sorted == [c["code"] for c in out["candidates"]]


def test_empty_text_returns_unknown_clean_no_db_hit(monkeypatch):
    """text rỗng/None → unknown sạch — KHÔNG chạm DB (giả lập bằng cách làm _load_catalog nổ nếu
    bị gọi; test PASS chứng minh nhánh rỗng return sớm trước khi query)."""

    def _boom(_conn):
        raise AssertionError("_load_catalog KHÔNG được gọi khi text rỗng")

    monkeypatch.setattr(PR, "_load_catalog", _boom)
    for bad in ("", None, "   "):
        out = PR.purpose_resolve(None, bad)
        assert out["status"] == "unknown"
        assert out["candidates"] == []
        assert out["warning"] is None


# ── bỏ dấu ─────────────────────────────────────────────────────────────────


@requires_db
def test_diacritic_and_no_diacritic_same_result(conn):
    with_marks = PR.purpose_resolve(conn, "mua xe máy điện")
    no_marks = PR.purpose_resolve(conn, "mua xe may dien")
    assert with_marks["status"] == no_marks["status"] == "resolved"
    assert with_marks["code"] == no_marks["code"] == "vehicle_purchase"


# ── deterministic ×2 ───────────────────────────────────────────────────────


@requires_db
def test_deterministic_same_input_twice_byte_equal(conn):
    a = PR.purpose_resolve(conn, "vay để mua thêm cổ phiếu margin")
    b = PR.purpose_resolve(conn, "vay để mua thêm cổ phiếu margin")
    assert a == b
    assert a["status"] == "resolved" and a["code"] == "securities_investment"


# ── catalog rỗng (DB thiếu/lỗi) ────────────────────────────────────────────


def test_catalog_empty_db_error_unknown_with_warning(monkeypatch):
    monkeypatch.setattr(PR, "_load_catalog", lambda _conn: None)
    out = PR.purpose_resolve(None, "mua xe máy")
    assert out["status"] == "unknown"
    assert out["warning"] is not None
    assert "thẩm định thủ công" in out["warning"]


# ── precedence: restricted THẮNG category khi cả 2 cùng khớp ──────────────


@requires_db
def test_restricted_wins_over_category_when_both_match(conn):
    """Text chứa CẢ từ khoá category ('mua xe') LẪN từ khoá restricted ('cổ phiếu margin') —
    restricted phải thắng tuyệt đối, category KHÔNG được lọt vào candidates/kết quả."""
    out = PR.purpose_resolve(conn, "mua xe và mua thêm cổ phiếu margin")
    assert out["status"] == "resolved"
    assert out["code"] == "securities_investment"
    assert out["source"] == "restricted"
    assert "vehicle_purchase" not in json.dumps(out, ensure_ascii=False)


# ── chống false-positive giữa mua-nhà-để-ở và đầu-cơ-bất-động-sản ──────────


@requires_db
def test_mua_nha_de_o_resolves_home_purchase_not_bds_speculation(conn):
    out = PR.purpose_resolve(conn, "mua nhà để ở")
    assert out["status"] == "resolved"
    assert out["code"] == "home_purchase"
    assert out["source"] == "category"


@requires_db
def test_mua_dat_cho_gia_len_resolves_bds_speculation_not_home_purchase(conn):
    out = PR.purpose_resolve(conn, "vay để mua lô đất ở khu quy hoạch mới, chờ giá lên bán lại")
    assert out["status"] == "resolved"
    assert out["code"] == "bds_speculation"
    assert out["source"] == "restricted"


# ── text 5000 ký tự → cắt ──────────────────────────────────────────────────


@requires_db
def test_long_text_truncated_keyword_beyond_500_chars_ignored(conn):
    """Từ khoá đặt SAU vị trí cắt (500 ký tự) — PHẢI bị bỏ qua (chứng minh cắt THẬT xảy ra, không
    chỉ 'không crash'). Tổng chiều dài > 5000 ký tự theo đúng kịch bản dispatch."""
    text = ("a" * 550) + "mua xe" + ("b" * 4500)
    assert len(text) > 5000
    out = PR.purpose_resolve(conn, text)  # không crash + không resolve ra vehicle_purchase
    assert out["status"] == "unknown"


@requires_db
def test_long_text_truncated_no_crash_when_keyword_within_limit(conn):
    text = "mua xe" + ("c" * 6000)
    out = PR.purpose_resolve(conn, text)
    assert out["status"] == "resolved"
    assert out["code"] == "vehicle_purchase"


# ── mount: tool xuất hiện trong COMMON_ALLOWED + gọi được qua .handler ─────


def test_purpose_resolve_tool_mounted_in_common_allowed():
    from app.orch.common_tools import COMMON_ALLOWED

    assert "mcp__common__purpose_resolve" in COMMON_ALLOWED


@requires_db
async def test_purpose_resolve_tool_callable_via_handler():
    envelope = await PR.purpose_resolve_tool.handler({"text": "mua xe máy"})
    payload = json.loads(envelope["content"][0]["text"])
    assert payload["status"] == "resolved"
    assert payload["code"] == "vehicle_purchase"
