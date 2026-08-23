"""Cross-owner guard cho MỌI tool gated (T9-4 finding → D-91 generalize, money-adjacent) —
tách khỏi gated.py (PROD ≤400 LOC).

Ca creator = KHÁCH yêu cầu giải ngân hồ sơ của khách KHÁC → phiếu tạo bình thường, dưới ngưỡng
auto → khách A kích hoạt giải ngân hồ sơ khách B. VÁ: gated._gated_txn gọi cross_owner_refusal
TRƯỚC advisory-lock/4-step; refuse fail-closed nếu record không thuộc hồ sơ creator-khách.

D-91: TRƯỚC đây guard chỉ áp `if action == "disburse"` — lý do hoãn ("bảng applications chưa
tồn tại T12-2") đã hết hiệu lực (`ops_disburse`/`ops_my_applications`/`read_scope._owner_of` đều
đang query `applications`), nên `ops_disburse` đi thẳng qua KHÔNG ai kiểm owner. Sửa: khai báo
NGUỒN OWNER theo action (OWNER_SOURCE) thay vì vá thêm `if action == "..."` — tool gated MỚI
PHẢI thêm 1 dòng vào bảng này, nếu không `test_owner_source_covers_gated_whitelist` sẽ đỏ (chống
tái phát lỗ hổng y hệt cho tool gated thứ ba).
"""

from __future__ import annotations

import logging
from typing import Any

import psycopg2

log = logging.getLogger("orch.disburse_guard")

_NOT_YOUR_LOAN = {
    "code": "not_your_loan",
    "message": "Khoản vay không thuộc hồ sơ của quý khách",
    "hint": "Chỉ giải ngân khoản vay thuộc hồ sơ của chính mình. Kiểm lại mã khoản vay.",
    "retryable": False,
}

# D-91: payload RIÊNG cho đường application (KHÔNG gộp chung với _NOT_YOUR_LOAN — test cũ
# test_cross_owner_guard_t94.py neo cứng vào code 'not_your_loan' cho đường loans/disburse;
# gộp 1 code chung sẽ phá test đó).
_NOT_YOUR_APPLICATION = {
    "code": "not_your_application",
    "message": "Hồ sơ vay không thuộc hồ sơ của quý khách",
    "hint": "Chỉ giải ngân hồ sơ thuộc hồ sơ của chính mình. Kiểm lại mã hồ sơ.",
    "retryable": False,
}

# action gated → (bảng, cột khoá, tên arg mang khoá). Tool gated MỚI PHẢI thêm dòng ở đây —
# thiếu = test_owner_source_covers_gated_whitelist (test_ops_disburse_owner_scope.py) đỏ ngay,
# CHẶN MÁY thay vì trông chờ người nhớ thêm `if action == "..."` (đây chính là bug đã xảy ra).
OWNER_SOURCE: dict[str, tuple[str, str, str]] = {
    "disburse": ("loans", "loan_id", "loan_id"),
    "ops_disburse": ("applications", "id", "application_id"),
}


def _refusal_for(table: str) -> dict[str, Any]:
    """Payload REFUSE theo bảng nguồn owner — xem docstring _NOT_YOUR_APPLICATION vì sao tách."""
    return dict(_NOT_YOUR_APPLICATION) if table == "applications" else dict(_NOT_YOUR_LOAN)


def cross_owner_refusal(cur: Any, conv_id: str, action: str, args: dict[str, Any]) -> dict[str, Any] | None:
    """None = cho phép (ca bank HOẶC khách thao tác đúng record của mình); dict 4-field = REFUSE.

    Ca creator KHÁCH (users.role='customer') → owner_id của record (loans/applications, theo
    OWNER_SOURCE[action]) PHẢI == creator.owner_id. fail-closed: creator owner NULL / action
    không khai trong OWNER_SOURCE / key arg thiếu-rỗng / record không tồn tại-hoặc-khác-owner /
    lookup lỗi → refuse (money-adjacent, T9-4). Ca creator BANK (admin/user/ca cũ không map
    user) → None (qua — bank thao tác hộ mọi khách, KHÔNG phụ thuộc action có khai OWNER_SOURCE
    hay không — luôn PASS trước tiên). Dùng CÙNG cur gated (đọc TRƯỚC mọi write — refuse
    rollback sạch, không poison tx).

    KHÔNG dùng chung `read_scope._creator_customer_owner` (resolve creator GIỐNG hệt logic dưới
    đây) dù trùng logic — read_scope dùng `pg_conn` riêng từ pool (đường non-gated), hàm này
    dùng `cur` của TX GATED (SAME tx, SAME lock) — gộp sẽ kéo conn ngoài tx gated ra khỏi
    transaction boundary (vỡ invariant 1-conn-1-tx của _gated_txn). 2 bản riêng, cố ý."""
    try:
        cur.execute(
            "SELECT u.role, u.owner_id FROM conversations c JOIN users u ON c.user_id=u.username WHERE c.id::text=%s",
            (conv_id,),
        )
        row = cur.fetchone()
        # creator không phải khách (bank / ca cũ không resolve user) → PASS mọi action, kể cả
        # action lạ chưa khai OWNER_SOURCE (bank thao tác hộ mọi khách — 0 đổi hành vi).
        # Note (architect): no-resolving-conv → coi như bank/pass — khớp _customer_prompt_block JOIN.
        if not row or row["role"] != "customer":
            return None
        creator_owner = row["owner_id"]

        src = OWNER_SOURCE.get(action)
        if src is None:
            # KHÔNG nên xảy ra (test chống tái phát chặn máy) — nhưng ca khách + action lạ →
            # fail-closed mặc định money-path, KHÔNG suy đoán bảng nào để trả payload cụ thể.
            log.warning(
                "cross_owner_refusal: action '%s' không có trong OWNER_SOURCE — refuse fail-closed (ca khách)",
                action,
            )
            return dict(_NOT_YOUR_LOAN)
        table, key_col, arg_name = src

        if not creator_owner:  # khách CHƯA có hồ sơ mà đòi thao tác → fail-closed
            return _refusal_for(table)

        key = args.get(arg_name)
        if not key:  # arg khoá thiếu/None/rỗng → refuse (không suy đoán)
            return _refusal_for(table)

        cur.execute(f"SELECT owner_id FROM {table} WHERE {key_col}=%s", (key,))  # noqa: S608 — table/key_col hằng nội bộ OWNER_SOURCE
        rrow = cur.fetchone()
        if not rrow or not rrow["owner_id"] or rrow["owner_id"] != creator_owner:
            # record không tồn tại / owner_id NULL / khác owner → refuse (KHÔNG "không tìm thấy nên cho qua")
            return _refusal_for(table)
        return None  # khách thao tác đúng record của mình → cho qua
    except psycopg2.Error as e:
        log.warning("cross-owner guard lỗi conv=%s action=%s → refuse fail-closed: %s", conv_id, action, e)
        return dict(_NOT_YOUR_LOAN)
