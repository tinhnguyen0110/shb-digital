"""audit_story — dựng CÂU CHUYỆN kiểm soát từ dấu vết đã có (T23-8). THUẦN ĐỌC, 0 bảng mới.

Người đọc: **thanh tra/hậu kiểm, KHÔNG phải dev**. Câu họ hỏi: *"hồ sơ này máy tự duyệt hôm X —
lúc đó căn cứ là gì, quy tắc bản nào, ai/cái gì ký?"*. JSON `tool_calls` trả lời được nhưng không
ai đọc nổi; module này kể lại theo TRÌNH TỰ THỜI GIAN bằng tiếng Việt trung tính.

── LUẬT KỂ (quan trọng hơn code) ──────────────────────────────────────────────────────────────
1. **CHỈ kể thứ CÓ BẰNG CHỨNG.** Mỗi bước mang `refs` (bảng + khoá + timestamp) để đối chiếu
   ngược JSON gốc. Không ref = không được lên câu chuyện.
2. **Thiếu dữ liệu = NÓI THIẾU, không lấp.** Assessment bị xoá, `reason` rỗng, chưa có biên
   nhận → kể đúng là "không ghi nhận", CẤM suy diễn cho câu chuyện liền mạch. Một tờ tường trình
   trơn tru mà có đoạn bịa thì vô giá trị với thanh tra.
3. **KHÔNG lộ nội bộ**: prompt, tên key, creds, base_url, traceback. Câu chuyện nói NGHIỆP VỤ.

── ĐIỂM TRUNG THỰC PHẢI GIỮ (dễ thành lời nói dối nhất trong cả module) ───────────────────────
`assessments` **KHÔNG có cột `application_id`/`loan_id`** — `latest_verdict` khớp theo **OWNER**,
không theo hồ sơ (xem khối bộ-nút ở `app/orch/verdict.py`). Nên khi kể "căn cứ thẩm định", tuyệt
đối KHÔNG được viết *"thẩm định của hồ sơ này"* — sự thật là *"thẩm định GẦN NHẤT CỦA KHÁCH này,
không neo vào hồ sơ"*. Thanh tra đọc câu đầu sẽ hiểu sai thành "đã thẩm định đúng hồ sơ đang giải
ngân". Câu chữ ở `_step_assessment` viết đúng nghĩa thứ hai — đừng "làm cho gọn".

── CHÍNH SÁCH TẠI THỜI ĐIỂM QUYẾT ĐỊNH ────────────────────────────────────────────────────────
Hệ KHÔNG lưu snapshot 3 nút chính sách vào `approvals`. Thứ DUY NHẤT ghi lại được là
`approvals.reason` do `disburse_decision` sinh — và nó CÓ chứa ngưỡng lúc đó (vd *"số tiền dưới
ngưỡng 500,000,000 VND"*) hoặc trạng thái nút (*"TỰ ĐỘNG TẦNG-2 ĐANG BẬT theo cấu hình"*). Nên:
`reason` có → trích NGUYÊN VĂN làm căn cứ; `reason` rỗng → nói thẳng **"không ghi nhận tại thời
điểm quyết định"**. TUYỆT ĐỐI KHÔNG đọc cấu hình HIỆN TẠI rồi kể như thể đó là cấu hình lúc đó —
nút có thể đã bị đổi sau đó, và đó đúng là thứ thanh tra đi tìm.
"""

from __future__ import annotations

from typing import Any

import psycopg2
import psycopg2.extras

from app.db.config import DATABASE_URL

_NOT_RECORDED = "không ghi nhận tại thời điểm quyết định"


def _rows(cur: Any, sql: str, args: tuple) -> list[dict[str, Any]]:
    cur.execute(sql, args)
    return [dict(r) for r in cur.fetchall()]


def _one(cur: Any, sql: str, args: tuple) -> dict[str, Any] | None:
    rows = _rows(cur, sql, args)
    return rows[0] if rows else None


