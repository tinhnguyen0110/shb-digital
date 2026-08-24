"""shadow_reviews (T24-3) — SỔ ĐỐI CHIẾU BÓNG: máy đề xuất gì, người quyết gì, trùng bao nhiêu.

Mục tiêu nghiệp vụ: cho ngân hàng một CON SỐ để quyết có mở rộng phạm vi tự động hay không.

═══ 3 LUẬT CỦA FILE NÀY (đọc trước khi sửa) ═══

**1. GHI NGOÀI TRANSACTION DUYỆT — best-effort, lỗi ghi KHÔNG bao giờ chặn lệnh duyệt.**
Ngược hướng với biên nhận gated (biên nhận là DỮ LIỆU QUYẾT ĐỊNH nên phải cùng tx; sổ bóng là
QUAN SÁT nên phải tách). Bài học PR-9 + D-117: một cái sổ quan sát mà làm rollback được lệnh
tiền thì nó không còn là quan sát, nó thành một điểm hỏng mới trên đường tiền. Nên mọi hàm ghi
ở đây: connection RIÊNG, `except Exception` nuốt + log, KHÔNG raise ngược lên caller.

**2. KHÔNG BAO GIỜ TRẢ MỘT `%` TRẦN.** Phiếu về tay người là vì máy ĐẨY LÊN, không phải vì máy
"đề xuất từ chối" — nên phần lớn dòng KHÔNG so được. Chỉ so được dòng máy CÓ ý kiến
(`machine_lane ∈ {green, red}`) VÀ có người quyết. `agreement_stats()` vì thế luôn trả kèm
`comparable_rows` + đếm TỪNG RỔ bị loại. Cùng kỷ luật mẫu-số-tự-báo của `surface_scan`
(T23-1a): một con số gộp cả dòng máy-không-nói-gì là con số ngân hàng sẽ đọc để nới quyền tự
động — đúng chỗ không được phép mờ.

**3. `machine_lane` LÀ VERDICT THEO KHÁCH, KHÔNG PHẢI THEO HỒ SƠ.** `latest_verdict` khớp theo
`owner_id` (D-120 owner-crossover + type-skip). Đặt cột `machine_lane` cạnh `application_id` mà
không nói gì thì bảng tự khẳng định "máy đã thẩm định ĐÚNG hồ sơ này" — sai y hệt câu 1b cửa
khách vừa phải sửa (D-129 addendum), chỉ thấp hơn một tầng. Nên có cột `verdict_scope` ghi
tường minh phạm vi khớp; ai đọc bảng này 3 sprint sau sẽ thấy giới hạn ngay trong dữ liệu.

═══ KHOÁ TRA CỨU — đo thật, không giả định ═══
Đo trên `approvals` thật (24/8): 73 phiếu — **61 chỉ có `loan_id`** (`disburse`), 12 có
`application_id` (`ops_disburse`), 0 phiếu thiếu cả hai. Và KHÔNG có đường join giữa hai không
gian id (`loans` không có cột application, `applications` không có cột loan). Nên bảng mang CẢ
HAI cột nullable + `subject_kind` nói rõ tra được bằng khoá nào — khoá theo mỗi `application_id`
thì 84% dòng sổ sẽ NULL và không join lại được với gì.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import psycopg2
import psycopg2.extras

from app.db.config import DATABASE_URL

log = logging.getLogger("orch.shadow_reviews")

# Lane máy CÓ ý kiến — chỉ những dòng này vào mẫu số so trùng (LUẬT 2).
_OPINIONATED_LANES = ("green", "red")

# Quy ước so trùng: máy nói green ⟺ "đủ điều kiện thuận", red ⟺ "có bằng chứng xấu".
# Người approved ⟺ thuận, rejected ⟺ nghịch.
_LANE_TO_HUMAN = {"green": "approved", "red": "rejected"}

SUBJECT_APPLICATION = "application_id"
SUBJECT_LOAN = "loan_id"


def _connect() -> Any:
    """Connection RIÊNG cho sổ bóng — KHÔNG bao giờ dùng lại conn của tx duyệt (LUẬT 1)."""
    return psycopg2.connect(DATABASE_URL)


def _subject_of(payload: dict[str, Any]) -> tuple[str | None, str | None, str | None]:
    """(application_id, loan_id, subject_kind) — ưu tiên application_id khi có CẢ HAI.

    `subject_kind = None` ⟺ phiếu không mang khoá nào tra được (0/73 ca thật, nhưng vẫn ghi dòng
    với cả hai cột NULL thay vì bỏ im lặng — sổ thiếu dòng thì mẫu số sai mà không ai biết)."""
    app_id = payload.get("application_id")
    loan_id = payload.get("loan_id")
    app_id = str(app_id) if app_id else None
    loan_id = str(loan_id) if loan_id else None
    if app_id:
        return app_id, loan_id, SUBJECT_APPLICATION
    if loan_id:
        return None, loan_id, SUBJECT_LOAN
    return None, None, None


def _machine_view(payload: dict[str, Any]) -> dict[str, Any]:
    """Ý kiến của MÁY tại thời điểm quan sát: lane + số tiền + phạm vi khớp verdict.

    Đọc qua CHÍNH `verdict.latest_verdict` (nguồn mà cổng tiền dùng) — sổ bóng phải đo đúng cái
    máy thật sự nhìn, không phải một phép suy luận song song dễ trôi khỏi nó."""
    from app.orch.verdict import latest_verdict

    loan_id = payload.get("loan_id")
    application_id = payload.get("application_id")
    verdict = None
    try:
        if loan_id or application_id:
            verdict = latest_verdict(loan_id, application_id)
    except Exception:  # noqa: BLE001 — sổ bóng không được chết vì tra verdict lỗi
        log.warning("shadow: tra latest_verdict lỗi (loan=%r app=%r)", loan_id, application_id, exc_info=True)

    amount = payload.get("amount")
    if amount is None:
        amount = payload.get("amount_vnd")
    try:
        amount_vnd = float(amount) if amount is not None else None
    except (TypeError, ValueError):
        amount_vnd = None

    return {
        "machine_lane": (verdict or {}).get("lane"),
        "machine_verdict_id": str((verdict or {}).get("id")) if (verdict or {}).get("id") else None,
        "machine_amount_vnd": amount_vnd,
        # LUẬT 3 — phạm vi khớp verdict, ghi thẳng vào dữ liệu.
        "verdict_scope": "owner" if verdict else None,
        # T25-6b (D): điều kiện LOẠI VAY có được áp cho ca này không. `skipped_no_source` không
        # phải lỗi — là sự thật về dữ liệu (đường `loan_id` không có nguồn loại vay). Ghi vào sổ
        # để ĐẾM ĐƯỢC tỉ lệ bị bỏ qua; con số đó mới là căn cứ phán "có đáng thêm cột loans.
        # loan_type không" (xem sprints/proposal_loan_type_t25_6.md — backfill chỉ phủ 27%).
        "type_check": (verdict or {}).get("type_check"),
    }


def _insert(row: dict[str, Any]) -> str | None:
    """INSERT một dòng sổ bóng. Trả id, hoặc None nếu ghi hỏng (đã log). KHÔNG raise (LUẬT 1)."""
    conn = None
    try:
        conn = _connect()
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "INSERT INTO shadow_reviews ("
                "approval_id, conv_id, action, application_id, loan_id, subject_kind, "
                "machine_lane, machine_verdict_id, machine_amount_vnd, machine_reason, verdict_scope, type_check, "
                "human_decision, decided_by, source"
                ") VALUES (%(approval_id)s, %(conv_id)s, %(action)s, %(application_id)s, %(loan_id)s, "
                "%(subject_kind)s, %(machine_lane)s, %(machine_verdict_id)s, %(machine_amount_vnd)s, "
                "%(machine_reason)s, %(verdict_scope)s, %(type_check)s, %(human_decision)s, "
                "%(decided_by)s, %(source)s) "
                "RETURNING id",
                row,
            )
            new_id = str(cur.fetchone()["id"])
        conn.commit()
        return new_id
    except Exception:  # noqa: BLE001 — LUẬT 1: sổ bóng hỏng KHÔNG được chặn/rollback lệnh duyệt
        log.warning("shadow: ghi sổ bóng THẤT BẠI (source=%r) — lệnh duyệt KHÔNG bị ảnh hưởng", row.get("source"))
        log.debug("shadow: chi tiết lỗi ghi sổ", exc_info=True)
        return None
    finally:
        if conn is not None:
            conn.close()


def _payload_of(decided: dict[str, Any]) -> dict[str, Any]:
    """`approvals.payload` — có thể là dict (psycopg2 tự parse jsonb) hoặc str. Hỏng → {}."""
    raw = decided.get("payload")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {}
        except (TypeError, ValueError):
            return {}
    return {}


def record_human_decision(decided: dict[str, Any]) -> str | None:
    """Ghi sổ bóng khi NGƯỜI quyết một phiếu. Gọi SAU khi `decide` đã commit (post-commit hook).

    `decided` = row `approvals` sau UPDATE (`store_approvals.decide` trả `RETURNING *`)."""
    payload = _payload_of(decided)
    app_id, loan_id, subject_kind = _subject_of(payload)
    machine = _machine_view(payload)
    status = decided.get("status")
    # status sau decide: 'used'/'approved' ⟺ thuận, 'rejected' ⟺ nghịch (khớp _notify_decided).
    human_decision = "rejected" if status == "rejected" else "approved"
    return _insert(
        {
            "approval_id": str(decided.get("id")) if decided.get("id") else None,
            "conv_id": str(decided.get("conv_id")) if decided.get("conv_id") else None,
            "action": decided.get("action"),
            "application_id": app_id,
            "loan_id": loan_id,
            "subject_kind": subject_kind,
            "machine_reason": decided.get("reason"),
            "human_decision": human_decision,
            "decided_by": decided.get("decided_by"),
            "source": "human_decide",
            **machine,
        }
    )


def record_auto_decision(conv_id: str, action: str, payload: dict[str, Any], reason: str | None) -> str | None:
    """Ghi sổ bóng khi MÁY tự quyết (nhánh auto của phanh). Gọi ở hook POST-COMMIT của
    `gated.handler` — KHÔNG bao giờ trong `_gated_txn`/`_branch_*` (LUẬT 1).

    `human_decision` để NULL: dòng auto chưa có người quyết. Xem ghi chú "chiều bị lật" ở
    `agreement_stats` — hiện KHÔNG có đường lật phiếu auto, nên NULL này là VĨNH VIỄN và được
    đếm thành một rổ loại-trừ riêng, không lẫn vào mẫu số."""
    app_id, loan_id, subject_kind = _subject_of(payload)
    machine = _machine_view(payload)
    return _insert(
        {
            "approval_id": None,
            "conv_id": str(conv_id) if conv_id else None,
            "action": action,
            "application_id": app_id,
            "loan_id": loan_id,
            "subject_kind": subject_kind,
            "machine_reason": reason,
            "human_decision": None,  # máy tự quyết — chưa ai lật
            "decided_by": "auto-rule",
            "source": "auto",
            **machine,
        }
    )


def agreement_stats() -> dict[str, Any]:
    """% trùng giữa đề xuất MÁY và quyết định NGƯỜI — kèm MẪU SỐ và mọi rổ bị loại (LUẬT 2).

    `agreement_rate` = None khi `comparable_rows == 0` — KHÔNG trả 0.0 hay 100.0: "chưa đo được"
    và "đo được, kết quả 0%" là hai chuyện khác hẳn, mà đây đúng là con số ngân hàng đọc để
    quyết nới quyền tự động.

    Rổ loại-trừ trả tường minh:
    · `auto_no_human` — máy tự quyết, chưa ai lật (hiện KHÔNG có đường lật → rổ này chỉ tăng).
    · `machine_silent` — có người quyết nhưng máy KHÔNG có ý kiến (`lane` NULL/khác green|red).
      Đây KHÔNG phải bất đồng, là VẮNG MẶT phép so."""
    conn = None
    try:
        conn = _connect()
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT count(*) AS n FROM shadow_reviews")
            total = int(cur.fetchone()["n"])
            cur.execute("SELECT count(*) AS n FROM shadow_reviews WHERE human_decision IS NULL")
            auto_no_human = int(cur.fetchone()["n"])
            cur.execute(
                "SELECT count(*) AS n FROM shadow_reviews "
                "WHERE human_decision IS NOT NULL AND (machine_lane IS NULL OR machine_lane NOT IN %s)",
                (_OPINIONATED_LANES,),
            )
            machine_silent = int(cur.fetchone()["n"])
            cur.execute(
                "SELECT machine_lane, human_decision, count(*) AS n FROM shadow_reviews "
                "WHERE human_decision IS NOT NULL AND machine_lane IN %s "
                "GROUP BY machine_lane, human_decision",
                (_OPINIONATED_LANES,),
            )
            buckets = [dict(r) for r in cur.fetchall()]
    except Exception:  # noqa: BLE001 — đọc sổ hỏng KHÔNG được làm sập trang admin
        log.warning("shadow: đọc sổ bóng lỗi", exc_info=True)
        return {
            "available": False,
            "total_rows": 0,
            "comparable_rows": 0,
            "agreement_rate": None,
            "agreed": 0,
            "disagreed": 0,
            "by_lane": [],
            "excluded": {"auto_no_human": 0, "machine_silent": 0},
            "note": _NOTE,
        }
    finally:
        if conn is not None:
            conn.close()

    return aggregate(total, auto_no_human, machine_silent, buckets)


def aggregate(total: int, auto_no_human: int, machine_silent: int, buckets: list[dict[str, Any]]) -> dict[str, Any]:
    """Phép đếm THUẦN (tách khỏi truy vấn để test được không cần bảng).

    `buckets` = [{machine_lane, human_decision, n}] đã lọc sẵn: chỉ lane CÓ ý kiến VÀ có người
    quyết. Mọi thứ khác đã nằm ở `auto_no_human` / `machine_silent` — hai rổ đó KHÔNG bao giờ
    được cộng vào mẫu số (LUẬT 2)."""
    comparable = sum(int(b["n"]) for b in buckets)
    agreed = sum(int(b["n"]) for b in buckets if _LANE_TO_HUMAN.get(b["machine_lane"]) == b["human_decision"])
    by_lane: dict[str, dict[str, Any]] = {}
    for b in buckets:
        lane = b["machine_lane"]
        slot = by_lane.setdefault(lane, {"machine_lane": lane, "comparable": 0, "agreed": 0, "disagreed": 0})
        slot["comparable"] += int(b["n"])
        key = "agreed" if _LANE_TO_HUMAN.get(lane) == b["human_decision"] else "disagreed"
        slot[key] += int(b["n"])

    return {
        "available": True,
        "total_rows": total,
        "comparable_rows": comparable,
        # None ⟺ chưa có dòng nào so được (KHÔNG phải 0%).
        "agreement_rate": round(agreed / comparable, 4) if comparable else None,
        "agreed": agreed,
        "disagreed": comparable - agreed,
        "by_lane": sorted(by_lane.values(), key=lambda r: r["machine_lane"]),
        "excluded": {"auto_no_human": auto_no_human, "machine_silent": machine_silent},
        "note": _NOTE,
    }


_NOTE = (
    "agreement_rate chỉ tính trên dòng máy CÓ ý kiến (lane green|red) và ĐÃ có người quyết; "
    "dòng máy tự quyết chưa ai lật và dòng máy không có ý kiến được đếm riêng ở `excluded`, "
    "KHÔNG vào mẫu số. "
    "excluded.auto_no_human = phiếu MÁY TỰ QUYẾT: human_decision NULL ở đây nghĩa là CHƯA TỪNG CÓ "
    "CƠ CHẾ để người lật một phiếu đã dùng — KHÔNG PHẢI người xem rồi đồng ý. Đừng đọc NULL thành "
    "đồng thuận im lặng. "
    "machine_lane là verdict khớp theo KHÁCH (owner), KHÔNG theo hồ sơ (D-120) — xem verdict_scope; "
    "không suy ra 'máy đã thẩm định đúng hồ sơ này'."
)
