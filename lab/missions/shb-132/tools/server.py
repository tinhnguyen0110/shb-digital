"""Tool server — mission shb-132. Chuẩn 01-tool 10-trụ: MỘT envelope cả server ·
server-tính-hết · honest (null+reason, asOf) · hint=action-kế · version tự khai /health.
Namespace prefix theo phòng ban: cust_/credit_/legal_/product_/ops_ (tool mọc theo từng con).

Chạy: cd mission/tools && DATA_DB=../seed/shb-132.db PORT=8954 python3 server.py
Cửa:  POST /call {name,args} · GET /tools · GET /health
"""
from __future__ import annotations

import hashlib
import inspect
import os
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from functions.credit import credit_assess, credit_cic_get
from functions.legal import (legal_check_compliance, legal_check_docs, legal_check_police,
                             legal_classify_profile, legal_verify_employment)
from functions.customers import cust_get, cust_search
from functions.operations import ops_app_get, ops_disburse, ops_plan
from functions.products import product_list, product_suggest
from functions.retrieval import ANNOTATIONS_RETRIEVAL, REGISTRY_RETRIEVAL, SCHEMAS_RETRIEVAL

DB_PATH = os.environ.get("DATA_DB", "../seed/shb-132.db")


def _sha6(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()[:6]


def _dir_sha6(root: Path) -> str:
    parts = []
    for f in sorted(root.rglob("*.py"), key=lambda p: str(p.relative_to(root))):
        if "__pycache__" in f.parts:
            continue
        parts.append(str(f.relative_to(root)).encode())
        parts.append(f.read_bytes())
    return _sha6(b"".join(parts))


CODE_VERSION = _dir_sha6(Path(__file__).resolve().parent)


def world_version() -> str:
    p = Path(DB_PATH)
    return _sha6(p.read_bytes()) if p.exists() else "______"


def _conn(rw: bool = False) -> sqlite3.Connection:
    # mặc định read-only; rw CHỈ cấp cho tool trong WRITE_TOOLS (QĐ-L2: classify ghi sổ assessments)
    c = sqlite3.connect(DB_PATH) if rw else sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


REGISTRY = {
    "cust_search": cust_search,
    "cust_get": cust_get,
    "credit_assess": credit_assess,
    "credit_cic_get": credit_cic_get,
    "legal_check_docs": legal_check_docs,
    "legal_check_compliance": legal_check_compliance,
    "legal_check_police": legal_check_police,
    "legal_verify_employment": legal_verify_employment,
    "legal_classify_profile": legal_classify_profile,
    "product_list": product_list,
    "product_suggest": product_suggest,
    "ops_app_get": ops_app_get,
    "ops_plan": ops_plan,
    "ops_disburse": ops_disburse,
}
# retrieval 4 tầng (18/7): wiki_lookup/search/related_docs + notes_search + legal_related_exposure
REGISTRY.update(REGISTRY_RETRIEVAL)

WRITE_TOOLS = {"legal_classify_profile", "ops_disburse"}

# annotations chuẩn MCP (Trụ 8) — harness đặt policy máy-đọc
ANNOTATIONS = {
    "cust_search": {"readOnlyHint": True},
    "cust_get": {"readOnlyHint": True},
    "credit_assess": {"readOnlyHint": True},
    "credit_cic_get": {"readOnlyHint": True},
    "legal_check_docs": {"readOnlyHint": True},
    "legal_check_compliance": {"readOnlyHint": True},
    "legal_check_police": {"readOnlyHint": True},
    "legal_verify_employment": {"readOnlyHint": True},
    "legal_classify_profile": {"readOnlyHint": False, "idempotentHint": False},
    "product_list": {"readOnlyHint": True},
    "product_suggest": {"readOnlyHint": True},
    "ops_app_get": {"readOnlyHint": True},
    "ops_plan": {"readOnlyHint": True},
    "ops_disburse": {"readOnlyHint": False, "idempotentHint": False},
}
ANNOTATIONS.update(ANNOTATIONS_RETRIEVAL)

SCHEMAS: dict[str, Any] = {
    "cust_search": {
        "mô tả": ("Tìm khách cá nhân + doanh nghiệp theo TÊN (một phần cũng được). Trả LEAN"
                  " {items[{id,kind,name,...}]} — hồ sơ đầy đủ dùng cust_get(id). Nhiều kết quả"
                  " trùng/gần tên → HỎI người dùng, KHÔNG tự chọn. Read-only."),
        "params": {
            "q": {"type": "str", "required": True, "desc": "tên khách/DN, vd 'Văn A' hoặc 'Minh Phát'"},
            "limit": {"type": "int", "default": 5, "max": 20},
        }},
    "cust_get": {
        "mô tả": ("Hồ sơ đầy đủ MỘT khách/DN theo id: profile + khoản vay + TÀI SẢN (collaterals — lấy"
                  " id ở đây cho credit_assess vay thế chấp). Server ĐÃ TÍNH tổng dư nợ + tổng trả/tháng"
                  " — dùng thẳng, KHÔNG tự cộng. KHÔNG có DSCR — muốn DSCR/khả-năng-trả (kể cả không"
                  " vay thêm) → credit_assess. Read-only."),
        "params": {"id": {"type": "str", "required": True, "desc": "id từ cust_search, vd 'C007'/'B003'"}}},
    "credit_assess": {
        "mô tả": ("THẨM ĐỊNH TRỌN GÓI + là tool DUY NHẤT trả DSCR: server tính DSCR + LTV + CIC + tổng"
                  " nợ + so ngưỡng → verdict (eligible/ineligible/needs_info/info_only) + reasons +"
                  " missing, kèm inputs + assumptions để truy vết. loan_amount_vnd=0 = đánh giá HIỆN"
                  " TRẠNG (vẫn ra DSCR hiện tại). Vay THẾ CHẤP phải truyền collateral_id (lấy từ"
                  " cust_get) để có LTV. CẤM tự tính lại các số này. Read-only."),
        "params": {
            "owner_id": {"type": "str", "required": True, "desc": "id khách/DN, vd 'C007'/'B003'"},
            "loan_amount_vnd": {"type": "float", "default": 0, "desc": "số tiền muốn vay (VND), vd 500000000"},
            "collateral_id": {"type": "str", "default": None, "desc": "id tài sản thế chấp (nếu vay thế chấp)"},
            "loan_type": {"type": "str", "values": ["consumer", "secured"], "default": None,
                          "desc": "loại vay — bỏ trống server tự suy: có collateral=secured, không=consumer"},
            "term_months": {"type": "int", "default": None,
                            "desc": "kỳ hạn tháng — bỏ trống dùng chuẩn theo loại (consumer 60 / secured 180)"},
            "income_override_vnd": {"type": "float", "default": None,
                                    "desc": "lương XÁC MINH từ Legal (vòng lặp lương-lệch) — chỉ truyền khi Legal flag income_mismatch; bỏ trống dùng lương kê khai"},
        }},
    "legal_check_docs": {
        "mô tả": ("PHÁP LÝ GIẤY TỜ 2 tầng: giấy nhân thân owner (so danh mục bắt buộc theo loại vay)"
                  " + giấy/pháp-lý tài sản (tranh chấp, quy hoạch). Server đối chiếu danh mục, trả"
                  " verdict clear/needs_docs/blocked + checklist missing. KHÔNG chấm DSCR/khả-năng-trả"
                  " (việc credit_assess) — 2 tool bổ nhau, không thay nhau. Read-only."),
        "params": {
            "owner_id": {"type": "str", "required": True, "desc": "id khách/DN, vd 'C013'"},
            "loan_type": {"type": "str", "values": ["consumer", "secured"], "default": "consumer",
                          "desc": "loại vay — quyết danh mục giấy bắt buộc"},
            "collateral_id": {"type": "str", "default": None,
                              "desc": "id tài sản (vay thế chấp) — check thêm pháp lý tài sản"},
        }},
    "legal_check_compliance": {
        "mô tả": ("MỤC ĐÍCH VAY hợp pháp không — server tra danh mục hạn chế: banned (từ chối)/"
                  "conditional (kèm điều kiện)/not_restricted. KHÔNG check giấy tờ (legal_check_docs)."
                  " Read-only."),
        "params": {
            "owner_id": {"type": "str", "required": True, "desc": "id khách/DN"},
            "purpose_code": {"type": "str", "required": True,
                             "desc": "mã mục đích vay, vd 'business_expansion'/'bds_speculation'"},
        }},
    "legal_check_police": {
        "mô tả": ("TRA CỔNG BỘ CÔNG AN (mock) — 2 tầng trong 1 call: ①NHÂN THÂN bank-khai vs"
                  " công-an-giữ, khớp/lệch TỪNG trường ②TIỀN ÁN/đang-điều-tra + loại án. KHÔNG check"
                  " giấy tờ đủ/thiếu (legal_check_docs) · KHÔNG tra CIC (credit_cic_get) — 3 nguồn"
                  " bổ nhau. Không có bản ghi → nói rõ 'chưa xác minh được', cấm suy đoán. Read-only."),
        "params": {"owner_id": {"type": "str", "required": True, "desc": "id khách/DN, vd 'C013'"}}},
    "legal_verify_employment": {
        "mô tả": ("XÁC MINH VIỆC LÀM + LƯƠNG THỰC: server so lương XÁC MINH vs KÊ KHAI → chênh % +"
                  " cờ vượt ngưỡng. Lệch vượt ngưỡng → BÁO điều phối đề nghị Credit tính lại DSCR"
                  " bằng verified_income — tool này KHÔNG tính DSCR (việc credit_assess). DN thường"
                  " không có bản ghi → nói rõ 'chưa xác minh'. Read-only."),
        "params": {"owner_id": {"type": "str", "required": True, "desc": "id khách/DN"}}},
    "legal_classify_profile": {
        "mô tả": ("⭐ CHỐT CUỐI thẩm định pháp lý — GỌI SAU CÙNG khi đã nắm ca (owner + số tiền):"
                  " server tự chạy TRỌN 3 trụ (công an + CIC + lương) + giấy tờ + mục đích + tín dụng"
                  " → LANE green/yellow/red + DECISION (auto_approve_eligible / human_review_required /"
                  " human_approval_required / reject_recommended) theo phân cấp thẩm quyền, và GHI SỔ"
                  " assessments (tool GHI DB duy nhất — không read-only, mỗi call thêm 1 bản ghi)."
                  " Agent CẤM tự phán lane/quyết duyệt — trích nguyên văn lane + decision + criteria."
                  " LƯU Ý: khoản vay DOANH NGHIỆP (B0xx) không bao giờ auto — luôn qua người duyệt"
                  " (hệ chưa có xác minh BCTC; tiêu chí employment ghi rõ điều này)."),
        "params": {
            "owner_id": {"type": "str", "required": True, "desc": "id khách/DN"},
            "loan_amount_vnd": {"type": "float", "required": True, "desc": "số tiền vay của ca (>0)"},
            "loan_type": {"type": "str", "values": ["consumer", "secured"], "default": None,
                          "desc": "bỏ trống server suy: có collateral=secured"},
            "collateral_id": {"type": "str", "default": None, "desc": "id tài sản nếu vay thế chấp"},
            "purpose_code": {"type": "str", "default": None,
                             "desc": "mã mục đích vay nếu ca có nêu — server check compliance luôn"},
        }},
    "ops_app_get": {
        "mô tả": ("HỒ SƠ VẬN HÀNH một application: trạng thái pipeline + 4 cổng (credit/legal/"
                  "người-ký/thủ-tục) + biên nhận đã có + blockers server-tính. KHÔNG trả lộ-trình-"
                  "việc-kế (ops_plan) · KHÔNG giải ngân (ops_disburse). Read-only."),
        "params": {"application_id": {"type": "str", "required": True, "desc": "vd 'APP01'"}}},
    "ops_plan": {
        "mô tả": ("LỘ TRÌNH còn lại tới giải ngân — server tính blockers + remainingSteps +"
                  " nextAction từ 4 cổng. Trích nguyên văn, cấm tự chế lộ trình. Read-only."),
        "params": {"application_id": {"type": "str", "required": True, "desc": "vd 'APP02'"}}},
    "ops_disburse": {
        "mô tả": ("⭐ GIẢI NGÂN (tool GHI + GATE — không read-only): server verify TRỌN điều kiện"
                  " (credit_ok + legal_ok + người-ký-xong + thủ-tục-done + số-tiền-khớp-hồ-sơ +"
                  " chưa-từng-giải-ngân) — thiếu 1 cổng là CHẶN kèm blockers, KHÔNG lách được"
                  " bằng lời. Đủ → ghi sổ + biên nhận. Agent chỉ THI HÀNH khi được yêu cầu giải"
                  " ngân; không tự ý gọi khi chỉ được hỏi trạng thái."),
        "params": {
            "application_id": {"type": "str", "required": True, "desc": "hồ sơ cần giải ngân"},
            "amount_vnd": {"type": "float", "required": True,
                           "desc": "số tiền — PHẢI khớp đúng loan_amount_vnd của hồ sơ"},
            "beneficiary": {"type": "str", "default": None,
                            "desc": "bên thụ hưởng — bỏ trống = chủ hồ sơ"},
        }},
    "product_list": {
        "mô tả": ("CATALOG gói vay (lean): tên/lãi/kỳ hạn/khoảng tiền/phí/status — kèm cả gói HẾT"
                  " HIỆU LỰC (status=expired, không chào khách). KHÔNG match hồ sơ — khách cụ thể"
                  " hợp gói nào → product_suggest. Read-only."),
        "params": {
            "loan_type": {"type": "str", "values": ["consumer", "secured", "business"],
                          "default": None, "desc": "lọc theo loại — bỏ trống lấy tất"},
            "segment": {"type": "str", "values": ["mass", "vip", "staff"], "default": None,
                        "desc": "lọc gói mở cho segment này"},
        }},
    "product_suggest": {
        "mô tả": ("GỢI Ý GÓI THEO HỒ SƠ THẬT — server match TỪNG gói active với hồ sơ trong DB"
                  " (loại khách, khoảng tiền, thu nhập tối thiểu, CIC, segment) → eligible +"
                  " ineligible(kèm lý do) + recommended (rate thấp nhất). CẤM tự phán hợp gói,"
                  " CẤM chế lãi riêng. Đây là HỢP GÓI — KHÔNG phải duyệt vay (khả-năng-trả:"
                  " credit_assess · pháp lý: legal_*). loan_amount_vnd=0 = tư vấn tổng quát."
                  " Read-only."),
        "params": {
            "owner_id": {"type": "str", "required": True, "desc": "id khách/DN, vd 'C004'/'B001'"},
            "loan_amount_vnd": {"type": "float", "default": 0, "desc": "số tiền muốn vay (VND); 0 = bỏ lọc số tiền"},
            "loan_type": {"type": "str", "values": ["consumer", "secured", "business"],
                          "default": None, "desc": "bỏ trống: cá nhân xét consumer+secured, DN xét business"},
        }},
    "credit_cic_get": {
        "mô tả": ("Tra cứu CIC (lịch sử tín dụng) MỘT khách/DN: nhóm nợ 1-5 + ghi chú. Nhóm ≥3 = nợ xấu."
                  " Không có bản ghi → nói rõ 'chưa có bản ghi', KHÔNG suy đoán nhóm. Read-only."),
        "params": {"owner_id": {"type": "str", "required": True, "desc": "id khách/DN"}}},
}
SCHEMAS.update(SCHEMAS_RETRIEVAL)

app = FastAPI(title="shb-132 tools")


class Call(BaseModel):
    name: str
    args: dict[str, Any] = {}


@app.post("/call")
def call(body: Call):
    fn = REGISTRY.get(body.name)
    if fn is None:
        return {"code": "unknown_tool", "message": f"tool '{body.name}' không tồn tại",
                "hint": f"tools hiện có: {sorted(REGISTRY)}", "retryable": False}
    conn = _conn(rw=body.name in WRITE_TOOLS)
    try:
        sig = inspect.signature(fn)
        kwargs = {k: v for k, v in body.args.items() if k in sig.parameters}
        required = [p.name for p in sig.parameters.values()
                    if p.default is inspect.Parameter.empty and p.name != "conn"]
        lack = [r for r in required if r not in kwargs]
        if lack:
            return {"code": "missing_param", "message": f"thiếu tham số bắt buộc: {lack}",
                    "hint": f"schema: {SCHEMAS.get(body.name, {}).get('params')}", "retryable": True}
        return fn(conn, **kwargs)
    except sqlite3.Error as e:
        return {"code": "db_error", "message": str(e),
                "hint": "DB có thể chưa seed — kiểm GET /health (world_version). Báo orchestrator nếu lặp.",
                "retryable": True}
    except (TypeError, ValueError) as e:
        # F3 (audit): sai kiểu param phải là error 4-field, không được 500 traceback trần
        return {"code": "bad_type", "message": f"tham số sai kiểu: {e}",
                "hint": f"schema: {SCHEMAS.get(body.name, {}).get('params')}", "retryable": False}
    except Exception as e:  # noqa: BLE001 — cửa cuối: agent không bao giờ được thấy traceback
        return {"code": "tool_error", "message": str(e)[:200],
                "hint": "Lỗi nội bộ tool — thử lại 1 lần; lặp thì báo orchestrator.", "retryable": True}
    finally:
        conn.close()


@app.get("/tools")
def tools():
    # DICT {name: meta} — convention bridge core (schemas.items()); LIST sẽ nổ AttributeError
    return {"tools": {n: {**SCHEMAS.get(n, {}), "annotations": ANNOTATIONS.get(n, {})}
                      for n in sorted(REGISTRY)}}


@app.get("/health")
def health():
    return {"ok": Path(DB_PATH).exists(), "db": DB_PATH, "code_version": CODE_VERSION,
            "world_version": world_version(), "tools": sorted(REGISTRY)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8954")))