def _ref(kind: str, ident: Any, ts: Any = None) -> dict[str, str]:
    """1 mốc đối chiếu ngược. `kind` = tên bảng/nguồn, `id` = khoá tra lại được."""
    out = {"kind": kind, "id": str(ident)}
    if ts is not None:
        out["ts"] = str(ts)
    return out


def _step(ts: Any, title: str, text: str, refs: list[dict[str, str]]) -> dict[str, Any]:
    return {"ts": None if ts is None else str(ts), "title": title, "text": text, "refs": refs}


def _vnd(amount: Any) -> str:
    try:
        return f"{int(float(amount)):,} VND"
    except (TypeError, ValueError):
        return "số tiền không đọc được"


# ── các bước ────────────────────────────────────────────────────────────────────────────────────


def _sort_key(ts: str | None) -> tuple[int, str]:
    """Khoá sắp xếp CHỊU ĐƯỢC 3 định dạng ts cùng tồn tại trong DB: `timestamptz` của PG
    (`'2026-08-23 22:59:52.438158+00:00'`, dấu cách), chuỗi ISO của LAB (`'...T23:01:46+00:00'`,
    chữ T), và chuỗi ngày trần (`'2026-08-24'`).

    Sort LEXICAL thô là SAI: `' '`(0x20) < `'T'`(0x54) nên mọi mốc dấu-cách luôn đứng trước mốc
    chữ-T dù giờ thật muộn hơn — đúng cái bẫy đã ghi ở `tests/test_verdict_brake_t73.py::_now_iso`.
    Chuẩn hoá ' '→'T' trước khi so. `None` (không rõ thời điểm) → đẩy xuống CUỐI, không giả vờ
    xếp được nó vào dòng thời gian."""
    if ts is None:
        return (1, "")
    return (0, str(ts).replace(" ", "T", 1))


def _subject(app_row: dict[str, Any]) -> dict[str, Any]:
    """Phần ĐẦU ĐỀ (hồ sơ đang xét) — KHÔNG phải một mốc trong dòng thời gian. Trước đây tao để nó
    thành `step` thì nó bị sort theo `applications.created_at` (chuỗi ngày trần) và rơi xuống gần
    cuối câu chuyện — vô lý với người đọc: chủ thể phải đứng đầu, không phải một sự kiện."""
    human = app_row.get("human_approval")
    human_txt = {
        "not_required": "hệ thống ghi: không bắt buộc người duyệt",
        "required": "hệ thống ghi: bắt buộc người duyệt",
    }.get(human, f"trạng thái duyệt-người: {human or _NOT_RECORDED}")
    return {
        "application_id": app_row["id"],
        "owner_id": app_row["owner_id"],
        "text": (
            f"Hồ sơ {app_row['id']} của khách {app_row['owner_id']}, số tiền "
            f"{_vnd(app_row.get('loan_amount_vnd'))}, loại vay {app_row.get('loan_type') or _NOT_RECORDED}. "
            f"Trạng thái hiện tại: {app_row.get('status') or _NOT_RECORDED}; {human_txt}."
        ),
        "refs": [_ref("applications", app_row["id"], app_row.get("created_at"))],
    }


def _step_conversation(conv: dict[str, Any]) -> dict[str, Any]:
    return _step(
        conv.get("created_at"),
        "Ca làm việc",
        f"Ca do tài khoản '{conv.get('user_id') or _NOT_RECORDED}' mở"
        f"{', tiêu đề: ' + conv['title'] if conv.get('title') else ''}.",
        [_ref("conversations", conv["id"], conv.get("created_at"))],
    )


