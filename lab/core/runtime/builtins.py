"""CORE BUILTIN TOOLS — mission opts in via config `student.builtin_tools: [calc]` (Phase B #1).

calc was born in the bank mission (12/7, boss: "every computation has a proper function; the LLM is
never a calculator") and got promoted to core because EVERY mission needs pure arithmetic on sourced
numbers. Messages render per the mission's language pack (vi default — bank byte-compatible; en for
_smoke-en). Policy math (DTI, fees) stays in mission tool-servers: formulas are POLICY, not core.
"""
from __future__ import annotations

import re
from typing import Any

_CALC_FUNCS = {"round": round, "abs": abs, "min": min, "max": max, "sum": sum}
_CALC_FUNC_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CALC_ALLOWED = re.compile(r"^[\d\s+\-*/%().,]*$")

_MSG = {
    "vi": {
        "missing": {"lỗi": "THIẾU_BIỂU_THỨC", "vì sao": "expression rỗng.",
                    "làm gì tiếp": "Truyền expression = 1 biểu thức số học, vd '350000000 - 180000000'."},
        "bad_name": lambda names: {"lỗi": "KÝ_TỰ_LẠ", "vì sao": f"Tên không cho phép: {names}.",
                                   "làm gì tiếp": f"Chỉ số học + hàm {sorted(_CALC_FUNCS)}. Không biến/import/nhiều dòng."},
        "bad_char": {"lỗi": "KÝ_TỰ_LẠ", "vì sao": "Có ký tự ngoài số học cho phép.",
                     "làm gì tiếp": "Chỉ dùng số và + - * / % ( ) . cùng hàm round/abs/min/max/sum."},
        "div0": {"lỗi": "CHIA_CHO_0", "vì sao": "Biểu thức chia cho 0.",
                 "làm gì tiếp": "Kiểm mẫu số trước khi chia."},
        "syntax": lambda e: {"lỗi": "BIỂU_THỨC_SAI", "vì sao": f"{e.__class__.__name__}: {e}",
                             "làm gì tiếp": "Sửa cú pháp biểu thức, vd cân ngoặc; không trả kết quả bừa."},
        "not_num": lambda t: {"lỗi": "KHÔNG_RA_SỐ", "vì sao": f"Kết quả không phải số ({t}).",
                              "làm gì tiếp": "Biểu thức phải cho ra 1 con số."},
        "ok": lambda expr, result, read: {"biểu thức": expr, "kết quả": result, "kết quả (đọc)": read,
                                          "lưu ý": "kết quả tính bằng máy — dùng nguyên văn, không tự nhẩm lại"},
        "desc": ("Máy tính cho MỌI phép số học trên các số đã lấy từ tool khác. BẮT BUỘC dùng khi "
                 "cần cộng/trừ/nhân/chia/% — KHÔNG BAO GIỜ tự nhẩm. Truyền 1 biểu thức Python thuần "
                 "(vd '350000000 - 180000000', '(28-22)/22*100', 'round(800000000*0.052*6/12)'). "
                 "Hàm dùng được: round/abs/min/max/sum. Không biến/import/nhiều dòng."),
        "param_desc": "MỘT biểu thức số học, vd '27500000 + 120000000 + 45000000'",
    },
    "en": {
        "missing": {"error": "MISSING_EXPRESSION", "why": "expression is empty.",
                    "next": "Pass expression = one arithmetic expression, e.g. '350000 - 180000'."},
        "bad_name": lambda names: {"error": "ILLEGAL_TOKEN", "why": f"Disallowed names: {names}.",
                                   "next": f"Arithmetic only + functions {sorted(_CALC_FUNCS)}. No variables/imports/multiline."},
        "bad_char": {"error": "ILLEGAL_TOKEN", "why": "Characters outside allowed arithmetic.",
                     "next": "Use digits and + - * / % ( ) . plus round/abs/min/max/sum."},
        "div0": {"error": "DIV_BY_ZERO", "why": "Expression divides by zero.",
                 "next": "Check the denominator before dividing."},
        "syntax": lambda e: {"error": "BAD_EXPRESSION", "why": f"{e.__class__.__name__}: {e}",
                             "next": "Fix the expression syntax (balance parentheses); do not guess a result."},
        "not_num": lambda t: {"error": "NOT_A_NUMBER", "why": f"Result is not a number ({t}).",
                              "next": "The expression must evaluate to one number."},
        "ok": lambda expr, result, read: {"expression": expr, "result": result, "result (read)": read,
                                          "note": "machine-computed — use verbatim, never re-derive mentally"},
        "desc": ("Calculator for ALL arithmetic on numbers already sourced from other tools. MUST be "
                 "used for any add/subtract/multiply/divide/% — NEVER compute mentally. Pass one plain "
                 "Python expression (e.g. '350000 - 180000', '(28-22)/22*100'). Allowed functions: "
                 "round/abs/min/max/sum. No variables/imports/multiline."),
        "param_desc": "ONE arithmetic expression, e.g. '27500 + 120000 + 45000'",
    },
}


def _fmt_num(n: Any) -> str:
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    if isinstance(n, int):
        return f"{n:,}".replace(",", ".")
    return (f"{n:,.4f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")
            .rstrip("0").rstrip(","))


def calc(args: dict[str, Any], language: str = "vi") -> dict[str, Any]:
    m = _MSG.get(language) or _MSG["vi"]
    expr = str(args.get("expression", "")).strip()
    if not expr:
        return m["missing"]
    # strip whitelisted function names first, then scan remaining chars — blocks stray names/keywords
    stripped = _CALC_FUNC_RE.sub("", expr)
    bad_names = [x for x in _CALC_FUNC_RE.findall(expr) if x not in _CALC_FUNCS]
    if bad_names:
        return m["bad_name"](bad_names)
    if not _CALC_ALLOWED.match(stripped):
        return m["bad_char"]
    try:
        result = eval(expr, {"__builtins__": {}}, dict(_CALC_FUNCS))  # noqa: S307 — char+name gated
    except ZeroDivisionError:
        return m["div0"]
    except Exception as e:
        return m["syntax"](e)
    if not isinstance(result, (int, float)) or isinstance(result, bool):
        return m["not_num"](type(result).__name__)
    return m["ok"](expr, result, _fmt_num(result))


def builtin_specs(names: list[str], language: str = "vi") -> list[dict[str, Any]]:
    """Specs for the bridge: [{name, description, input_schema, handler(args)->dict}]. Unknown names
    raise loudly — a typo in config must not silently drop a tool."""
    m = _MSG.get(language) or _MSG["vi"]
    registry = {
        "calc": {
            "name": "calc",
            "description": m["desc"],
            "input_schema": {"type": "object",
                             "properties": {"expression": {"type": "string", "description": m["param_desc"]}},
                             "required": ["expression"]},
            "handler": lambda args: calc(args, language),
        },
    }
    unknown = [n for n in names if n not in registry]
    if unknown:
        raise KeyError(f"unknown builtin_tools {unknown} — available: {sorted(registry)}")
    return [registry[n] for n in names]
