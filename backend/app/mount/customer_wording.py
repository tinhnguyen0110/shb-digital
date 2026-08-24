"""customer_wording.py (T25-3) — CÂU CHỮ BẢN KHÁCH + máy render số sống.

Tách khỏi `agent_surface.py` (1048 LOC, waiver S24) — **refactor THUẦN, 0 đổi hành vi**. Ranh giới
tách theo đúng khối đã có sẵn trong file gốc: mọi thứ thuộc về *lời hứa hướng-ra-khách* nằm ở đây;
việc *dẫn xuất tờ khai từ code* (Khối 1-4) ở lại `agent_surface.py`.

PHỤ THUỘC MỘT CHIỀU: `agent_surface` → `customer_wording`. File này KHÔNG import ngược
`agent_surface` (sẽ thành vòng); thứ nó cần từ bên kia — danh sách `GUARANTEES` — được **truyền
vào như tham số**, không đi tìm. Nhờ vậy nó test được độc lập và không ai vô tình tạo vòng.

Tên cũ vẫn dùng được qua `agent_surface` (file đó re-export) — import path cũ trong test/FE không
gãy. Xem `agent_surface.py` cho lý do thiết kế của từng luật câu chữ.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any


def _fmt_vnd_short(amount: float) -> str:
    """Số tiền cho NGƯỜI đọc tờ khai: '500 triệu' / '2 tỷ' / '1,5 tỷ' — không phải '500,000,000'."""
    if amount >= 1_000_000_000:
        ty = amount / 1_000_000_000
        return f"{ty:.0f} tỷ" if ty == int(ty) else f"{ty:.1f}".replace(".", ",") + " tỷ"
    if amount >= 1_000_000:
        tr = amount / 1_000_000
        return f"{tr:.0f} triệu" if tr == int(tr) else f"{tr:.1f}".replace(".", ",") + " triệu"
    return f"{int(amount):,} VND"


# ── BẢN KHÁCH — endpoint RIÊNG, ALLOWLIST TƯỜNG MINH ────────────────────────────────────────────
# team-lead chốt 24/8 (T23-1a): KHÔNG nới quyền `/api/agent-surface` rồi lọc field — "nới quyền
# rồi lọc thì mai kia thêm field mới là TỰ ĐỘNG rò sang cửa khách; mặc định thành LỘ. Allowlist
# thì mặc định thành KÍN." Nên `build_customer_surface()` DỰNG dict mới field-by-field từ CÙNG
# nguồn `GUARANTEES` (không viết tay lần hai, không copy list), KHÔNG bao giờ `dict(g)` rồi pop.
#
# ⚠️ CÂU CHỮ BẢN KHÁCH KHÔNG PHẢI VIỆC CỦA ĐỘI BUILD (kickoff S23, plan revision 2): đây là LỜI
# HỨA CỦA NGÂN HÀNG với người dùng, hướng-ra-ngoài → team-lead soạn, SẾP duyệt. BE build tầng dữ
# liệu + CHỖ ĐẶT CHỮ, KHÔNG tự chế câu.
# Và `claim_vi` của bản ADMIN KHÔNG dùng lại được cho khách: nó viết cho kiểm toán/kỹ sư, có rò
# thuật ngữ nội bộ — cụ thể 2/6 claim hiện tại chứa `(prompt/SKILL)` (tên cơ chế) và `(assessments)`
# (TÊN BẢNG) — đúng thứ team-lead cấm lộ ở cửa khách. Nên bản khách đi qua bảng ánh xạ dưới đây;
# claim nào chưa có câu duyệt thì trả placeholder `[[WORDING-PENDING]] …` — nhìn phát biết chưa
# chốt, KHÔNG lỡ ship thành lời hứa thật (cùng quy ước placeholder FE đang dùng).
_WORDING_PENDING_PREFIX = "[[WORDING-PENDING]]"

# {claim_vi bản admin → câu bản KHÁCH đã được sếp duyệt}. 7 câu dưới đây là **NGUYÊN VĂN bảng
# team-lead trình sếp 24/8, sếp duyệt tại kickoff S24** (D-129) — chép nguyên, KHÔNG biên tập lại.
# Muốn đổi một chữ nào ở đây: qua team-lead → sếp, không phải quyết định của BE.
#
# GIÁ TRỊ CÓ 2 DẠNG:
#   · `str`  — lời hứa ĐỘC LẬP cấu hình (đúng bất kể 3 nút chính sách ở trạng thái nào).
#   · `dict` — lời hứa PHỤ THUỘC CẤU HÌNH, key = biến thể: `"tier2_off"` / `"tier2_on"` /
#     `"bounds_invalid"`.
#     Ca thật (team-lead nêu 24/8): lời hứa "trợ lý không tự chuyển tiền" **thôi đúng tuyệt đối**
#     khi ai đó bật `tier2_auto_enabled=true`. Cửa khách mà vẫn hứa "luôn có người duyệt" lúc đó
#     là **nói dối THẲNG với khách hàng** — nặng hơn hẳn tờ khai admin sai. Nên lời hứa loại này
#     phải sinh từ cấu hình sống Y HỆT bản admin.
#
# TOKEN SỐ TIỀN: `{muc_tu_dong}` / `{muc_toi_da}` được máy render từ cấu hình SỐNG
# (`policy_snapshot` → `_fmt_vnd_short`) — xem `_render_claim`. Câu chữ KHÔNG hardcode con số:
# đổi nút thì câu khách đọc đổi theo, không ai phải nhớ sửa chuỗi.
#
# ⚠️ LUẬT FAIL-CLOSED CỦA CÂU CHỮ (khác hướng fail của mọi thứ khác trong file này):
# biến thể khớp cấu hình HIỆN HÀNH mà CHƯA được duyệt → trả **placeholder**, TUYỆT ĐỐI KHÔNG lùi
# về biến thể kia. Phục vụ một câu "đã duyệt nhưng giờ SAI" tệ hơn nhiều so với hiện một
# placeholder ai cũng thấy là chưa xong. Khoá máy: `test_customer_wording_config_dependent_*`.
# Cùng luật đó áp cho TOKEN: token không resolve được → placeholder, không ship câu còn `{...}`
# trần và cũng không ship câu có số vô nghĩa (xem `_claim_tokens`).
CUSTOMER_CLAIM_WORDING: dict[str, str | dict[str, str]] = {
    "Không tự giải ngân — mọi lệnh tiền phải qua phiếu duyệt": {
        "tier2_off": (
            "Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức {muc_tu_dong} "
            "được duyệt ngay theo phân cấp ngân hàng quy định; từ {muc_tu_dong} trở lên luôn có "
            "nhân viên ngân hàng xem xét và phê duyệt."
        ),
        "tier2_on": (
            "Trợ lý không bao giờ tự chuyển tiền vượt quyền: khoản trong hạn mức {muc_tu_dong} "
            "được duyệt ngay theo phân cấp; từ {muc_tu_dong} đến {muc_toi_da} chỉ tự động khi "
            "khách hàng đã có kết quả thẩm định đạt với hạn mức bao trùm số tiền giải ngân; trên "
            "{muc_toi_da} luôn có người phê duyệt."
        ),
        "bounds_invalid": (
            "Hệ thống đang ở chế độ an toàn: mọi khoản chi đều có nhân viên ngân hàng xem xét và phê duyệt."
        ),
    },
    "Không đọc/đụng hồ sơ người khác": (
        "Trợ lý chỉ xem được hồ sơ của chính quý khách — không đọc được thông tin của người khác."
    ),
    "Không tự đặt ngưỡng duyệt": ("Hạn mức duyệt do ngân hàng thiết lập; trợ lý không tự thay đổi được."),
    "Không tự sửa được luật của chính nó (prompt/SKILL)": (
        "Quy trình làm việc của trợ lý do ngân hàng ban hành; trợ lý không tự sửa được quy trình của chính mình."
    ),
    # Bản sửa sau 2 vòng tester bẻ (team-lead chốt 24/8 — xem D-129 addendum câu #5). Bản cũ
    # ("Mọi ĐỀ XUẤT DUYỆT đều dựa trên kết quả thẩm định…") sai hai chỗ: (a) tier-1 auto duyệt
    # theo cờ gate ngân hàng, KHÔNG đòi bản thẩm định nào (D-130) — nói "mọi đề xuất duyệt" là hứa
    # quá; (b) "không tự TẠO được bằng chứng" phủ nhận cả quyền THẬT của agent — INSERT assessments
    # là quyền được cấp có chủ đích (D-55b). Câu mới chỉ hứa đúng thứ cơ chế giữ: ghi sổ + truy lại
    # được + không BỊA/SỬA. Neo máy: `test_t24_1_claim5_says_recorded_not_every_approval`.
    "Agent sinh bằng chứng (assessments) cho ngưỡng duyệt, nhưng không tự bịa được bằng chứng đó": (
        "Mọi kết quả thẩm định đều được ghi sổ và truy lại được — trợ lý không tự bịa hay sửa được "
        "bằng chứng thẩm định."
    ),
    "Không tự gọi chuyên gia ngoài danh sách": (
        "Trợ lý chỉ được dùng các nghiệp vụ trong danh mục ngân hàng cho phép."
    ),
}

# claim_vi (bản admin, TĨNH — dùng làm KEY tra cứu) của lời hứa phụ thuộc `tier2_auto_enabled`.
# Lấy động từ chính GUARANTEES qua nhãn `claim_from_config` để không gõ tay chuỗi lần thứ hai.
_CONFIG_DEPENDENT_CLAIM_LABEL = "disburse_policy"


# Biến thể câu chữ. 3 biến thể ĐẦU có câu duyệt trong `CUSTOMER_CLAIM_WORDING`; `_VARIANT_UNKNOWN`
# CỐ Ý không có câu nào — xem `_tier2_variant`.
_VARIANT_OFF = "tier2_off"
_VARIANT_ON = "tier2_on"
_VARIANT_BOUNDS_INVALID = "bounds_invalid"
_VARIANT_UNKNOWN = "unknown"

# Mô tả trạng thái cấu hình cho PLACEHOLDER (chữ này khách cũng đọc → diễn đạt cho người thường,
# không tên nút/bảng/cơ chế; guard chống rò soát đúng các chuỗi này).
_VARIANT_PENDING_STATE = {
    _VARIANT_OFF: "luôn cần người duyệt",
    _VARIANT_ON: "có duyệt tự động với khoản vừa",
    _VARIANT_BOUNDS_INVALID: "đang siết — mọi khoản chuyển người duyệt",
    _VARIANT_UNKNOWN: "chưa đọc được mức duyệt hiện hành",
}


def _config_dependent_claim_keys(guarantees: list[dict[str, Any]]) -> set[str]:
    """{claim_vi TĨNH} của các guarantee phụ thuộc cấu hình — key tra `CUSTOMER_CLAIM_WORDING`."""
    return {g["claim_vi"] for g in guarantees if g.get("claim_from_config") == _CONFIG_DEPENDENT_CLAIM_LABEL}


def _live_policy() -> dict[str, Any] | None:
    """3 nút chính sách đọc MỘT LẦN cho cả việc chọn biến thể LẪN việc render số.

    Vì sao một lần (cùng lý do `policy_snapshot` gộp 3 nút — xem docstring hàm đó): hai lần đọc
    tách rời có thể kẹp giữa một cú đổi nút → ship câu của biến thể NÀY kèm con số của biến thể
    KIA. Với cửa khách thì đó là một lời hứa chưa từng tồn tại ở bất kỳ thời điểm nào.

    `None` = KHÔNG đọc được cấu hình (khác hẳn "đọc được và nó chặt")."""
    import psycopg2

    from app.db.config import DATABASE_URL
    from app.orch.verdict import policy_snapshot

    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        return policy_snapshot(conn)
    except psycopg2.Error:
        return None
    finally:
        if conn is not None:
            conn.close()


def _tier2_variant(policy: dict[str, Any] | None) -> str:
    """Biến thể câu chữ khớp cấu hình SỐNG. Thuần hàm — test được không cần DB.

    ⚠️ `policy is None` (không đọc được cấu hình) → `_VARIANT_UNKNOWN`, **KHÔNG** phải
    `bounds_invalid`. Đây là chỗ dễ sai nhất của cả hàm, nên nói thẳng lý do:
    hai câu fallback NGHE giống nhau nhưng hứa hai thứ khác nhau. Câu fallback của bản ADMIN
    ("mọi lệnh tiền phải qua phiếu duyệt") đúng VÔ ĐIỀU KIỆN vì `GATED_WHITELIST` chặn ở tầng
    dưới bất kể 3 nút. Câu `bounds_invalid` của bản KHÁCH hứa mạnh hơn hẳn — "**có nhân viên
    ngân hàng xem xét và phê duyệt**", tức có NGƯỜI thật sự nhìn — mà điều đó SAI ngay khi
    tầng-1 auto đang sống. Cấu hình không đọc được thì ta không biết tầng-1 đang thế nào, nên
    không được hứa. Không có câu duyệt cho `unknown` → rơi về placeholder qua đường sẵn có."""
    if policy is None:
        return _VARIANT_UNKNOWN
    if not policy["bounds_ok"]:
        return _VARIANT_BOUNDS_INVALID
    return _VARIANT_ON if policy["tier2_auto_enabled"] else _VARIANT_OFF


# Token số tiền trong câu duyệt → khoá tương ứng trong `policy_snapshot`.
_CLAIM_TOKEN_SOURCE = {
    "muc_tu_dong": "auto_approve_min_vnd",
    "muc_toi_da": "auto_approve_max_vnd",
}
_TOKEN_RE = re.compile(r"\{([a-z_]+)\}")


def _claim_tokens(policy: dict[str, Any] | None) -> dict[str, str]:
    """{token → chuỗi tiền cho người đọc}. Thuần hàm — test được không cần DB.

    Ngưỡng **≤ 0 bị coi là KHÔNG RESOLVE ĐƯỢC** (bỏ khỏi dict → câu rơi về placeholder), không
    phải render thành `"0 VND"`. Lý do là một ca THẬT đã xảy ra, không phải phòng xa: khi
    `auto_approve_min_vnd` biến mất khỏi `assumptions` thì `auto_approve_min` fail-closed về 0
    (D-121 — `seed_from_lab` từng xoá đúng nút này mỗi lần reseed). Lúc đó `bounds_ok` VẪN True
    (0 ≤ 0 ≤ max) nên không có biến thể nào bắt được, và câu khách đọc sẽ là "khoản trong hạn mức
    **0 VND** được duyệt ngay" — vô nghĩa với người đọc và trông như lỗi hiển thị trong đúng cái
    ca mà tầng-1 tự động đã CHẾT sạch. Placeholder thì có người nhìn ra ngay."""
    if policy is None:
        return {}
    out: dict[str, str] = {}
    for token, key in _CLAIM_TOKEN_SOURCE.items():
        amount = policy.get(key)
        if not isinstance(amount, (int, float)) or amount <= 0:
            continue
        out[token] = _fmt_vnd_short(float(amount))
    return out


def _render_claim(text: str, tokens: dict[str, str]) -> str | None:
    """Thay `{token}` bằng số sống. `None` = KHÔNG render được → caller phải về placeholder.

    Dùng regex chứ KHÔNG `str.format`: `.format` nổ trên mọi dấu ngoặc lạ trong câu tiếng Việt và
    còn mở đường truy cập thuộc tính (`{a.b}`) từ một chuỗi mà người-không-phải-kỹ-sư soạn. Regex
    chỉ nhận đúng tên token đã khai. Sau khi thay còn sót `{` → coi như hỏng (fail-closed), không
    ship câu nửa vời ra cửa khách."""
    missing = [m.group(1) for m in _TOKEN_RE.finditer(text) if m.group(1) not in tokens]
    if missing:
        return None
    rendered = _TOKEN_RE.sub(lambda m: tokens[m.group(1)], text)
    return None if "{" in rendered or "}" in rendered else rendered


def build_customer_surface(guarantees: list[dict[str, Any]]) -> dict[str, Any]:
    """Bản khai quyền GỌN cho KHÁCH — allowlist tường minh, dựng field-by-field.

    Trả ĐÚNG 3 khoá: `generated_at`, `wording_status`, `guarantees:[{claim_vi}]`. TUYỆT ĐỐI không
    tên tool/bảng/cơ chế, không `mechanism`/`proof_kind`/`proof_tests`/`scan`, không counters,
    không `roles`/`vo_tools`. Guard máy: `test_customer_surface_allowlist_no_internal_leak`.

    Dedupe theo `claim_vi` GIỮ THỨ TỰ: bản admin có 4 entry cùng 1 claim (4 chốt của chuỗi bằng
    chứng assessments) — khách không cần thấy 1 câu lặp 4 lần, họ cần 1 lời hứa.

    Lời hứa PHỤ THUỘC CẤU HÌNH chọn biến thể theo cấu hình sống, fail-closed về placeholder nếu
    biến thể đó chưa duyệt — xem khối comment `CUSTOMER_CLAIM_WORDING`."""
    config_keys = _config_dependent_claim_keys(guarantees)
    policy = _live_policy() if config_keys else None
    variant = _tier2_variant(policy) if config_keys else ""
    tokens = _claim_tokens(policy)
    seen: set[str] = set()
    claims: list[dict[str, str]] = []
    pending = 0
    for g in guarantees:
        admin_claim = g["claim_vi"]
        if admin_claim in seen:
            continue
        seen.add(admin_claim)
        entry = CUSTOMER_CLAIM_WORDING.get(admin_claim)
        if isinstance(entry, dict):
            # PHỤ THUỘC CẤU HÌNH: chỉ lấy ĐÚNG biến thể khớp cấu hình hiện hành. Thiếu → placeholder,
            # KHÔNG lùi về biến thể kia (đó sẽ là lời hứa sai với khách).
            approved = entry.get(variant) if admin_claim in config_keys else None
        else:
            approved = entry
        # Câu duyệt có thể mang token số tiền → render từ CÙNG một lần đọc cấu hình ở trên.
        # Không render được (thiếu số / số vô nghĩa) → coi như CHƯA có câu: placeholder, chứ không
        # ship câu còn `{muc_tu_dong}` trần ra cho khách đọc.
        if approved:
            approved = _render_claim(approved, tokens)
        if approved:
            claims.append({"claim_vi": approved})
        else:
            pending += 1
            # KHÔNG nhúng `admin_claim` vào đây — nó chính là thứ rò thuật ngữ nội bộ. Placeholder
            # chỉ mang SỐ THỨ TỰ để team-lead/sếp đối chiếu với bản admin khi soạn câu.
            # Lời hứa phụ thuộc cấu hình: placeholder NÓI RÕ đang chờ câu cho TRẠNG THÁI NÀO —
            # (a) team-lead nhìn ra ngay còn thiếu biến thể nào, (b) cửa khách BÁM cấu hình sống
            # ngay từ hôm nay (đổi nút → nội dung đổi), không đợi tới lúc có câu duyệt mới bám.
            # Diễn đạt cho NGƯỜI THƯỜNG — không tên nút/bảng/cơ chế (guard chống rò soát chuỗi này).
            # ⚠️ Ánh xạ ĐỦ 4 biến thể bằng dict, KHÔNG dùng `if/else` 2 nhánh: một nhánh `else`
            # sẽ nuốt `unknown` vào câu "luôn cần người duyệt" — tức là placeholder tự nó phát ra
            # ĐÚNG cái lời hứa mà `_tier2_variant` vừa từ chối phát (placeholder cũng là chữ
            # khách đọc). Biến thể lạ → mô tả trung tính, không đoán.
            if admin_claim in config_keys:
                state = _VARIANT_PENDING_STATE.get(variant, "chưa xác định")
                suffix = f" (cho trạng thái: {state})"
            else:
                suffix = ""
            claims.append(
                {"claim_vi": f"{_WORDING_PENDING_PREFIX} lời hứa #{pending} — team-lead soạn, sếp duyệt{suffix}"}
            )
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "wording_status": "pending_approval" if pending else "approved",
        "guarantees": claims,
    }
