"""[BACKEND] T29-4 — `wiki_search` mặc định CHỈ trả văn bản còn hiệu lực.

Lỗ (architect quét 4 tầng retrieval): `wiki_search` không lọc `status` — trang
expired/replaced/amended ra **lẫn** kết quả thường, chỉ đính kèm field `status` để MODEL tự loại.
Tức cơ chế là **LỜI DẶN, không phải máy chặn**: một lần model bỏ sót là trích bản chết làm căn cứ,
trong khi deck đang nói *"hệ biết văn bản nào hết hiệu lực"*.

`active` là nghĩa "còn hiệu lực" ĐÃ dùng sẵn trong chính file LAB (`wiki_lookup` cảnh báo khi
`status != 'active'`; `wiki_related_docs` xếp `status != 'active'` vào `dead`) — không phát minh
nghĩa mới. Dữ liệu thật trên `shb`: active 72 · replaced 6 · amended 3 · expired 1.
"""

from __future__ import annotations

import sqlite3

import pytest
from roles._retrieval.functions import wiki_lookup, wiki_search

_DDL = """
CREATE TABLE wiki_pages (id TEXT PRIMARY KEY, title TEXT, topic TEXT, tags TEXT, body TEXT,
  role TEXT, status TEXT, so_hieu TEXT, dieu TEXT, cite_as TEXT, effective_from TEXT);
CREATE TABLE wiki_links (from_page TEXT, to_page TEXT);
"""
_ROWS = [
    (
        "tt39-d7",
        "TT39 Điều 7 — Điều kiện vay vốn",
        "vay",
        "vay",
        "điều kiện vay vốn hiện hành",
        "legal",
        "active",
        "39/2016",
        "7",
        "TT39/2016 Đ.7",
        "2016",
    ),
    (
        "uu-dai-tet",
        "Gói ưu đãi Tết 6.8% — ĐÃ HẾT HIỆU LỰC",
        "vay",
        "vay",
        "điều kiện vay vốn tết",
        "legal",
        "expired",
        None,
        None,
        None,
        "2024",
    ),
    (
        "tt11-d10",
        "TT11 Điều 10 — Phân loại nợ",
        "vay",
        "vay",
        "điều kiện vay vốn phân loại",
        "legal",
        "replaced",
        "11/2021",
        "10",
        "TT11/2021 Đ.10",
        "2021",
    ),
    (
        "tt39-d8",
        "TT39 Điều 8 — Nhu cầu vốn không được cho vay",
        "vay",
        "vay",
        "điều kiện vay vốn cấm",
        "legal",
        "amended",
        "39/2016",
        "8",
        "TT39/2016 Đ.8",
        "2016",
    ),
]


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(_DDL)
    c.executemany("INSERT INTO wiki_pages VALUES (?,?,?,?,?,?,?,?,?,?,?)", _ROWS)
    c.commit()
    yield c
    c.close()


def test_default_search_returns_only_pages_in_force(conn):
    """**Ca trung tâm**: mặc định KHÔNG trả expired/replaced/amended."""
    out = wiki_search(conn, "điều kiện vay vốn", limit=20)
    ids = {r["page"] for r in out["results"]}
    assert ids == {"tt39-d7"}, f"bản chết lọt vào kết quả mặc định: {ids}"
    assert all(r["status"] == "active" for r in out["results"])


def test_include_inactive_returns_everything(conn):
    out = wiki_search(conn, "điều kiện vay vốn", limit=20, include_inactive=True)
    ids = {r["page"] for r in out["results"]}
    assert ids == {"tt39-d7", "uu-dai-tet", "tt11-d10", "tt39-d8"}
    assert out["filtered_inactive"] == 0, "include_inactive=True mà vẫn báo đã lọc"


def test_filtering_is_announced_not_silent(conn):
    """**Ranh giới giữa LỌC và GIẤU.** Lọc xong phải NÓI đã lọc bao nhiêu + cách xem. Im lặng thì
    người đọc không phân biệt được "không có văn bản nào" với "có nhưng đã hết hiệu lực" — hai kết
    luận nghiệp vụ khác hẳn nhau."""
    out = wiki_search(conn, "điều kiện vay vốn", limit=20)
    assert out["filtered_inactive"] == 3, f"đếm sai số trang bị lọc: {out.get('filtered_inactive')}"
    assert "include_inactive" in (out.get("hint") or ""), "không chỉ cách xem bản đã lọc"


