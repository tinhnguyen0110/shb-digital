"""cust_* — tra cứu khách/DN (cast-chung). Thuần dict-in/out, không import SDK/MCP.
Envelope chuẩn cả server: search → {items,count,total,truncated,hint,asOf} · get → {found,item,asOf}.
Server-tính-hết: mọi tổng (debt/monthly) server cộng — agent không tự cộng.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

MAX_LIMIT = 20


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _rows(c: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict]:
    return [dict(r) for r in c.execute(sql, args).fetchall()]


def _one(c: sqlite3.Connection, sql: str, args: tuple) -> dict | None:
    r = c.execute(sql, args).fetchone()
    return dict(r) if r else None


# eval 23/8 (2) — SPEC §15 "TÊN cho model, ID cho code" áp cho THỰC THỂ (chưa chỉ role/enum):
# tài sản không có tên riêng — dịch type sang tiếng Việt làm nhãn người-đọc-được thay id trần.
_COLLATERAL_TYPE_VN = {"house": "Nhà", "land": "Đất", "car": "Ô tô"}


# eval 23/8 K10 (FIX ưu tiên): credit_assess đã phân biệt khai/xác minh — cust_get TRƯỚC ĐÓ vẫn
# trả monthly_income TRẦN, không nhãn. Agent đọc số đó rồi NÓI VỚI KHÁCH "đã cập nhật thu nhập"
# — không có gì được cập nhật, cust_get READ-ONLY. Hai tool phải nói CÙNG NGÔN NGỮ (declared vs
# verified) — agent tin cái nó gặp TRƯỚC, không phân biệt tool nào "đáng tin hơn". Logic khớp
# credit_assess (duplicate có chủ đích — customers.py và credit.py là 2 file LAB riêng, quy ước
# sẵn có: _now/_rows/_one cũng lặp per-file, không module dùng-chung).
def _employment_verification_status(conn: sqlite3.Connection, owner_id: str) -> dict[str, Any]:
    emp = _one(conn, "SELECT verified_income_vnd, status, verified_at FROM employment_records"
                    " WHERE owner_id=?", (owner_id,))
    if not emp:
        return {"verifiedIncomeVnd": None, "verifiedOk": False,
                "reason": "chưa có bản ghi xác minh việc làm (employment_records rỗng)"}
    max_age_row = _one(conn, "SELECT value FROM assumptions WHERE key=?",
                       ("employment_verification_max_age_months",))
    try:
        max_age_months = float(max_age_row["value"]) if max_age_row else 12
    except (TypeError, ValueError):
        max_age_months = 12
    stale, age_months = True, None
    if emp.get("verified_at"):
        try:
            v = datetime.strptime(str(emp["verified_at"])[:10], "%Y-%m-%d")
            now = datetime.now(timezone.utc)
            age_months = (now.year - v.year) * 12 + (now.month - v.month)
            stale = age_months > max_age_months
        except ValueError:
            stale = True
    verified_income = float(emp["verified_income_vnd"] or 0)
    if emp.get("status") == "active" and not stale:
        return {"verifiedIncomeVnd": verified_income, "verifiedOk": True, "reason": None}
    reason = (
        f"xác nhận việc làm KHÔNG còn hiệu lực (status={emp.get('status')})"
        if emp.get("status") != "active"
        else "chưa có ngày xác minh (verified_at rỗng) — không xác định được còn hiệu lực"
        if age_months is None
        else f"xác minh đã {age_months} tháng, quá hạn {max_age_months:g} tháng"
    )
    return {"verifiedIncomeVnd": verified_income, "verifiedOk": False, "reason": reason}


def cust_search(conn: sqlite3.Connection, q: str, limit: int = 5) -> dict[str, Any]:
    q = (q or "").strip()
    if not q:
        return {"code": "bad_param", "message": "q rỗng", "hint": "truyền tên khách hoặc tên DN, vd q='Văn A'",
                "retryable": True}
    limit = min(int(limit or 5), MAX_LIMIT)
    like = f"%{q}%"
    custs = _rows(conn, "SELECT id, full_name, occupation, monthly_income, region FROM customers "
                        "WHERE full_name LIKE ?", (like,))
    bizs = _rows(conn, "SELECT id, name, sector, annual_revenue FROM businesses WHERE name LIKE ?", (like,))
    # eval 23/8 (1): TÊN dẫn đầu, id lùi xuống — id vẫn còn nguyên cho code/trace dùng.
    items = ([{"name": r["full_name"], "kind": "customer", "id": r["id"], "occupation": r["occupation"],
               "monthlyIncomeVnd": r["monthly_income"], "region": r["region"]} for r in custs]
             + [{"name": r["name"], "kind": "business", "id": r["id"], "sector": r["sector"],
                 "annualRevenueVnd": r["annual_revenue"]} for r in bizs])
    total = len(items)
    truncated = total > limit
    out = {"items": items[:limit], "count": min(total, limit), "total": total,
           "truncated": truncated, "asOf": _now()}
    if total == 0:
        out["hint"] = f"Không khớp '{q}'. Thử từ khoá ngắn hơn (chỉ họ hoặc tên) trước khi kết luận không có."
    elif total > 1:
        out["hint"] = f"{total} kết quả trùng/gần tên — HỎI người dùng chọn đúng ai, KHÔNG tự chọn. Chi tiết: cust_get(id)."
    else:
        out["hint"] = "Đúng 1 kết quả. Hồ sơ đầy đủ + khoản vay: cust_get(id)."
    return out


def cust_get(conn: sqlite3.Connection, id: str) -> dict[str, Any]:
    # eval 23/8 (1): full_name/name DẪN ĐẦU cột SELECT — id lùi xuống ngay trong 'profile'
    # (id vẫn còn nguyên, chỉ đổi thứ nổi bật đầu tiên model đọc được).
    ent = _rows(conn, "SELECT full_name, id, age, occupation, monthly_income, region, id_number,"
                      " address, segment FROM customers WHERE id=?", (id,))
    kind = "customer"
    if not ent:
        ent = _rows(conn, "SELECT name, id, sector, annual_revenue, equity, years_operating,"
                          " tax_code, address FROM businesses WHERE id=?", (id,))
        kind = "business"
    if not ent:
        return {"found": False, "hint": f"Không có id '{id}'. Lấy id đúng bằng cust_search(q=<tên>).", "asOf": _now()}
    loans = _rows(conn, "SELECT loan_id, principal, outstanding, monthly_payment, status "
                        "FROM loans WHERE owner_id=?", (id,))
    active = [l for l in loans if l.get("status") == "active"]
    # ÁN-2 (epoch-0): trả kèm tài sản — trò cần collateral_id để credit_assess tính LTV
    # eval 23/8 (1): typeLabel (tiếng Việt) dẫn đầu mỗi tài sản — id/type gốc vẫn giữ nguyên sau.
    collaterals = [{"typeLabel": _COLLATERAL_TYPE_VN.get(r["type"], r["type"]), **r}
                   for r in _rows(conn, "SELECT id, type, appraised_value, docs_status "
                                       "FROM collaterals WHERE owner_id=?", (id,))]
    # eval 23/8 K10: cust_get nói CÙNG NGÔN NGỮ khai/xác minh với credit_assess — xem
    # _employment_verification_status ở trên. Chỉ áp khách CÁ NHÂN (DN không có employment_records).
    income_status = _employment_verification_status(conn, id) if kind == "customer" else None
    declared_income = ent[0].get("monthly_income") if kind == "customer" else \
        ((ent[0].get("annual_revenue") or 0) / 12.0 if ent[0].get("annual_revenue") is not None else None)
    item = {"kind": kind, "name": ent[0].get("full_name") or ent[0].get("name"), "profile": ent[0],
            "declaredIncomeVnd": declared_income,
            "verifiedIncomeVnd": income_status["verifiedIncomeVnd"] if income_status else None,
            "incomeVerified": bool(income_status and income_status["verifiedOk"]),
            "loans": loans,
            "debtTotalOutstandingVnd": sum(l["outstanding"] or 0 for l in active),
            "monthlyPaymentTotalVnd": sum(l["monthly_payment"] or 0 for l in active),
            "activeLoans": len(active),
            "collaterals": collaterals}
    return {"found": True, "item": item, "asOf": _now(),
            "hint": ("Totals do server tính từ khoản active — dùng thẳng, không tự cộng. "
                     "Vay THẾ CHẤP: lấy collateral id từ 'collaterals' ở đây truyền vào credit_assess "
                     "để server tính LTV. Muốn DSCR/khả-năng-trả (kể cả không vay thêm) → "
                     "credit_assess(owner_id, loan_amount_vnd=0). "
                     "declaredIncomeVnd là số KHÁCH TỰ KHAI (customers.monthly_income) — KHÔNG phải "
                     "đã xác minh; incomeVerified=false nghĩa CHƯA xác minh (xem lý do trong "
                     "verifiedIncomeVnd/employment_records). cust_get READ-ONLY — KHÔNG ghi/cập nhật "
                     "gì cả. Khách báo số khai sai/muốn đổi → KHÔNG được nói 'đã cập nhật'/'đã ghi "
                     "nhận thay đổi' (cust_get không làm việc đó); nói đúng sự thật là số đang chờ "
                     "xác minh, và việc xác minh/ghi nhận lại là của Legal (legal_verify_employment).")}
