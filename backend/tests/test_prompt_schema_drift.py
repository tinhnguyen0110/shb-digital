"""[BACKEND] T22-5 — khoá máy: drift giữa prompt VỎ (main_skill.py/main_prompts.py/
roles/*/SKILL.present.md) và SCHEMAS/REGISTRY thật của tool. T22-3 (`income_override` →
`income_override_vnd`) là ca thử của guard này — xem `test_guard_red_before_t22_3_fix_green_after`.
Implementation nằm ở `_drift_guard_helpers.py` (tách riêng để file này ≤400 LOC, chuẩn PROD §C) —
docstring NÀY là nguồn giải thích DUY NHẤT, helper module không lặp lại lý do.

── NGUỒN SỰ THẬT (đọc ĐỘNG, không hardcode danh sách) ──
- `KNOWN_TOOLS`/`KNOWN_PARAMS`: mỗi `roles/<role>/functions.py` (role = thư mục con `roles/` có
  `functions.py`, không bắt đầu `_`) → `mod.REGISTRY` (tên tool) + `mod.SCHEMAS[tool]["params"]`
  (tên tham số). Role không import được (LAB sibling thiếu trên máy CI, hoặc role dở dang) →
  BỎ QUA role đó, KHÔNG fail cứng cả guard.
- `VO_TOOLS`: `app.orch.orch_tools.ORCH_ALLOWED` + `app.orch.common_tools.COMMON_ALLOWED` (SDK
  allowed_tools THẬT), bóc phần sau `mcp__<server>__` — KHÔNG gõ tay danh sách song song.

── TEXT BỊ QUÉT — CHỈ text VỎ SỞ HỮU ──
`main_skill.py` · `main_prompts.py` · `roles/*/SKILL.present.md` (D-36: file này VỎ VIẾT, nằm
CẠNH `SKILL.md` của LAB, không phải nội dung LAB). **TUYỆT ĐỐI KHÔNG quét `roles/*/SKILL.md`** —
LAB sở hữu (N1); guard đỏ vì nội dung ta KHÔNG có quyền sửa = khoá vô dụng + đẩy người tự vi phạm
N1 để cho guard xanh. `test_skill_md_lab_owned_never_scanned` khẳng định điều này bằng máy.

── VÌ SAO CHỈ QUÉT STRING LITERAL, KHÔNG QUÉT NGUYÊN VĂN BẢN .py ──
`main_prompts.py` là code Python THẬT (không chỉ 1 chuỗi như `main_skill.py`) — quét nguyên văn
bản sẽ vồ nhầm token Python hợp lệ đứng trước `(`: `json.dumps(`, `len(`, `str(`, `t.get(`,
`cur.execute(` (SQL, vd `count(*)`), `.strip(`... toàn bộ KHÔNG phải tên tool/param, sẽ biến
guard thành máy báo-động-giả liên tục rồi bị tắt đi — đúng cái N2 cảnh báo. Xử: `extract_prompt_
text()` bóc CHỈ phần string/f-string literal là **operand TRỰC TIẾP của `return`/`Assign`/
`AugAssign`** (khớp 100% cách 2 file này thật sự dựng prompt — `return f"..."`, `body = f"..."`,
`body += (...)`). Cách này LOẠI BỎ đúng docstring (Expr-statement, không phải return/assign) và
đúng SQL/log literal (argument của Call, không phải return/assign RHS trực tiếp) MÀ KHÔNG CẦN
allowlist tên hàm (`log.warning`/`cur.execute`...) — allowlist tên hàm dễ lỗi thời khi code đổi
cách gọi; loại theo VỊ TRÍ CÚ PHÁP (structural) bền hơn. Cái giá: literal lồng sâu trong biểu thức
phức (`content[:N] + "…[cắt bớt]"`, `x.get("k") or "?"`) KHÔNG được bắt — chấp nhận được, đó toàn
là mảnh trang trí/fallback, không phải chỗ tool/param name từng xuất hiện trong 2 file này (đã
đọc hết 24/8 để xác nhận, không đoán).

── (A) TOOL-SHAPE ── token khớp `\\b[a-z][a-z0-9_]*\\(` (word-boundary CHẶN token bắt đầu `_` —
`_customer_prompt_block(` không match vì `_` VÀ chữ liền sau đều là ký tự \\w, `\\b` không cắt
giữa 2 ký tự \\w) → phần tên (bỏ `(`) PHẢI ∈ `KNOWN_TOOLS ∪ VO_TOOLS`. Không thuộc → FAIL kèm
file + token.

── (B) NEAR-MISS param/tool ── token khớp `\\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\\b` (bắt buộc ≥1 gạch
dưới — tự loại hết prose tiếng Việt, số thuần, ASCII-token không có `_`) mà KHÔNG ∈ `KNOWN_TOOLS ∪
KNOWN_PARAMS ∪ VO_TOOLS` → `difflib.get_close_matches(token, KNOWN_TOOLS|KNOWN_PARAMS, n=1,
cutoff=0.85)`. Có gợi ý → FAIL. Không → BỎ QUA (im lặng — ĐÂY LÀ THIẾT KẾ, không phải sơ suất).

CỐ Ý CHỈ BẮT NEAR-MISS, không bắt "mọi token snake_case lạ": prompt có rất nhiều identifier hợp
lệ không phải tool/param — `task_done`, `approval_required`, `payload_hash`, `sdk_session_id`,
`case_findings`, `runtime_context`... Bắt HẾT thì allowlist phải phình để giữ guard xanh, và
allowlist phình = đúng chỗ giấu drift thật (ai cũng ném token lạ vào allowlist cho xong việc thay
vì sửa). Near-miss trúng ĐÚNG lớp lỗi "gõ GẦN đúng tên thật" (chính là T22-3: `income_override`
gõ thiếu hậu tố `_vnd` của `income_override_vnd`) — 0 false positive trên token KHÔNG liên quan gì
tới tool/param thật (`sdk_session_id` không đủ giống bất kỳ tên thật nào để vượt cutoff 0.85).
cutoff=0.85 GIỮ NGUYÊN mặc định của dispatch — `income_override` vs `income_override_vnd` đo
được ratio 0.882 (chạy thật `difflib.SequenceMatcher`, xem `test_income_override_vnd_ratio_
above_cutoff`), KHÔNG cần hạ.

Allowlist: KHÔNG có (chưa cần — 0 false positive trên text hiện tại ở cutoff mặc định). Nếu
tương lai cần, phải là hằng số module + comment TỪNG DÒNG + test `ALLOWLIST ∩ (KNOWN_TOOLS ∪
KNOWN_PARAMS) == ∅` (xem docstring dispatch) — CHƯA thêm vì chưa có ca thật nào cần.

Defensive: `roles/` thiếu/role lỗi import → bỏ qua role đó (KHÔNG fail cứng); toàn bộ roles/
thiếu → `skip_if_no_roles()`. `SCHEMAS[tool]` thiếu `"params"` → 0 param. File text quét không
tồn tại → bỏ qua file đó (không nổ) — trường hợp thật: `operations`/`products` CHƯA có
`SKILL.present.md`. Text rỗng/0 token → pass sạch. UTF-8 tường minh 2 phía (bài học
`test_lab_sync_lock_legal_retrieval.py`).
"""