def test_all_matches_dead_says_so_instead_of_pretending_nothing_exists(conn):
    """Ca nguy nhất: MỌI trang khớp đều hết hiệu lực. Trả "không tìm thấy" trơn là **nói sai** —
    có văn bản, chỉ là đã chết. Phải nói rõ để người còn quyết định tra lịch sử."""
    out = wiki_search(conn, "phân loại nợ", limit=20)
    assert out["found"] is False
    assert out["filtered_inactive"] >= 1
    hint = out.get("hint") or ""
    assert "hết hiệu lực" in hint and "include_inactive" in hint, f"hint không nói có bản chết: {hint!r}"


def test_dead_pages_do_not_steal_result_slots(conn):
    """**Hồi quy — bản đầu của chính task này SAI ở đây.** Lọc SAU khi đã `LIMIT` thì bản chết
    chiếm slot rồi bị vứt: đo trên `shb` thật, q='lãi suất' có 6 trang còn hiệu lực mà `limit=5`
    chỉ trả 4 — trang sống thứ 5 KHÔNG đường nào với tới. Lọc phải nằm trong SQL để `limit` đếm
    trang-còn-hiệu-lực."""
    for i in range(4):  # 4 bản chết đứng trước 2 bản sống trong thứ tự chèn
        conn.execute(
            "INSERT INTO wiki_pages VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (f"dead-{i}", f"Bản chết {i}", "ls", "ls", "khoá hồi quy", "legal", "expired",
             None, None, None, "2020"),
        )
    for i in range(2):
        conn.execute(
            "INSERT INTO wiki_pages VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (f"alive-{i}", f"Bản sống {i}", "ls", "ls", "khoá hồi quy", "legal", "active",
             None, None, None, "2024"),
        )
    conn.commit()
    out = wiki_search(conn, "khoá hồi quy", limit=2)
    assert len(out["results"]) == 2, f"bản chết chiếm slot, chỉ còn {len(out['results'])} kết quả"
    assert {r["page"] for r in out["results"]} == {"alive-0", "alive-1"}


def test_filtered_count_covers_whole_match_set_not_just_the_page(conn):
    """**Hồi quy #2 — mẫu số.** Bản đầu đếm "bị loại khỏi mấy dòng thô đầu", nên trên `shb` thật
    q='tín dụng' báo `filtered_inactive: 0` trong khi có 4 trang chết khớp: con số nói *"không lọc
    gì"* đúng lúc đang lọc. Đếm phải trên TOÀN tập khớp, độc lập với `limit`."""
    for i in range(3):
        conn.execute(
            "INSERT INTO wiki_pages VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (f"d{i}", f"Chết {i}", "m", "m", "mẫu số", "legal", "replaced", None, None, None, "2020"),
        )
    conn.execute(
        "INSERT INTO wiki_pages VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        ("a0", "Sống", "m", "m", "mẫu số", "legal", "active", None, None, None, "2024"),
    )
    conn.commit()
    out = wiki_search(conn, "mẫu số", limit=1)
    assert len(out["results"]) == 1
    assert out["filtered_inactive"] == 3, (
        f"đếm theo trang kết quả chứ không theo tập khớp: {out['filtered_inactive']} (phải 3)"
    )


def test_null_status_is_treated_as_not_in_force(conn):
    """`status IS NULL` = không chứng minh được còn hiệu lực → xử như bản chết (fail về phía
    KHÔNG trích), và vẫn được ĐẾM vào `filtered_inactive` — không rơi vào khe giữa hai câu SQL."""
    conn.execute(
        "INSERT INTO wiki_pages VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        ("no-status", "Trang không rõ hiệu lực", "n", "n", "khuyết trạng thái", "legal", None,
         None, None, None, "2024"),
    )
    conn.commit()
    out = wiki_search(conn, "khuyết trạng thái", limit=20)
    assert out["results"] == []
    assert out["filtered_inactive"] == 1, "trang status NULL lọt khe: bị loại mà không được đếm"


def test_lookup_by_id_still_returns_dead_page_with_warning(conn):
    """`wiki_lookup` GIỮ NGUYÊN hành vi: tra ĐÍCH DANH id = chủ đích đọc bản chết → vẫn trả, kèm
    warning. Khoá lại để cú siết `wiki_search` không lan sang đây."""
    out = wiki_lookup(conn, "uu-dai-tet")
    assert out.get("found") is not False
    assert "warning" in out and "KHÔNG áp làm căn cứ" in out["warning"]


def test_role_filter_still_works_together_with_status_filter(conn):
    out = wiki_search(conn, "điều kiện vay vốn", role="credit", limit=20)
    assert out["results"] == [], "lọc role hỏng sau khi thêm lọc status"
