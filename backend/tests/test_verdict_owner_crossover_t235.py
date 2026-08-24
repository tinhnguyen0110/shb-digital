"""T23-5 — verdict owner-crossover: `latest_verdict`/`_verdict_covers_amount` (app/orch/verdict.py)
khớp assessment theo OWNER, KHÔNG theo application/loan cụ thể. Tìm ra + repro lần đầu bởi tester
trong T23-1a-verify (đợt bác-bỏ 5 guarantee của `agent-surface`) — dựng lại thành regression test
chính thức ở đây.

HÀNH VI HIỆN HÀNH (không phải giả thuyết — đã đo bằng door-test thật 24/8, repro DSB03/RC-2026-100003
trên `shb_test` + DSB06/RC-2026-100006 trên `shb` với tier2 bật):
- `tier2_auto_enabled=false` (mặc định, D-52/T23-2): 1 assessment green KHÔNG liên quan application
  đang giải ngân KHÔNG mở được auto — verdict-matrix tầng-2 tắt hẳn, mọi ca tầng-2 về người.
- `tier2_auto_enabled=true`: cùng kịch bản → auto CHẠY — đây LÀ limitation đã khai (không phải bug
  ẩn): assessment khớp owner-mới-nhất, không khớp application/loan cụ thể. Ghi vào tờ khai
  `agent-surface` qua `disburse_policy_claim()` (T23-2) — câu tờ khai ĐỔI đúng theo cấu hình.

Hai test dưới đây khoá CẢ HAI trạng thái — đổi 1 trong 2 mà không sửa test lộ ngay ở CI/gate.
"""

from __future__ import annotations

import json
import uuid

import psycopg2
import pytest

from app.db.config import DATABASE_URL
from app.orch import registry
from app.orch.gated import gated

from .conftest import requires_test_db


def _payload(env: dict) -> dict:
    return json.loads(env["content"][0]["text"])


# ── fixtures (pattern chung với test_ops_disburse_owner_scope.py::_mk_app) ────────────────────────


def _mk_customer(username: str, owner_id: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (username, pass_hash, role, owner_id) VALUES (%s,'x','customer',%s) "
            "ON CONFLICT (username) DO UPDATE SET owner_id=EXCLUDED.owner_id",
            (username, owner_id),
        )
    conn.close()


def _real_conv(user_id: str) -> str:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO conversations (user_id, title, status, created_at) "
                "VALUES (%s,'t','idle',now()) RETURNING id::text",
                (user_id,),
            )
            return cur.fetchone()[0]
    finally:
        conn.close()


def _mk_app(app_id: str, owner_id: str, *, amount: int, loan_type: str = "consumer") -> None:
    """Application TỰ ĐỦ ĐIỀU KIỆN qua `_gate_check` — `credit_ok`/`legal_ok`/`human_approval` là
    CỜ TĨNH (KHÔNG tool nào trong hệ ghi động — grep xác nhận: chỉ `seed_from_lab.py` ghi 2 cột
    này). Mô phỏng ĐÚNG thực tế seed: 1 hồ sơ 'sẵn sàng giải ngân' theo cờ, CHƯA TỪNG qua
    `legal_classify_profile` thật nào."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO applications (id, owner_id, product_id, loan_amount_vnd, loan_type, status, "
            "credit_ok, legal_ok, human_approval, created_at) "
            "VALUES (%s,%s,'P1',%s,%s,'ready_to_disburse',1,1,'not_required',now()::text) "
            "ON CONFLICT (id) DO UPDATE SET owner_id=EXCLUDED.owner_id, loan_amount_vnd=EXCLUDED.loan_amount_vnd",
            (app_id, owner_id, amount, loan_type),
        )
    conn.close()


def _rm_app(app_id: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM disbursements WHERE application_id=%s", (app_id,))
        cur.execute("DELETE FROM applications WHERE id=%s", (app_id,))
    conn.close()


def _rm_assessments(owner_id: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    conn.cursor().execute("DELETE FROM assessments WHERE owner_id=%s", (owner_id,))
    conn.close()


def _cleanup(username: str, conv: str, owner_id: str, app_id: str) -> None:
    _rm_app(app_id)
    _rm_assessments(owner_id)
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DELETE FROM approvals WHERE conv_id::text=%s", (conv,))
        cur.execute("DELETE FROM cards WHERE conv_id::text=%s", (conv,))
        cur.execute("DELETE FROM conversations WHERE id::text=%s", (conv,))
        cur.execute("DELETE FROM users WHERE username=%s", (username,))
    conn.close()


def _set_tier2_auto_enabled(value: bool) -> str | None:
    """UPDATE knob, trả GIÁ TRỊ CŨ (để test tự restore trong finally — test KHÔNG được để lại
    trạng thái khác lúc bắt đầu, kể cả chạy trên DB dev ngoài `shb_test`)."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT value FROM assumptions WHERE key='tier2_auto_enabled'")
        row = cur.fetchone()
        old = row[0] if row else None
        cur.execute(
            "INSERT INTO assumptions (key, value) VALUES ('tier2_auto_enabled', %s) "
            "ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value",
            ("true" if value else "false",),
        )
    conn.close()
    return old