def _step_experts(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mỗi lượt chuyên gia chạy = 1 bước. KHÔNG dán `output` thô (JSON + có thể dài); chỉ nói
    chuyên gia nào dùng công cụ nào, kèm ref để tra lại nguyên văn."""
    role_vi = {
        "credit": "Tín dụng",
        "legal": "Pháp lý",
        "products": "Sản phẩm",
        "operations": "Vận hành",
        "main": "Điều phối",
    }
    steps = []
    for c in calls:
        actor = role_vi.get(c.get("actor") or "", c.get("actor") or "không rõ")
        steps.append(
            _step(
                c.get("ts"),
                f"Chuyên gia {actor}",
                f"Chuyên gia {actor} chạy nghiệp vụ '{c.get('tool')}'.",
                [_ref("tool_calls", c["id"], c.get("ts"))],
            )
        )
    return steps


def _step_assessment(a: dict[str, Any] | None, owner_id: str) -> dict[str, Any]:
    """⚠️ Câu chữ ở đây phải nói ĐÚNG rằng thẩm định khớp theo KHÁCH, KHÔNG theo hồ sơ — xem khối
    'ĐIỂM TRUNG THỰC' ở docstring module. Đây là chỗ dễ thành lời nói dối nhất."""
    if a is None:
        return _step(
            None,
            "Căn cứ thẩm định",
            f"Không tìm thấy bản thẩm định nào của khách {owner_id} trong sổ — {_NOT_RECORDED}.",
            [],
        )
    lane_vi = {"green": "XANH (đủ điều kiện xét tự động)", "yellow": "VÀNG (cần người xem thêm)", "red": "ĐỎ (bị chặn)"}
    return _step(
        a.get("created_at"),
        "Căn cứ thẩm định",
        f"Bản thẩm định #{a['id']} kết luận lane {lane_vi.get(a.get('lane'), a.get('lane') or _NOT_RECORDED)}, "
        f"lập cho khoản {_vnd(a.get('loan_amount_vnd'))} loại {a.get('loan_type') or _NOT_RECORDED}. "
        f"LƯU Ý ĐỐI CHIẾU: bản thẩm định được ghi theo KHÁCH ({owner_id}), hệ thống KHÔNG neo nó vào "
        f"một hồ sơ cụ thể — cần tự đối chiếu số tiền/loại vay xem có phủ đúng hồ sơ này không."
        + (f" Căn cứ ghi kèm: {a['basis']}" if a.get("basis") else ""),
        [_ref("assessments", a["id"], a.get("created_at"))],
    )


def _step_decision(ap: dict[str, Any]) -> dict[str, Any]:
    """Quyết định cổng tiền. `decided_by='auto-rule'` = MÁY quyết; ngược lại là người (tên tài
    khoản). Chính sách lúc đó CHỈ lấy từ `reason` — xem docstring module."""
    by = ap.get("decided_by")
    if by == "auto-rule":
        who = "Hệ thống tự quyết theo quy tắc (không có người ký)"
    elif by:
        who = f"Người duyệt: tài khoản '{by}'"
    else:
        who = f"Người/cơ chế quyết định: {_NOT_RECORDED}"
    reason = (ap.get("reason") or "").strip()
    basis = f'Căn cứ ghi tại thời điểm quyết định: "{reason}".' if reason else f"Căn cứ: {_NOT_RECORDED}."
    status_vi = {
        "used": "đã dùng để giải ngân",
        "approved": "đã duyệt",
        "pending": "đang chờ người duyệt",
        "rejected": "bị từ chối",
    }.get(ap.get("status"), ap.get("status") or _NOT_RECORDED)
    return _step(
        ap.get("decided_at") or ap.get("used_at"),
        "Quyết định cổng tiền",
        f"Phiếu duyệt cho hành động '{ap.get('action')}' ở trạng thái {status_vi}. {who}. {basis}",
        [_ref("approvals", ap["id"], ap.get("decided_at") or ap.get("used_at"))],
    )


def _step_receipt(d: dict[str, Any]) -> dict[str, Any]:
    return _step(
        d.get("executed_at"),
        "Biên nhận giải ngân",
        f"Đã giải ngân {_vnd(d.get('amount_vnd'))} cho hồ sơ {d.get('application_id')}"
        f"{', người thụ hưởng ' + d['beneficiary'] if d.get('beneficiary') else ''}. "
        f"Mã biên nhận {d.get('receipt_code') or _NOT_RECORDED}, trạng thái {d.get('status') or _NOT_RECORDED}.",
        [_ref("disbursements", d.get("receipt_code") or d.get("id"), d.get("executed_at"))],
    )


# ── lắp ─────────────────────────────────────────────────────────────────────────────────────────


def build_story(key: str) -> dict[str, Any]:
    """`key` = `application_id` HOẶC `receipt_code`. Trả {found, key, application_id, steps[], gaps[]}.
    `found=False` ⟺ không tra được hồ sơ nào (caller trả 404 4-field). `gaps` liệt kê thứ THIẾU —
    để người đọc thấy chỗ trống, không phải đoán vì sao câu chuyện ngắn."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            app_row = _one(cur, "SELECT * FROM applications WHERE id=%s", (key,))
            disb = None
            if app_row is None:
                disb = _one(cur, "SELECT * FROM disbursements WHERE receipt_code=%s", (key,))
                if disb is not None:
                    app_row = _one(cur, "SELECT * FROM applications WHERE id=%s", (disb["application_id"],))
            if app_row is None:
                return {"found": False, "key": key, "application_id": None, "subject": None, "steps": [], "gaps": []}

            app_id = app_row["id"]
            if disb is None:
                disb = _one(
                    cur,
                    "SELECT * FROM disbursements WHERE application_id=%s ORDER BY executed_at DESC LIMIT 1",
                    (app_id,),
                )
            approval = _one(
                cur,
                "SELECT * FROM approvals WHERE payload->>'application_id'=%s "
                "ORDER BY COALESCE(decided_at, used_at) DESC NULLS LAST LIMIT 1",
                (app_id,),
            )
            calls = _rows(
                cur,
                "SELECT id, ts, actor, tool, conv_id FROM tool_calls WHERE input->>'application_id'=%s ORDER BY ts",
                (app_id,),
            )
            conv = None
            # conv_id ưu tiên từ phiếu duyệt (gắn với quyết định tiền), lùi về lượt chạy đầu tiên.
            conv_id = (approval or {}).get("conv_id") or (calls[0].get("conv_id") if calls else None)
            if conv_id:
                conv = _one(cur, "SELECT * FROM conversations WHERE id::text=%s", (str(conv_id),))
            assessment = _one(
                cur,
                "SELECT * FROM assessments WHERE owner_id=%s ORDER BY created_at DESC, id DESC LIMIT 1",
                (app_row["owner_id"],),
            )
    finally:
        conn.close()

    steps: list[dict[str, Any]] = []
    gaps: list[str] = []
    if conv is not None:
        steps.append(_step_conversation(conv))
    else:
        gaps.append("Không tra được ca làm việc đã xử lý hồ sơ này.")
    if calls:
        steps.extend(_step_experts(calls))
    else:
        gaps.append("Không có lượt chạy chuyên gia nào gắn với hồ sơ này trong sổ kiểm.")
    steps.append(_step_assessment(assessment, app_row["owner_id"]))
    if assessment is None:
        gaps.append(f"Không có bản thẩm định nào của khách {app_row['owner_id']}.")
    if approval is not None:
        steps.append(_step_decision(approval))
        if not (approval.get("reason") or "").strip():
            gaps.append("Phiếu duyệt không ghi căn cứ tại thời điểm quyết định.")
    else:
        gaps.append("Không tìm thấy phiếu duyệt cho hồ sơ này.")
    if disb is not None:
        steps.append(_step_receipt(disb))
    else:
        gaps.append("Chưa có biên nhận giải ngân.")

    steps.sort(key=lambda s: _sort_key(s["ts"]))
    return {
        "found": True,
        "key": key,
        "application_id": app_id,
        "subject": _subject(app_row),
        "steps": steps,
        "gaps": gaps,
    }
