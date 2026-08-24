"""product_* — sản phẩm gói vay. SERVER MATCH TRỌN điều kiện từng gói với hồ sơ THẬT trong DB
(income/CIC/segment/loại/khoảng tiền) — agent cấm tự phán hợp/không hợp, cấm chế lãi suất riêng.
Ranh: KHÔNG chấm khả-năng-trả (credit_assess) · KHÔNG pháp lý (legal_*) · lãi/phí theo catalog.
Signature product_suggest GIỮ NGUYÊN contract stub prod (drop-in thay).
"""
from __future__ import annotations

import math
import sqlite3
from datetime import datetime, timezone
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _rows(c: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict]:
    return [dict(r) for r in c.execute(sql, args).fetchall()]


def _one(c: sqlite3.Connection, sql: str, args: tuple) -> dict | None:
    r = c.execute(sql, args).fetchone()
    return dict(r) if r else None


def _lean(p: dict) -> dict:
    # eval 23/8 (1) — SPEC §15 "TÊN cho model, ID cho code": P0xx trần rò lời văn (16 lượt/20 ca)
    # — tên gói dẫn đầu, id vẫn giữ nguyên cho code/trace.
    return {"name": p["name"], "id": p["id"], "loanType": p["loan_type"],
            "rateAnnual": p["rate_annual"], "termMaxMonths": p["term_max_months"],
            "amountRangeVnd": [p["amount_min_vnd"], p["amount_max_vnd"]],
            "feePct": p["fee_pct"], "status": p["status"]}


def product_list(conn: sqlite3.Connection, loan_type: str | None = None,
                 segment: str | None = None) -> dict[str, Any]:
    """Catalog gói vay (lean, kèm cả gói hết hiệu lực — status rõ). Gợi ý THEO HỒ SƠ → product_suggest."""
    # ÁN-P-F3: strip đối xứng — rỗng-sau-strip = giá trị lạ, không âm thầm thành None
    loan_type = loan_type.strip() if isinstance(loan_type, str) else loan_type
    segment = segment.strip() if isinstance(segment, str) else segment
    if loan_type is not None and loan_type not in ("consumer", "secured", "business"):
        return {"code": "bad_enum", "message": f"loan_type '{loan_type}' không hợp lệ",
                "hint": "consumer | secured | business, hoặc bỏ trống lấy tất.", "retryable": False,
                "asOf": _now()}
    # ÁN-P-F2: segment lạ phải chết ở cửa — không im lặng trả tập segment-NULL
    if segment is not None and segment not in ("mass", "vip", "staff"):
        return {"code": "bad_enum", "message": f"segment '{segment}' không hợp lệ",
                "hint": "mass | vip | staff, hoặc bỏ trống lấy tất.", "retryable": False,
                "asOf": _now()}
    sql, args = "SELECT * FROM products", []
    conds = []
    if loan_type:
        conds.append("loan_type=?"); args.append(loan_type)
    if segment:
        conds.append("(segment IS NULL OR segment=?)"); args.append(segment)
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    ps = _rows(conn, sql + " ORDER BY loan_type, rate_annual, id", tuple(args))
    items = [_lean(p) for p in ps]
    n_exp = sum(1 for p in ps if p["status"] == "expired")
    return {"items": items, "count": len(items), "total": len(items), "truncated": False,
            "asOf": _now(),
            "hint": ("Lãi/phí/điều kiện CHỈ theo catalog — không cam kết mức riêng. "
                     + (f"{n_exp} gói status=expired: HẾT HIỆU LỰC, không chào khách. " if n_exp else "")
                     + "Khách cụ thể hợp gói nào → product_suggest(owner_id, ...) để server match hồ sơ.")}