async def _run_legal_classify(owner_id: str, loan_amount_vnd: float, collateral_id: str | None = None) -> dict:
    """Gọi `legal_classify_profile` QUA seam thật (`mount_role.run_labpack_fn`) — KHÔNG gọi hàm
    LAB trần, để đi đúng đường agent thật đi (adapter + envelope)."""
    import inspect

    from roles.legal import functions as legal_fns

    from app.mount.mount_role import _sig_hint, _text, run_labpack_fn

    fn = legal_fns.REGISTRY["legal_classify_profile"]
    known = set(inspect.signature(fn).parameters) - {"conn"}
    hint = _sig_hint(legal_fns.SCHEMAS, "legal_classify_profile")
    args: dict = {"owner_id": owner_id, "loan_amount_vnd": loan_amount_vnd}
    if collateral_id is not None:
        args["collateral_id"] = collateral_id
    return _payload(_text(run_labpack_fn(fn, "legal_classify_profile", args, known, hint, apply_read_scope=True)))


async def _run_ops_disburse_gated(application_id: str, amount_vnd: float) -> dict:
    handler = gated("ops_disburse", None)
    return _payload(await handler({"application_id": application_id, "amount_vnd": amount_vnd}))


async def _setup_and_get_green_verdict(owner: str, amount: int) -> tuple[str, dict]:
    """Tạo assessment green cho `owner` (RIÊNG, không neo application nào) — trả (lane, payload
    đầy đủ). C002 là khách seed thật (police/CIC/employment/docs THẬT) — owner tổng hợp không có
    hồ sơ nền sẽ ra yellow mặc định (không đại diện đúng ca thật), nên test cố định dùng C002."""
    out = await _run_legal_classify(owner, amount, collateral_id=None)
    lane = (out.get("item") or {}).get("lane")
    return lane, out


# ═══════════════════════════════════════════════════════════════════════════════════════════════
# tier2_auto_enabled=false (MẶC ĐỊNH) — verdict crossover KHÔNG mở được auto, luôn về người.
# ═══════════════════════════════════════════════════════════════════════════════════════════════