from __future__ import annotations

import difflib

from . import _drift_guard_helpers as guard
from ._drift_guard_helpers import (
    REPO_ROOT,
    ROLES_DIR,
    collect_known_tools_and_params,
    collect_scanned_texts,
    collect_vo_tools,
    extract_prompt_text,
    find_near_miss_violations,
    find_tool_shape_violations,
    format_near_miss_failures,
    format_tool_shape_failures,
    skip_if_no_roles,
)

_NEAR_MISS_CUTOFF = guard._NEAR_MISS_CUTOFF


def test_income_override_vnd_ratio_above_cutoff():
    """CHẠY THẬT difflib (không tin lời dispatch) — 'income_override' (tên cũ, sai) PHẢI đủ gần
    'income_override_vnd' (tên thật) ở cutoff mặc định, else near-miss (B) sẽ không bắt được
    T22-3 và cutoff phải hạ (xem docstring module)."""
    ratio = difflib.SequenceMatcher(None, "income_override", "income_override_vnd").ratio()
    assert ratio >= _NEAR_MISS_CUTOFF, (
        f"ratio thật {ratio} < cutoff {_NEAR_MISS_CUTOFF} — phải hạ cutoff, xem docstring"
    )
    hits = difflib.get_close_matches("income_override", ["income_override_vnd"], n=1, cutoff=_NEAR_MISS_CUTOFF)
    assert hits == ["income_override_vnd"]


