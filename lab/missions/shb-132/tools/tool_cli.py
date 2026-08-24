#!/usr/bin/env python3
"""tool_cli.py — bridge CLI cho agent test gọi tool thật (không cần MCP server).

  python3 tools/tool_cli.py list
  python3 tools/tool_cli.py <tool> '<json-args>'
  vd: python3 tools/tool_cli.py notes_search '{"query":"khó khăn dòng tiền","owner_id":"C005"}'

Gộp REGISTRY nghiệp vụ (credit/legal/customers/products/operations) + REGISTRY_RETRIEVAL.
DB mở read-only cho tool read; tool ghi (ops_disburse) mở rw.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from functions.credit import credit_assess, credit_cic_get                      # noqa: E402
from functions.customers import cust_get, cust_search                           # noqa: E402
from functions.legal import (legal_check_compliance, legal_check_docs,          # noqa: E402
                             legal_check_police, legal_classify_profile,
                             legal_verify_employment)
from functions.operations import ops_app_get, ops_disburse, ops_plan            # noqa: E402
from functions.products import product_list, product_suggest                    # noqa: E402
from functions.retrieval import REGISTRY_RETRIEVAL                              # noqa: E402

DB = pathlib.Path(__file__).resolve().parent.parent / "seed" / "shb-132.db"

REGISTRY = {
    "cust_search": cust_search, "cust_get": cust_get,
    "credit_assess": credit_assess, "credit_cic_get": credit_cic_get,
    "legal_check_docs": legal_check_docs, "legal_check_compliance": legal_check_compliance,
    "legal_check_police": legal_check_police, "legal_verify_employment": legal_verify_employment,
    "legal_classify_profile": legal_classify_profile,
    "product_list": product_list, "product_suggest": product_suggest,
    "ops_app_get": ops_app_get, "ops_plan": ops_plan, "ops_disburse": ops_disburse,
    **REGISTRY_RETRIEVAL,
}
WRITE_TOOLS = {"ops_disburse", "legal_classify_profile"}   # classify ghi assessments


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); return 0
    name = sys.argv[1]
    if name == "list":
        print(json.dumps(sorted(REGISTRY), ensure_ascii=False)); return 0
    if name not in REGISTRY:
        print(json.dumps({"code": "unknown_tool", "message": f"'{name}' không tồn tại",
                          "hint": "tool_cli.py list", "retryable": False}, ensure_ascii=False))
        return 1
    try:
        args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
        assert isinstance(args, dict)
    except Exception:
        print(json.dumps({"code": "bad_args", "message": "args phải là JSON object",
                          "hint": 'vd: \'{"q":"trần cho vay"}\'', "retryable": False},
                         ensure_ascii=False))
        return 1
    rw = name in WRITE_TOOLS
    conn = sqlite3.connect(DB if rw else f"file:{DB}?mode=ro", uri=not rw)
    conn.row_factory = sqlite3.Row
    try:
        out = REGISTRY[name](conn, **args)
        if rw:
            conn.commit()
    except (TypeError, ValueError, sqlite3.Error) as e:
        # QA 18/7 BUG-1: đồng bộ wrapper server.py — không để traceback trần ra agent
        out = {"code": "bad_type" if isinstance(e, (ValueError, sqlite3.Error)) else "bad_param",
               "message": f"{type(e).__name__}: {e}",
               "hint": "soát tên/kiểu tham số theo SCHEMAS", "retryable": False}
    finally:
        conn.close()
    print(json.dumps(out, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