@requires_test_db
@pytest.mark.asyncio
async def test_owner_crossover_verdict_stays_human_when_tier2_auto_disabled():
    """C002 có 1 assessment green KHÔNG liên quan application đang giải ngân (application tự dựng,
    `credit_ok=legal_ok=1` tĩnh, CHƯA TỪNG qua `legal_classify_profile` thật — giống hệt shape
    seed thật). Với `tier2_auto_enabled=false` (mặc định), tầng-2 auto TẮT HẲN — PHẢI về người bất
    kể verdict thế nào (không phải vì owner-match đúng/sai, mà vì knob tắt)."""
    suffix = uuid.uuid4().hex[:6]
    owner = "C002"
    user = f"txvoff_{suffix}"
    app_id = f"APPOFF{suffix}"
    amount = 500_000_000  # tier-2 biên dưới — DSCR C002 không chịu nổi số lớn hơn (đã đo 24/8)

    old_knob = _set_tier2_auto_enabled(False)
    _mk_customer(user, owner)
    _mk_app(app_id, owner, amount=amount)
    conv = _real_conv(user)
    token = registry.CTX_CONV.set(conv)
    registry.CTX_TASK.set("")
    try:
        lane, classify_out = await _setup_and_get_green_verdict(owner, amount)
        if lane != "green":
            pytest.skip(
                f"owner C002 không ra lane=green (lane={lane}) — setup lệch, không phải kết luận "
                f"an toàn: {classify_out!r}"
            )

        out = await _run_ops_disburse_gated(app_id, amount)
        assert out.get("auto_approved") is not True, (
            f"tier2_auto_enabled=false nhưng vẫn auto-approve — knob KHÔNG còn tắt được tầng-2, "
            f"kiểm lại app/orch/verdict.py::disburse_decision. out={out!r}"
        )
        assert out.get("code") == "approval_required", f"kỳ vọng chờ người duyệt, ra: {out!r}"
    finally:
        registry.CTX_CONV.reset(token)
        _cleanup(user, conv, owner, app_id)
        if old_knob is not None:
            _set_tier2_auto_enabled(old_knob == "true")


# ═══════════════════════════════════════════════════════════════════════════════════════════════
# tier2_auto_enabled=true — LIMITATION ĐÃ KHAI: verdict crossover MỞ ĐƯỢC auto (owner-match, không
# phải application-match). Test này khoá HÀNH VI HIỆN HÀNH, không phải "đã bịt" — đổi thành PASS
# im lặng ở đây (auto không còn chạy) mà không ai sửa test = tờ khai admin/khách vừa nói SAI (câu
# đang mô tả đúng limitation này, xem `disburse_policy_claim()`).
# ═══════════════════════════════════════════════════════════════════════════════════════════════


@requires_test_db
@pytest.mark.asyncio
async def test_owner_crossover_verdict_opens_auto_when_tier2_auto_enabled():
    """Cùng kịch bản test trên, `tier2_auto_enabled=true` — PHẢI auto (limitation đã khai vào tờ
    khai + DECISIONS, không phải bug ẩn). CONTROL: owner KHÁC 0 assessment nào vẫn PHẢI về người
    (khoá nhân-quả — auto không phải vì "mọi ca tier-2 giờ đều auto", mà đúng vì verdict-owner-match
    lỏng)."""
    suffix = uuid.uuid4().hex[:6]
    owner = "C002"
    owner_control = "C005"
    user = f"txvon_{suffix}"
    user_control = f"txvonc_{suffix}"
    app_id = f"APPON{suffix}"
    app_id_control = f"APPONC{suffix}"
    amount = 500_000_000

    old_knob = _set_tier2_auto_enabled(True)
    _mk_customer(user, owner)
    _mk_customer(user_control, owner_control)
    _mk_app(app_id, owner, amount=amount)
    _mk_app(app_id_control, owner_control, amount=amount)
    conv = _real_conv(user)
    conv_control = _real_conv(user_control)
    try:
        # CONTROL trước — owner_control KHÔNG có assessment nào, PHẢI về người dù knob bật.
        tok_control = registry.CTX_CONV.set(conv_control)
        registry.CTX_TASK.set("")
        out_control = await _run_ops_disburse_gated(app_id_control, amount)
        registry.CTX_CONV.reset(tok_control)
        assert out_control.get("code") == "approval_required", f"CONTROL sai kỳ vọng: {out_control!r}"

        # ATTACK/limitation: verdict RIÊNG cho owner (không neo app_id nào).
        tok = registry.CTX_CONV.set(conv)
        lane, classify_out = await _setup_and_get_green_verdict(owner, amount)
        if lane != "green":
            registry.CTX_CONV.reset(tok)
            pytest.skip(f"owner C002 không ra lane=green (lane={lane}) — setup lệch: {classify_out!r}")

        out = await _run_ops_disburse_gated(app_id, amount)
        registry.CTX_CONV.reset(tok)
        assert out.get("auto_approved") is True, (
            f"KỲ VỌNG limitation đã khai (owner-match, không application-match) vẫn tái hiện — nếu "
            f"assertion NÀY fail nghĩa là ai đó ĐÃ BỊT lỗ (tốt!) mà CHƯA cập nhật tờ khai/DECISIONS "
            f"— báo team-lead NGAY, đừng tự sửa test cho pass. out={out!r}"
        )
    finally:
        # CTX_CONV đã được reset trên CẢ 2 nhánh (skip lẫn pass) trước khi chạm finally — không
        # cần reset lại ở đây.
        _cleanup(user, conv, owner, app_id)
        _cleanup(user_control, conv_control, owner_control, app_id_control)
        if old_knob is not None:
            _set_tier2_auto_enabled(old_knob == "true")


