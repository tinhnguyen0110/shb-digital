"""[BACKEND] NIT 1 (architect review 23/8) — wiki_search/wiki_lookup KHÔNG được raise KeyError
khi DB chưa chạy migration `36bcb40843a4` (cột `cite_as`).

Bằng chứng: `_cite()` dùng `p.get("cite_as")` (degrade êm) nhưng `wiki_search` dòng ~111 dùng
`h["cite_as"]` cứng — bất đối xứng: máy dev/snapshot/`shb_test` khác CHƯA migrate → KeyError,
tool CHẾT thay vì degrade. Sửa: `.get()` khắp nơi (LAB `retrieval.py` + vỏ
`roles/_retrieval/functions.py`, đồng bộ byte-identical spirit — không có test khoá tự động
nhưng theo D-58).

Test dùng sqlite3 THUẦN in-memory (KHÔNG cần Postgres/`@requires_db`) — mô phỏng đúng schema
CŨ (11 cột gốc, trước NHIỆM VỤ 3 lẫn trước migration cite_as) để tái hiện chính xác lỗ hổng."""

from __future__ import annotations

import sqlite3

from roles._retrieval.functions import wiki_lookup, wiki_search


def _conn_without_cite_as() -> sqlite3.Connection:
    """DB mô phỏng CHƯA chạy migration 36bcb40843a4 — wiki_pages KHÔNG có cột cite_as."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE wiki_pages(
             id TEXT PRIMARY KEY, role TEXT NOT NULL, title TEXT NOT NULL, topic TEXT, tags TEXT,
             legal_basis TEXT, effective_from TEXT, effective_to TEXT, status TEXT DEFAULT 'active',
             body TEXT NOT NULL, source_file TEXT, so_hieu TEXT, dieu TEXT, amended_by TEXT,
             source_url TEXT, crawled_at TEXT
           )"""
    )  # KHÔNG có cột cite_as
    conn.execute(
        "INSERT INTO wiki_pages (id, role, title, topic, tags, status, body, so_hieu, dieu) "
        "VALUES ('test-dieu-08', 'legal', 'Test Điều 8', 'nhu_cau_von_cam', 'test', 'active', "
        "'nội dung test — nhu cầu vốn không được cho vay', '39/2016/TT-NHNN', 'Điều 8')"
    )
    conn.execute("CREATE TABLE wiki_links(from_page TEXT NOT NULL, to_page TEXT NOT NULL)")
    conn.commit()
    return conn


def test_wiki_search_degrades_without_cite_as_column():
    """Schema KHÔNG có cite_as → wiki_search vẫn trả kết quả bình thường, KHÔNG raise KeyError."""
    conn = _conn_without_cite_as()
    out = wiki_search(conn, "nhu cầu vốn")
    assert out["found"] is True
    assert len(out["results"]) == 1
    assert out["results"][0]["cite_as"] is None  # degrade êm, không có field thì None


def test_wiki_lookup_degrades_without_cite_as_column():
    """Schema KHÔNG có cite_as → wiki_lookup vẫn trả citation bình thường, KHÔNG raise KeyError."""
    conn = _conn_without_cite_as()
    out = wiki_lookup(conn, "test-dieu-08")
    assert out["found"] is True
    assert out["citation"]["cite_as"] is None
    assert out["citation"]["anchor"] == {"so_hieu": "39/2016/TT-NHNN", "dieu": "Điều 8"}