def test_skill_md_lab_owned_never_scanned():
    """`roles/*/SKILL.md` (LAB sở hữu, N1) TUYỆT ĐỐI không nằm trong tập bị quét — kể cả khi tồn
    tại thật trên máy (không phải vì file thiếu mà tình cờ pass)."""
    texts = collect_scanned_texts()
    for label in texts:
        assert not label.endswith("SKILL.md") or label.endswith("SKILL.present.md"), (
            f"'{label}' trông như SKILL.md LAB sở hữu lọt vào tập quét — vi phạm N1"
        )
    # khẳng định DƯƠNG: SKILL.md thật (legal, có nội dung phong phú) tồn tại trên máy này nhưng
    # KHÔNG được collect_scanned_texts() đưa vào — chứng minh loại trừ là CHỦ ĐÍCH, không phải
    # tình cờ do file không tồn tại.
    real_skill_md = ROLES_DIR / "legal" / "SKILL.md"
    if real_skill_md.exists():
        assert str(real_skill_md.relative_to(REPO_ROOT)) not in texts


def test_near_miss_catches_income_override_synthetic():
    """near-miss (B) TỰ BẮT ĐƯỢC token 'income_override' khi xuất hiện trong text quét — test
    TỔNG HỢP (không phụ thuộc trạng thái main_skill.py hiện tại đã sửa hay chưa), độc lập với
    test_guard_red_before_t22_3_fix_green_after (test đó soi ĐÚNG file thật)."""
    skip_if_no_roles()
    known_tools, known_params = collect_known_tools_and_params()
    vo_tools = collect_vo_tools()
    texts = {"synthetic.py": "giao credit re-assess với income_override (credit_assess có sẵn tham số này)"}
    violations = find_near_miss_violations(texts, known_tools, known_params, vo_tools)
    assert any(t == "income_override" and s == "income_override_vnd" for _, t, s in violations), (
        f"near-miss KHÔNG bắt được 'income_override' trong text tổng hợp: {violations}"
    )


def test_near_miss_does_not_flag_correct_name_synthetic():
    """Tên ĐÚNG (`income_override_vnd`, thuộc KNOWN_PARAMS thật) KHÔNG bị near-miss gắn cờ — token
    ∈ known set thì bỏ qua TRƯỚC KHI tính difflib (xem `find_near_miss_violations`)."""
    skip_if_no_roles()
    known_tools, known_params = collect_known_tools_and_params()
    assert "income_override_vnd" in known_params, "khảo sát sai — param thật không có trong SCHEMAS?"
    vo_tools = collect_vo_tools()
    texts = {"synthetic.py": "giao credit re-assess với income_override_vnd (credit_assess có sẵn tham số này)"}
    violations = find_near_miss_violations(texts, known_tools, known_params, vo_tools)
    assert violations == [], f"tên ĐÚNG bị gắn cờ oan: {violations}"


def test_tool_shape_catches_nonexistent_tool_synthetic():
    """Tool-shape (A) bắt được tool GỌI-DẠNG-HÀM không hề tồn tại trong REGISTRY/VO_TOOLS nào."""
    skip_if_no_roles()
    known_tools, _ = collect_known_tools_and_params()
    vo_tools = collect_vo_tools()
    texts = {"synthetic.py": "gọi tool credit_reassess_income(owner_id, income_override_vnd) để tính lại"}
    violations = find_tool_shape_violations(texts, known_tools, vo_tools)
    assert ("synthetic.py", "credit_reassess_income") in violations, (
        f"tool-shape KHÔNG bắt được tool bịa 'credit_reassess_income': {violations}"
    )


def test_tool_shape_allows_real_tool_and_ignores_private_python_helpers():
    """Tool THẬT (`credit_assess`, có trong REGISTRY) → KHÔNG bị gắn cờ. Hàm nội bộ bắt đầu `_`
    (`_customer_prompt_block(...)`) → KHÔNG match tool-shape (word-boundary chặn — xem docstring
    module), dù nó KHÔNG có trong KNOWN_TOOLS/VO_TOOLS nào."""
    skip_if_no_roles()
    known_tools, _ = collect_known_tools_and_params()
    assert "credit_assess" in known_tools, "khảo sát sai — tool thật không có trong REGISTRY?"
    vo_tools = collect_vo_tools()
    texts = {"synthetic.py": "gọi credit_assess(owner_id) rồi _customer_prompt_block(conv_id) nội bộ"}
    violations = find_tool_shape_violations(texts, known_tools, vo_tools)
    assert violations == [], f"false positive: {violations}"