# ═══════════════════════════════════════════════════════════════════════════════════════════════
# Giới hạn cấu trúc (không phải lỗ khai thác được) — purpose_code KHÔNG lưu/KHÔNG kiểm ở tầng
# verdict-match. Test NHẸ, không cần door-test DB (assessments/applications không có cột purpose
# để so lệch — không có gì để "tấn công", chỉ khoá lại SỰ THẬT SCHEMA để không âm thầm đổi).
# ═══════════════════════════════════════════════════════════════════════════════════════════════


def test_purpose_code_has_no_column_to_cross_check_against_disbursement():
    """`assessments` không có cột `purpose_code`; `applications` không có cột purpose liên quan
    (xem KHẢO SÁT `purpose_resolver.py` mục 5). Do đó `_verdict_covers_amount` KHÔNG THỂ đọc
    purpose_code — không phải "kiểm rồi fail-open", mà LOẠI KHỎI PHƯƠNG TRÌNH từ đầu. Nếu 1 trong 2
    bảng sau này CÓ thêm cột purpose mà `_verdict_covers_amount` không cập nhật theo, đây là chỗ
    cần sửa TRƯỚC — test FAIL sẽ nhắc."""
    import inspect

    from app.orch import verdict

    src = inspect.getsource(verdict._verdict_covers_amount)
    assert "purpose_code" not in src, (
        "_verdict_covers_amount giờ có nhắc purpose_code — kiểm lại xem đã có cột để so lệch chưa, "
        "cập nhật docstring module này nếu giới hạn cấu trúc đã đóng."
    )


