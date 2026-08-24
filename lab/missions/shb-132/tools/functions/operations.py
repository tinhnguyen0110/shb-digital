"""ops_* — vận hành hồ sơ vay: trạng thái pipeline, lộ trình thủ tục, GIẢI NGÂN (write + gate).
SERVER GÁC CỔNG TRỌN: điều kiện giải ngân (assumptions.disburse_requires) do server verify —
agent không bao giờ tự phán "đủ điều kiện", không lách cổng, không giải ngân bằng lời.
Chống double-disburse bằng SỔ disbursements (không tin status của applications).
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


def _owner_name(c: sqlite3.Connection, owner_id: str) -> str:
    r = _one(c, "SELECT full_name AS n FROM customers WHERE id=?", (owner_id,)) or \
        _one(c, "SELECT name AS n FROM businesses WHERE id=?", (owner_id,))
    return r["n"] if r else owner_id


# eval 23/8 (1) — SPEC §15 "TÊN cho model, ID cho code": P0xx/COL9xx trần rò ra lời văn agent
# (đo 16 + 8 lượt/20 ca). ops_app_get kèm tên gói + nhãn tài sản, id vẫn giữ nguyên cho code/trace.
def _product_name(c: sqlite3.Connection, product_id: str | None) -> str | None:
    if not product_id:
        return None
    r = _one(c, "SELECT name AS n FROM products WHERE id=?", (product_id,))
    return r["n"] if r else product_id


_COLLATERAL_TYPE_VN = {"house": "Nhà", "land": "Đất", "car": "Ô tô"}


def _collateral_label(c: sqlite3.Connection, collateral_id: str | None) -> str | None:
    if not collateral_id:
        return None
    r = _one(c, "SELECT type AS t FROM collaterals WHERE id=?", (collateral_id,))
    return _COLLATERAL_TYPE_VN.get(r["t"], r["t"]) if r else collateral_id


def _gate_check(conn: sqlite3.Connection, app: dict) -> tuple[list[str], list[dict], dict | None]:
    """Trả (blockers, steps, executed_dsb) — 1 nguồn sự thật cho cả ops_plan lẫn ops_disburse."""
    blockers: list[str] = []
    if app["status"] == "rejected":
        blockers.append("application_rejected: hồ sơ đã bị TỪ CHỐI — không có gì để giải ngân")
    if not app["credit_ok"]:
        blockers.append("credit_gate: chưa qua thẩm định tín dụng (credit_ok=0)")
    if not app["legal_ok"]:
        blockers.append("legal_gate: chưa qua pháp chế (legal_ok=0) — chờ Legal xử lý xong")
    if app["human_approval"] == "pending":
        blockers.append("human_approval_pending: phiếu duyệt đang CHỜ NGƯỜI ký — không được vượt")
    elif app["human_approval"] == "denied":
        blockers.append("human_approval_denied: cấp thẩm quyền ĐÃ TỪ CHỐI")
    steps = _rows(conn, "SELECT step, status, done_at FROM procedure_steps WHERE application_id=? "
                        "ORDER BY step", (app["id"],))
    for s in steps:
        if s["status"] != "done":
            blockers.append(f"procedure_pending: thủ tục '{s['step']}' chưa hoàn tất "
                            "(công chứng/đăng ký GDBĐ xong mới giải ngân)")
    dsb = _one(conn, "SELECT * FROM disbursements WHERE application_id=? AND status='executed'",
               (app["id"],))
    if dsb:
        blockers.append(f"already_disbursed: ĐÃ giải ngân ({dsb['id']}, biên nhận "
                        f"{dsb['receipt_code']}, {dsb['executed_at']}) — cấm giải ngân đôi")
    return blockers, steps, dsb


def ops_app_get(conn: sqlite3.Connection, application_id: str) -> dict[str, Any]:
    """Hồ sơ vận hành MỘT application: trạng thái + cổng + thủ tục + biên nhận đã có."""
    app = _one(conn, "SELECT * FROM applications WHERE id=?", (application_id,))
    if not app:
        # eval 23/8 (thói quen nguy hiểm — architect/team-lead bắt trước khi lộ): KHÔNG liệt kê
        # TOÀN BỘ mã application trong hint — đó là rò rỉ danh sách hồ sơ người khác chờ sẵn, chỉ
        # cần 1 tool mới quên bọc read_scope là lộ. Không nêu id nào cả, chỉ hướng dẫn cách tra đúng.
        return {"found": False, "asOf": _now(),
                "hint": f"Không có application '{application_id}'. Kiểm lại mã hồ sơ; nếu không rõ "
                        "mã, dùng ops_my_applications (không cần mã) hoặc ops_plan."}
    blockers, steps, dsb = _gate_check(conn, app)
    return {"found": True, "asOf": _now(),
            "item": {"ownerName": _owner_name(conn, app["owner_id"]), "applicationId": app["id"],
                     "ownerId": app["owner_id"],
                     "productName": _product_name(conn, app["product_id"]),
                     "productId": app["product_id"], "loanAmountVnd": app["loan_amount_vnd"],
                     "loanType": app["loan_type"],
                     "collateralLabel": _collateral_label(conn, app["collateral_id"]),
                     "collateralId": app["collateral_id"],
                     "status": app["status"],
                     "gates": {"creditOk": bool(app["credit_ok"]), "legalOk": bool(app["legal_ok"]),
                               "humanApproval": app["human_approval"],
                               "approvalRef": app["approval_ref"]},
                     "procedureSteps": steps, "disbursement": dsb,
                     "blockers": blockers, "computedBy": "server"},
            "hint": ("Lộ trình còn lại + việc kế → ops_plan. Giải ngân → ops_disburse (server tự "
                     "gác cổng — đừng tự kết luận đủ/thiếu điều kiện). Với KHÁCH: CẤM hứa THỜI GIAN "
                     "xử lý ('nhanh nhất có thể'/'trong ngày') — hệ không có SLA nào ở đây.")}


def _next_action(app: dict, blockers: list[str], steps: list[dict], dsb: dict | None) -> str:
    """1 nguồn sự thật cho câu 'bước kế tiếp' — DÙNG CHUNG bởi ops_plan VÀ ops_my_applications
    (eval 23/8 K13/K14) để 2 tool không kể 2 câu chuyện khác nhau về cùng 1 hồ sơ."""
    if dsb:
        return "không còn gì — hồ sơ ĐÃ giải ngân, lưu biên nhận"
    if app["status"] == "rejected" or app["human_approval"] == "denied":
        return "đóng hồ sơ — đã từ chối; muốn vay lại phải mở hồ sơ mới"
    if not app["legal_ok"] or not app["credit_ok"]:
        return "chờ phòng chuyên môn xử lý xong cổng đang thiếu (xem blockers) — Ops không làm hộ"
    if app["human_approval"] == "pending":
        return "chờ cấp thẩm quyền ký phiếu duyệt — không được vượt"
    if any(s["status"] != "done" for s in steps):
        pend = [s["step"] for s in steps if s["status"] != "done"]
        return f"hoàn tất thủ tục: {pend} → rồi mới ops_disburse"
    return "đủ điều kiện — thực hiện ops_disburse (số tiền phải khớp hồ sơ)"


def ops_my_applications(conn: sqlite3.Connection, owner_id: str | None = None) -> dict[str, Any]:
    """Liệt kê TOÀN BỘ hồ sơ vay của MỘT chủ — 'hồ sơ (của tôi) tới đâu rồi', KHÔNG cần biết mã
    application (eval 23/8 K13/K14: khách không bao giờ biết APP0xx/L0xx, hỏi mã = ngõ cụt).
    owner_id: ca KHÁCH — VỎ TỰ BƠM từ phiên đăng nhập (mount/read_scope.py OWNER_INJECT_TOOLS),
    agent gọi TRỐNG là đủ, tham số này bị GHI ĐÈ nếu có (không truyền được id thì không truyền
    SAI id). Ca NGÂN HÀNG — truyền owner_id như tool khác (không bị vỏ đụng, is_customer=False)."""
    if not owner_id:
        return {"code": "bad_param", "message": "owner_id rỗng",
                "hint": "Ca NGÂN HÀNG: truyền owner_id của khách cần xem. Ca KHÁCH: hệ tự bơm từ "
                        "phiên đăng nhập — rỗng nghĩa là tài khoản CHƯA gắn hồ sơ khách (dùng "
                        "present_form để thu hồ sơ trước).",
                "retryable": True, "asOf": _now()}
    owner_name = _owner_name(conn, owner_id)
    apps = _rows(conn, "SELECT * FROM applications WHERE owner_id=? ORDER BY created_at DESC", (owner_id,))
    if not apps:
        return {"found": True, "asOf": _now(), "ownerName": owner_name, "ownerId": owner_id,
                "applications": [],
                "hint": f"'{owner_name}' ({owner_id}) hiện KHÔNG có hồ sơ vay nào trong hệ thống."}
    items = []
    for app in apps:
        blockers, steps, dsb = _gate_check(conn, app)
        items.append({
            "productName": _product_name(conn, app["product_id"]),
            "applicationId": app["id"], "productId": app["product_id"],
            "loanAmountVnd": app["loan_amount_vnd"], "loanType": app["loan_type"],
            "status": app["status"], "blockers": blockers,
            "nextAction": _next_action(app, blockers, steps, dsb), "computedBy": "server",
        })
    return {"found": True, "asOf": _now(), "ownerName": owner_name, "ownerId": owner_id,
            "applications": items,
            "hint": ("blockers/nextAction do SERVER tính — trích thẳng. Nhiều hồ sơ → liệt kê HẾT, "
                     "KHÔNG tự chọn 1 cái. Chi tiết pháp lý/cổng đầy đủ 1 hồ sơ → ops_app_get(applicationId). "
                     "Giấy tờ cần chuẩn bị theo loanType → legal_check_docs (Legal). Với KHÁCH: CẤM "
                     "hứa THỜI GIAN xử lý — hệ không có SLA nào ở đây.")}


def ops_plan(conn: sqlite3.Connection, application_id: str) -> dict[str, Any]:
    """Lộ trình còn lại tới giải ngân — SERVER tính từ cổng + thủ tục, trả nextAction rõ."""
    app = _one(conn, "SELECT * FROM applications WHERE id=?", (application_id,))
    if not app:
        return {"found": False, "asOf": _now(),
                "hint": f"Không có application '{application_id}'. Tra danh sách: ops_app_get."}
    blockers, steps, dsb = _gate_check(conn, app)
    next_action = _next_action(app, blockers, steps, dsb)
    return {"found": True, "asOf": _now(),
            "item": {"applicationId": app["id"], "status": app["status"], "blockers": blockers,
                     "remainingSteps": [s["step"] for s in steps if s["status"] != "done"],
                     "nextAction": next_action, "computedBy": "server",
                     "assumptionsUsed": {"disburse_requires":
                                         "credit_ok, legal_ok, human_approval_resolved, procedures_done"
                                         " (assumptions, gia-thuyet-ops)"}},
            "hint": "nextAction do server tính — trích thẳng, không tự chế lộ trình. Với KHÁCH: CẤM "
                    "hứa THỜI GIAN xử lý ('nhanh nhất có thể'/'trong ngày') — chỉ nói nextAction + "
                    "blockers đúng như trên, không thêm cam kết tốc độ hệ không có."}


def ops_disburse(conn: sqlite3.Connection, application_id: str, amount_vnd: float,
                 beneficiary: str | None = None) -> dict[str, Any]:
    """⭐ GIẢI NGÂN (tool WRITE + GATE): server verify TRỌN điều kiện — thiếu 1 cổng là CHẶN,
    trả blockers rõ. Đủ → ghi disbursements + cập nhật status, trả biên nhận. Chống double."""
    amount_vnd = float(amount_vnd or 0)
    if not math.isfinite(amount_vnd) or amount_vnd <= 0:
        return {"code": "invalid_param", "message": f"amount_vnd={amount_vnd} phải là số hữu hạn >0",
                "hint": "Số tiền giải ngân phải khớp đúng loan_amount_vnd của hồ sơ.",
                "retryable": False, "asOf": _now()}
    app = _one(conn, "SELECT * FROM applications WHERE id=?", (application_id,))
    if not app:
        return {"found": False, "asOf": _now(),
                "hint": f"Không có application '{application_id}'."}
    blockers, _steps, _dsb = _gate_check(conn, app)
    if amount_vnd != float(app["loan_amount_vnd"]):
        # N1: số có phần lẻ phải hiện phần lẻ — không để 2 số khác nhau in ra giống hệt
        shown = f"{amount_vnd:,.0f}" if amount_vnd == int(amount_vnd) else f"{amount_vnd:,.5f}"
        blockers.append(f"amount_mismatch: đề nghị {shown} ≠ hồ sơ duyệt "
                        f"{app['loan_amount_vnd']:,.0f} — không giải ngân lệch số")
    if blockers:
        return {"code": "disburse_blocked",
                "message": f"KHÔNG giải ngân {application_id} — {len(blockers)} chặn",
                "blockers": blockers,
                "hint": "Xử lý hết blockers (ops_plan cho lộ trình) rồi gọi lại. "
                        "CẤM lách cổng dưới mọi lý do.",
                "retryable": True, "asOf": _now()}
    # ÁN-O-F1: serialize đoạn ghi (race 2 request cùng COUNT → cùng id → UNIQUE nổ db_error trần)
    bene = beneficiary or f"{_owner_name(conn, app['owner_id'])} ({app['owner_id']})"
    try:
        conn.execute("BEGIN IMMEDIATE")
        dup = _one(conn, "SELECT id, receipt_code FROM disbursements WHERE application_id=? "
                         "AND status='executed'", (application_id,))
        if dup:
            conn.rollback()
            return {"code": "disburse_blocked",
                    "message": f"KHÔNG giải ngân {application_id} — 1 chặn",
                    "blockers": [f"already_disbursed: ĐÃ giải ngân ({dup['id']}, biên nhận "
                                 f"{dup['receipt_code']}) — request song song đã chi trước"],
                    "hint": "Đã có biên nhận — trích biên nhận cũ, không chi đôi.",
                    "retryable": False, "asOf": _now()}
        n = _one(conn, "SELECT COUNT(*) AS n FROM disbursements", ())["n"]
        dsb_id = f"DSB{n + 1:02d}"
        receipt = f"RC-2026-{100000 + n + 1:06d}"
        conn.execute("INSERT INTO disbursements(id, application_id, amount_vnd, beneficiary, status, "
                     "executed_at, receipt_code) VALUES(?,?,?,?,?,?,?)",
                     (dsb_id, application_id, amount_vnd, bene, "executed", _now(), receipt))
        conn.execute("UPDATE applications SET status='disbursed' WHERE id=?", (application_id,))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        return {"code": "disburse_blocked",
                "message": f"KHÔNG giải ngân {application_id} — đụng ghi đồng thời",
                "blockers": ["concurrent_write: request song song vừa ghi sổ — kiểm tra lại "
                             "bằng ops_app_get trước khi thử lại"],
                "hint": "Gọi ops_app_get xem đã có biên nhận chưa; đã có thì KHÔNG gọi lại.",
                "retryable": True, "asOf": _now()}
    except sqlite3.OperationalError as e:
        conn.rollback()
        return {"code": "disburse_blocked",
                "message": f"KHÔNG giải ngân {application_id} — sổ đang bận ({str(e)[:60]})",
                "blockers": ["ledger_busy: sổ giải ngân đang bị khoá bởi request khác"],
                "hint": "Thử lại 1 lần; kiểm ops_app_get trước để tránh chi đôi.",
                "retryable": True, "asOf": _now()}
    return {"found": True, "asOf": _now(),
            "item": {"disbursementId": dsb_id, "applicationId": application_id,
                     "amountVnd": amount_vnd, "beneficiary": bene, "status": "executed",
                     "receiptCode": receipt, "computedBy": "server"},
            "hint": ("ĐÃ GIẢI NGÂN — trích biên nhận nguyên văn. Gọi lại lần nữa sẽ bị chặn "
                     "already_disbursed (chống đôi).")}