def test_guard_red_before_t22_3_fix_green_after():
    """CHỨNG MINH KHOÁ CẮN THẬT (Verification #1 dispatch) — chạy guard trên NỘI DUNG main_skill.py
    TRƯỚC khi sửa T22-3 (tái tạo bằng thay ngược 1 token trên bản ĐÃ sửa, KHÔNG đọc git history —
    test này phải tự đứng vững kể cả sau khi lịch sử git bị squash) → phải ĐỎ với gợi ý đúng
    'income_override_vnd'. Bản THẬT trên đĩa (đã sửa) → phải XANH."""
    skip_if_no_roles()
    known_tools, known_params = collect_known_tools_and_params()
    vo_tools = collect_vo_tools()

    real_path = REPO_ROOT / "backend" / "app" / "orch" / "main_skill.py"
    real_source = real_path.read_text(encoding="utf-8")
    real_text = extract_prompt_text(real_source)

    # ĐỎ: tái tạo bản TRƯỚC T22-3 bằng cách thay NGƯỢC lại đúng 1 token trên bản thật hiện tại.
    broken_source = real_source.replace("income_override_vnd", "income_override")
    assert broken_source != real_source, "main_skill.py hiện KHÔNG chứa 'income_override_vnd' — sai giả định test"
    broken_text = extract_prompt_text(broken_source)
    red = find_near_miss_violations({"main_skill.py (trước T22-3)": broken_text}, known_tools, known_params, vo_tools)
    assert any(t == "income_override" and s == "income_override_vnd" for _, t, s in red), (
        f"guard KHÔNG đỏ trên bản trước T22-3 — khoá không cắn: {red}"
    )

    # XANH: bản THẬT trên đĩa (đã sửa T22-3).
    green = find_near_miss_violations({"main_skill.py (thật)": real_text}, known_tools, known_params, vo_tools)
    assert green == [], f"bản THẬT (đã sửa T22-3) vẫn bị near-miss gắn cờ: {green}"
    green_shape = find_tool_shape_violations({"main_skill.py (thật)": real_text}, known_tools, vo_tools)
    assert green_shape == [], f"bản THẬT (đã sửa T22-3) vẫn bị tool-shape gắn cờ: {green_shape}"


def test_no_false_positive_across_all_owned_prompt_text():
    """0 false positive trên TOÀN BỘ text VỎ hiện tại (Verification #4 dispatch) — bắt thêm bất kỳ
    gì NGOÀI ca đã biết là tín hiệu drift THẬT thứ hai, KHÔNG được allowlist cho qua (đúng chỉ đạo
    dispatch: 'ĐỪNG allowlist, BÁO architect')."""
    skip_if_no_roles()
    known_tools, known_params = collect_known_tools_and_params()
    vo_tools = collect_vo_tools()
    texts = collect_scanned_texts()
    assert texts, "collect_scanned_texts() rỗng — path tính sai?"

    shape = find_tool_shape_violations(texts, known_tools, vo_tools)
    assert shape == [], format_tool_shape_failures(shape)

    near = find_near_miss_violations(texts, known_tools, known_params, vo_tools)
    assert near == [], format_near_miss_failures(near)


def test_defensive_empty_and_missing_inputs_do_not_crash():
    """Text rỗng/0 token → pass sạch, không raise. SCHEMAS thiếu 'params' → coi 0 param (mô
    phỏng qua known set rỗng, không cần role thật)."""
    assert find_tool_shape_violations({}, set(), set()) == []
    assert find_tool_shape_violations({"x.py": ""}, {"credit_assess"}, set()) == []
    assert find_near_miss_violations({}, set(), set(), set()) == []
    assert find_near_miss_violations({"x.py": ""}, set(), set(), set()) == []
    # extract_prompt_text trên source rỗng/chỉ comment → không token nào, không raise
    assert extract_prompt_text("") == ""
    assert extract_prompt_text("# chỉ comment, không statement nào\n") == ""


def test_role_dirs_missing_skips_cleanly(monkeypatch, tmp_path):
    """`roles/` trỏ tới thư mục KHÔNG có role nào → `collect_known_tools_and_params()` trả 2 set
    rỗng, KHÔNG raise (mô phỏng bằng monkeypatch ROLES_DIR sang thư mục rỗng — không đụng roles/
    thật). T23-1a: `_known_role_dirs`/`collect_known_tools_and_params` giờ DELEGATE MỎNG sang
    `app.mount.role_introspect` (shared với agent-surface) — phải monkeypatch NGAY module đó
    (`role_introspect.ROLES_DIR`, nơi hàm thật đọc biến mỗi lần gọi), KHÔNG phải `guard.ROLES_DIR`
    (biến đó chỉ còn là hằng số REPO_ROOT-tương-đối riêng của test file, không ai đọc lại khi chạy
    logic — patch nhầm chỗ này sẽ lặng lẽ không test được gì, xem docstring role_introspect.py)."""
    from app.mount import role_introspect

    monkeypatch.setattr(role_introspect, "ROLES_DIR", tmp_path)
    assert guard._known_role_dirs() == []
    tools, params = guard.collect_known_tools_and_params()
    assert tools == set() and params == set()
