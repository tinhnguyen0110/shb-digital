"""[BACKEND] D-87 mount-time tool hints (adapt fulfill-app/backend-v3, HẸP: ops_my_applications +
cust_get). mount_role() gom hint của tool THỰC SỰ được mount (mod.MOUNT_HINTS, khớp REGISTRY) rồi
append vào skill — bịt drift skill↔tool: SKILL.md không còn phải nói 'dùng tool X' cho role không
chắc có tool X (tool KHÔNG mount thì hướng dẫn KHÔNG xuất hiện — model không đi tìm tool ma)."""

from __future__ import annotations

from app.mount.mount_role import mount_role


def test_operations_skill_has_ops_my_applications_hint():
    skill, _server, allowed = mount_role("operations")
    assert any(a.endswith("__ops_my_applications") for a in allowed)
    assert "LƯU Ý TOOL ops_my_applications" in skill


def test_credit_skill_has_cust_get_hint():
    skill, _server, allowed = mount_role("credit")
    assert any(a.endswith("__cust_get") for a in allowed)
    assert "LƯU Ý TOOL cust_get" in skill


def test_hint_absent_when_tool_not_mounted_legal_and_products():
    """legal/products KHÔNG mount cust_get/ops_my_applications → hint tương ứng KHÔNG lộ vào skill
    role đó — drift-proof: SKILL role X không được nhắc tool chỉ role Y có."""
    legal_skill, _server, legal_allowed = mount_role("legal")
    assert not any(a.endswith("__cust_get") for a in legal_allowed)
    assert not any(a.endswith("__ops_my_applications") for a in legal_allowed)
    assert "LƯU Ý TOOL cust_get" not in legal_skill
    assert "LƯU Ý TOOL ops_my_applications" not in legal_skill

    products_skill, _server, products_allowed = mount_role("products")
    assert not any(a.endswith("__ops_my_applications") for a in products_allowed)
    assert not any(a.endswith("__cust_get") for a in products_allowed)
    assert "LƯU Ý TOOL ops_my_applications" not in products_skill
    assert "LƯU Ý TOOL cust_get" not in products_skill


def test_two_roles_get_different_hint_strings():
    """Dispatch bắt buộc: mount 2 role khác nhau → chuỗi hướng dẫn khác nhau (không phải cùng 1
    block dán chung cho mọi role)."""
    credit_skill, _server, _allowed = mount_role("credit")
    ops_skill, _server2, _allowed2 = mount_role("operations")
    assert credit_skill != ops_skill
    assert "LƯU Ý TOOL cust_get" in credit_skill
    assert "LƯU Ý TOOL cust_get" not in ops_skill
    assert "LƯU Ý TOOL ops_my_applications" in ops_skill
    assert "LƯU Ý TOOL ops_my_applications" not in credit_skill


def test_mount_role_still_starts_with_skill_header_after_hint_append():
    """Hint append ở CUỐI skill (sau present.md nếu có) — không phá cấu trúc đầu file (test cũ
    test_mount_credit.py neo vào 'skill.startswith(\"# SKILL\")')."""
    skill, _server, _allowed = mount_role("operations")
    assert skill.startswith("# SKILL")