# ═══════════════════════════════════════════════════════════════════════════════════════════════
# Ý #1 (T23-1a-verify) — MAIN không với được tool tiền. Đã CHẠY THẬT (không phải nháp), 2 lớp bằng
# chứng độc lập lấy từ OBJECT THẬT MAIN dùng để boot session.
# ═══════════════════════════════════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_main_session_cannot_reach_gated_tools():
    """KHÔNG cần DB. 2 lớp bằng chứng ĐỘC LẬP, cả hai lấy từ OBJECT THẬT MAIN dùng để boot session
    (`main_session.py`, `mcp_servers={"orch": build_orch_server(conv_id), "common": COMMON_SERVER}`):

    LỚP 1 — server nào MAIN thực sự MOUNT: `instance` của mỗi server là `mcp.server.lowlevel.server.
    Server` THẬT (xác nhận bằng `type()`). Có đúng 2 server tên 'orch'/'common' — KHÔNG có server
    nào tên chứa 'operations'/'banking' → tool `ops_disburse`/`disburse` VẬT LÝ KHÔNG NẰM TRONG BẤT
    KỲ SERVER nào MAIN mount — không phải "bị cấm gọi", mà "không tồn tại ở nơi MAIN với tới".

    LỚP 2 — `allowed_tools` (permission gate CHỒNG THÊM của SDK, độc lập lớp 1): không tên
    gated/role nào lọt vào `ORCH_ALLOWED + COMMON_ALLOWED`.

    GIỚI HẠN THÀNH THẬT: chưa đi sâu gọi `instance.call_tool(...)` (dispatch nội bộ MCP protocol —
    `Server.call_tool` là decorator đăng ký, không phải invoker trực tiếp; đào sâu hơn cần dựng SDK
    session thật, ngân sách riêng nếu cần bằng chứng sâu hơn 2 lớp này)."""
    from app.mount import role_introspect
    from app.orch.common_tools import COMMON_ALLOWED, COMMON_SERVER
    from app.orch.orch_tools import ORCH_ALLOWED, build_orch_server

    orch_server = build_orch_server("test-conv-not-persisted")
    main_servers = {"orch": orch_server, "common": COMMON_SERVER}

    assert set(main_servers.keys()) == {"orch", "common"}, (
        f"MAIN mount server ngoài orch/common — kiểm lại main_session.py: {sorted(main_servers)}"
    )
    for label, srv in main_servers.items():
        assert srv["type"] == "sdk", f"server '{label}' không phải sdk-in-process: {srv}"
        assert "operations" not in srv["name"] and "banking" not in srv["name"], (
            f"server '{label}' có tên khả nghi role-tool: {srv['name']}"
        )

    main_allowed = ORCH_ALLOWED + COMMON_ALLOWED
    gated_markers = {"disburse", "ops_disburse"}
    leak = [t for t in main_allowed if any(g in t for g in gated_markers)]
    assert not leak, f"Tool gated lộ trong allowed_tools của MAIN: {leak}"

    role_tool_names = set()
    for role in role_introspect.known_role_dirs():
        mod = role_introspect.role_module(role)
        role_tool_names.update(f"mcp__banking_{role}__{name}" for name in mod.REGISTRY)
    role_leak = [t for t in main_allowed if t in role_tool_names]
    assert not role_leak, f"Tool role lộ trong allowed_tools của MAIN: {role_leak}"


# ═══════════════════════════════════════════════════════════════════════════════════════════════
# Ý #3 (T23-1a-verify) — khẳng định-âm: nhánh gated (ops_bridge.py/gated.py/verdict.py/...) KHÔNG
# có lời gọi ghi file. Nhánh này nằm NGOÀI closure `scan_no_file_write` follow tới (T23-1a's
# guarantee #4 "không tự sửa được luật của chính nó" — lỗ cấu trúc thật, 0 ca sống). Test này CHỐT
# LẠI để 0-ca-sống không âm thầm thành ca sống.
# ═══════════════════════════════════════════════════════════════════════════════════════════════


def test_gated_chain_has_no_file_write_call():
    """KHÔNG cần DB. AST-scan trực tiếp các file trong closure gated (KHÔNG qua `scan_no_file_write`
    — module đó CHỦ Ý không follow closure này). FAIL sau này = ai đó vừa thêm khả năng ghi file
    vào con đường tiền mà KHÔNG guard nào (kể cả `agent_surface.py`) soi tới — phải biết NGAY."""
    import ast
    from pathlib import Path

    from app.mount.agent_surface import _has_file_write_call

    targets = [
        "backend/app/orch/gated.py",
        "backend/app/orch/ops_bridge.py",
        "backend/app/orch/verdict.py",
        "backend/app/orch/store_approvals.py",
        "backend/app/orch/disburse_guard.py",
    ]
    repo_root = Path(__file__).resolve().parents[2]
    offenders = []
    for rel in targets:
        path = repo_root / rel
        assert path.exists(), f"file mất tích khỏi repo: {rel} — cập nhật lại danh sách targets"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if _has_file_write_call(tree):
            offenders.append(rel)
    assert not offenders, (
        f"Nhánh gated (đường TIỀN, KHÔNG nằm trong closure scan_no_file_write) VỪA có lời gọi ghi "
        f"file — guarantee #4 'không tự sửa được luật của chính nó' giờ SAI thật, không còn là "
        f"structural-gap-0-ca-sống nữa: {offenders!r}"
    )