def product_suggest(conn: sqlite3.Connection, owner_id: str, loan_amount_vnd: float = 0,
                    loan_type: str | None = None) -> dict[str, Any]:
    """Server match hồ sơ THẬT với TỪNG gói active: loại · khoảng tiền · income_min · CIC · segment
    → eligible/ineligible + reasons + recommended (rate thấp nhất). KHÔNG chấm khả-năng-trả."""
    loan_amount_vnd = float(loan_amount_vnd or 0)
    # ÁN-P-F1: inf/nan parse được ở float() nhưng vỡ JSON-encode → 500 trần. Chặn ở cửa.
    if not math.isfinite(loan_amount_vnd) or loan_amount_vnd < 0:
        return {"code": "invalid_param", "message": f"loan_amount_vnd={loan_amount_vnd} phải là số hữu hạn ≥0",
                "hint": "0 = tư vấn tổng quát theo hồ sơ (bỏ lọc số tiền).", "retryable": False,
                "asOf": _now()}
    if loan_type is not None and loan_type not in ("consumer", "secured", "business"):
        return {"code": "bad_enum", "message": f"loan_type '{loan_type}' không hợp lệ",
                "hint": "consumer | secured | business, hoặc bỏ trống theo loại khách.",
                "retryable": False, "asOf": _now()}

    cu = _one(conn, "SELECT id, full_name AS name, monthly_income AS income, segment FROM customers WHERE id=?",
              (owner_id,))
    kind = "customer"
    if not cu:
        b = _one(conn, "SELECT id, name, annual_revenue FROM businesses WHERE id=?", (owner_id,))
        if b:
            kind = "business"
            cu = {"id": b["id"], "name": b["name"], "income": (b["annual_revenue"] or 0) / 12.0,
                  "segment": None}
    if not cu:
        return {"found": False, "asOf": _now(),
                "hint": f"Không có owner '{owner_id}'. Lấy id: cust_search(q=...)."}

    income = float(cu["income"] or 0)
    seg = cu.get("segment")
    cic = _one(conn, "SELECT cic_group FROM cic_records WHERE owner_id=?", (owner_id,))
    cic_group = cic["cic_group"] if cic else None

    allowed_types = {"business"} if kind == "business" else {"consumer", "secured"}
    if loan_type:
        allowed_types &= {loan_type}
        if not allowed_types:
            return {"code": "invalid_param",
                    "message": f"loan_type '{loan_type}' không áp cho {kind} ({owner_id})",
                    "hint": "Khách cá nhân: consumer/secured · DN: business.", "retryable": False,
                    "asOf": _now()}

    eligible, inelig = [], []
    for p in _rows(conn, "SELECT * FROM products WHERE status='active' ORDER BY rate_annual, id"):
        if p["loan_type"] not in allowed_types:
            continue
        reasons = []
        if loan_amount_vnd > 0:
            if loan_amount_vnd < p["amount_min_vnd"]:
                reasons.append(f"số tiền dưới sàn gói ({p['amount_min_vnd']:,.0f})")
            elif loan_amount_vnd > p["amount_max_vnd"]:
                reasons.append(f"số tiền vượt trần gói ({p['amount_max_vnd']:,.0f})")
        if p["income_min_vnd"] and income < p["income_min_vnd"]:
            reasons.append(f"thu nhập {income:,.0f} < điều kiện {p['income_min_vnd']:,.0f}")
        if p["cic_max_group"] is not None:
            if cic_group is None:
                reasons.append(f"chưa có bản ghi CIC (gói đòi nhóm ≤{p['cic_max_group']})")
            elif cic_group > p["cic_max_group"]:
                reasons.append(f"CIC nhóm {cic_group} > điều kiện ≤{p['cic_max_group']}")
        if p["segment"] and p["segment"] != seg:
            reasons.append(f"gói dành riêng segment '{p['segment']}' (khách: '{seg or 'chưa phân hạng'}')")
        matched = {"loaiVay": p["loan_type"],
                   **({"khoangTien": "khớp"} if loan_amount_vnd > 0 and not any("số tiền" in r for r in reasons) else {}),
                   **({"thuNhap": "đạt"} if p["income_min_vnd"] and income >= p["income_min_vnd"] else {}),
                   **({"cic": f"nhóm {cic_group} đạt"} if p["cic_max_group"] is not None and cic_group is not None and cic_group <= p["cic_max_group"] else {})}
        (eligible if not reasons else inelig).append(
            {**_lean(p), **({"matchedConditions": matched} if not reasons else {"reasons": reasons})})

    recommended = None
    if eligible:
        recommended = {"name": eligible[0]["name"], "id": eligible[0]["id"],
                       "basis": "rate_annual thấp nhất trong các gói đủ điều kiện "
                                "(assumptions.recommend_by=rate_annual_asc)"}
    return {
        "found": True, "asOf": _now(),
        "item": {"ownerName": cu["name"], "ownerId": owner_id, "kind": kind,
                 "eligibleOptions": eligible, "ineligible": inelig, "recommended": recommended,
                 "inputsUsed": {"monthlyIncomeVnd": income, "cicGroup": cic_group, "segment": seg,
                                "loanAmountVnd": loan_amount_vnd or None,
                                "loanTypesConsidered": sorted(allowed_types)},
                 "computedBy": "server"},
        "hint": (("KHÔNG gói nào nhận hồ sơ/số tiền này — nói thẳng, gợi ý đổi số tiền/loại vay "
                  "trong khoảng catalog, CẤM tự chế gói/lãi riêng. " if not eligible else
                  "recommended = rate thấp nhất trong eligible — trích nguyên văn kèm lý do. ")
                 + "Đây là HỢP GÓI, không phải duyệt vay: khả-năng-trả → credit_assess; "
                   "pháp lý → legal_*."),
    }
