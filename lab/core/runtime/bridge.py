"""DYNAMIC @tool bridge: GET /tools of any tool-server → SDK MCP tools. Mission-agnostic.

Single-source contract: the tool-server (:8950…) is the only SOURCE — the bridge only translates the
schema + forwards calls, and LOGS every call/result by code (a machine trace, not self-reported).
"""
from __future__ import annotations

import json
import time
from typing import Any

import httpx
from claude_agent_sdk import create_sdk_mcp_server, tool

_JSON_TYPES = {"str": "string", "int": "integer", "bool": "boolean", "float": "number",
               "enum": "string", "list[str]": "array"}

# NAMESPACE tách CHUNG/RIÊNG (14/7, sếp + pattern DevCrew functions/common vs functions/<team>):
# - MCP_NS "tools": tool NGHIỆP VỤ RIÊNG của mission (từ tool-server mission). Đổi từ "crm" cũ (nhãn
#   sai cho mọi mission không phải bank). Không lẫn giữa mission (mỗi phiên 1 server); đây chỉ là nhãn.
# - CORE_NS "common": tool CHUNG core cấp mọi mission — calc (builtin) + nop_phieu_phan_hoi (phiếu
#   harness). Trước nhét chung "crm" (sai kép: không phải crm, không phải business). Tách để audit/log
#   ĐỌC RA cái nào business-mission vs cái nào harness-chung.
MCP_NS = "tools"
CORE_NS = "common"


def _schema_to_input(params: dict[str, Any]) -> dict[str, Any]:
    """FULL JSON Schema — not the SDK's {name: type} dict form, because that declares EVERY param as
    required (bug 11/7: 'leave blank = any type' in the description but the schema forced it → the
    model got stuck 2 SAI_ENUM beats then called 4× instead of 1). required/enum/default must live
    INSIDE the schema."""
    props: dict[str, Any] = {}
    required: list[str] = []
    for name, meta in params.items():
        t = meta.get("type", "str")
        p: dict[str, Any] = {"type": _JSON_TYPES.get(t, "string")}
        if t == "list[str]":
            p["items"] = {"type": "string"}
            if meta.get("values"):
                p["items"]["enum"] = meta["values"]   # enum của PHẦN TỬ (vd fields hợp lệ)
        elif meta.get("values"):
            p["enum"] = meta["values"]
            # type PHẢI khớp kiểu của values, nếu không schema bất khả (14/7: tier values [1,2,3]
            # integer nhưng type=enum→"string" → {type:string, enum:[1,2,3]} → SDK reject MỌI tool_use
            # trước handler, model kẹt retry rồi bỏ. Bank không dính vì enum bank toàn string. Cart tier
            # là enum-INTEGER đầu tiên của hệ → lộ bug core. Suy type từ phần tử values.
            if all(isinstance(v, bool) for v in meta["values"]):
                p["type"] = "boolean"
            elif all(isinstance(v, int) for v in meta["values"]):
                p["type"] = "integer"
            elif all(isinstance(v, (int, float)) for v in meta["values"]):
                p["type"] = "number"
            else:
                p["type"] = "string"
        desc = meta.get("desc", "")
        if meta.get("default") is not None:
            desc = f"{desc} (default {meta['default']})".strip()
        if not meta.get("required"):
            desc = f"{desc} — optional, bỏ qua được".strip(" —")
        if desc:
            p["description"] = desc
        props[name] = p
        if meta.get("required"):
            required.append(name)
    return {"type": "object", "properties": props, "required": required}


def _describe(meta: dict[str, Any]) -> str:
    lines = [meta.get("mô tả", "")]
    for name, p in meta.get("params", {}).items():
        bits = [p.get("type", "str")]
        if p.get("required"):
            bits.append("BẮT BUỘC")
        if p.get("default") is not None:
            bits.append(f"default {p['default']}")
        if p.get("values"):
            bits.append(f"enum {p['values']}")
        if p.get("max"):
            bits.append(f"max {p['max']}")
        desc = f" — {p['desc']}" if p.get("desc") else ""
        lines.append(f"- {name} ({', '.join(bits)}){desc}")
    return "\n".join(lines)


# API NOTE: property KEYS of an input schema MUST be ASCII (^[a-zA-Z0-9_.-]) — 400 bug on 11/7.
# Vietnamese values/desc with diacritics are fine.
_FEEDBACK_SCHEMA = {
    # FORM v2 (boss decision 12/7): MULTIPLE-CHOICE-IFIED — aggregate = counting closed answers,
    # text is only a drill-down note. Closed questions also fabricate less than write-a-paragraph ones.
    "type": "object",
    "properties": {
        "danh_gia_output_tool": {
            "type": "array",
            "description": "MỖI tool đã gọi trong bài = 1 mục",
            "items": {"type": "object", "properties": {
                "ten": {"type": "string", "description": "tên tool ĐÃ GỌI trong bài"},
                "output": {"type": "string", "enum": ["thiếu", "đủ", "thừa"],
                           "description": "thiếu = phải gọi thêm/tự bù mới đủ · thừa = dư thông tin làm loãng"},
                "hieu_ngay": {"type": "string", "enum": ["có", "không"],
                              "description": "đọc result hiểu liền? 'không' = phải đoán nghĩa cột/nhãn"},
                "ghi_chu": {"type": "string", "description": "≤1 câu, CHỈ khi có gì đáng nói — cụ thể trường gì"}},
                "required": ["ten", "output", "hieu_ngay"]}},
        "can_tool_moi": {"type": "string", "enum": ["có", "không"]},
        "ten_tool_moi_va_lam_gi": {"type": "string",
                                   "description": "CHỈ điền khi can_tool_moi='có': tên + 1 câu nó làm gì"},
        "phai_tu_xu_tay": {"type": "string", "enum": ["có", "không"],
                           "description": "'có' = trong bài phải TỰ tính/ghép/suy thứ lẽ ra tool nên làm sẵn"},
        "tu_xu_tay_mo_ta": {"type": "string", "description": "CHỈ điền khi phai_tu_xu_tay='có': ≤1 câu"},
        "skill_vuong": {"type": "string", "enum": ["có", "không"],
                        "description": "'có' = có luật/hướng dẫn mơ hồ hoặc thiếu khi làm bài"},
        "skill_vuong_mo_ta": {"type": "string", "description": "CHỈ điền khi skill_vuong='có': ≤1 câu"},
        "muc_tu_tin": {"type": "string", "enum": ["cao", "vừa", "thấp"]},
        "vi_sao_neu_thap": {"type": "string"},
    },
    "required": ["danh_gia_output_tool", "can_tool_moi", "phai_tu_xu_tay",
                 "skill_vuong", "muc_tu_tin"],
}


def build_bridge(tool_server_url: str, log_event, on_feedback=None,
                 builtins: list[str] | None = None, language: str = "vi",
                 feedback_schema: dict[str, Any] | None = None,
                 run_ns: str | None = None) -> tuple[Any, list[str]]:
    """Read the schema from the tool-server, generate an @tool per tool, return (mcp_server, allowed_tool_names).

    log_event(etype: str, payload: dict) — ledger-write callback (session already bound outside).
    on_feedback(data: dict) — callback writing the FEEDBACK FORM (a harness tool, not a business tool).
    builtins — CORE-provided tools the mission opted into (config student.builtin_tools, Phase B #1);
    they mount on the same mcp server, log like any tool, render per `language`.
    run_ns — WORLD-ISOLATION namespace (session id) injected by the HARNESS into every BUSINESS tool
    call (not builtins/feedback). The tool server maps it to a per-run DB copy so concurrent sessions
    on the same store never see each other's writes (outbox = cadence-state source in cart-recovery).
    Học sinh KHÔNG biết run_ns — "từ tool đi xuống" (sếp 14/7). None = hành vi cũ (server bỏ qua).
    """
    schemas = httpx.get(f"{tool_server_url}/tools", timeout=10).json()["tools"]
    biz_tools = []      # tool NGHIỆP VỤ mission → ns MCP_NS ("tools")
    core_tools = []     # tool CHUNG core (calc builtin + phiếu) → ns CORE_NS ("common")
    builtin_names: list[str] = []
    if builtins:
        from runtime.builtins import builtin_specs
        for spec in builtin_specs(builtins, language):
            def make_builtin(sp: dict[str, Any]):
                async def handler(args: dict[str, Any]) -> dict[str, Any]:
                    t0 = time.monotonic()
                    result = sp["handler"](args)
                    text = json.dumps(result, ensure_ascii=False, indent=1)
                    log_event("tool_result", {"tool": sp["name"],
                                              "latency_ms": int((time.monotonic() - t0) * 1000),
                                              "size_tokens_est": len(text) // 4, "rows": None,
                                              "result": result})
                    return {"content": [{"type": "text", "text": text}]}
                return handler
            core_tools.append(tool(name=spec["name"], description=spec["description"],
                                   input_schema=spec["input_schema"])(make_builtin(spec)))
            builtin_names.append(spec["name"])
    if on_feedback is not None:
        async def fb_handler(args: dict[str, Any]) -> dict[str, Any]:
            on_feedback(args)
            log_event("feedback", {"data": args})
            ack = {"đã ghi": True, "cảm ơn": "phiếu vào sổ vận hành"}
            # MUST log tool_result like every other tool — missing it leaves an orphaned hanging call
            # on the trace UI (bug boss caught 11/7: "the nop_phieu_phan_hoi tool seems broken")
            log_event("tool_result", {"tool": "nop_phieu_phan_hoi", "latency_ms": 0,
                                      "size_tokens_est": 8, "rows": None, "result": ack})
            return {"content": [{"type": "text", "text": json.dumps(ack, ensure_ascii=False)}]}
        core_tools.append(tool(
            name="nop_phieu_phan_hoi",
            description="PHIẾU PHẢN HỒI VẬN HÀNH (không phải tool nghiệp vụ) — điền SAU KHI đã trả "
                        "lời xong, KHI ĐƯỢC YÊU CẦU. Chỉ điền phần CHỦ QUAN máy không thấy: tool nào "
                        "output thừa/thiếu so với NHU CẦU bài, vướng gì, muốn thêm gì, phải tự-xử-tay "
                        "gì. Trung thực, ngắn; không có gì để khai thì để trống — ĐỪNG bịa cho đầy.",
            input_schema=feedback_schema or _FEEDBACK_SCHEMA)(fb_handler))
    for tname, meta in schemas.items():
        def make(tn: str):
            async def handler(args: dict[str, Any]) -> dict[str, Any]:
                # tool_call is NOT logged here — student._consume logs it from ToolUseBlock (has id, F2)
                # httpx ASYNC (BE-1 12/7): previously used a SYNC httpx.post inside an async handler →
                # blocked the event loop for the whole tool-server round-trip, N parallel sessions
                # stalled one after another.
                t0 = time.monotonic()
                # inject run_ns into the ARGS the harness controls — student never sees/sends it.
                # Only the 4 business tools (this `make` factory) get it; builtins/feedback don't.
                call_args = {**args, "run_ns": run_ns} if run_ns else args
                try:
                    async with httpx.AsyncClient() as c:
                        r = await c.post(f"{tool_server_url}/call",
                                         json={"name": tn, "args": call_args}, timeout=30)
                    result = r.json()
                except Exception as e:
                    result = {"lỗi": "BRIDGE", "vì sao": str(e), "làm gì tiếp": "báo người vận hành"}
                text = json.dumps(result, ensure_ascii=False, indent=1)
                log_event("tool_result", {"tool": tn, "latency_ms": int((time.monotonic() - t0) * 1000),
                                          "size_tokens_est": len(text) // 4,
                                          "rows": len(result.get("danh sách", [])) if isinstance(result, dict) else None,
                                          "result": result})
                return {"content": [{"type": "text", "text": text}]}
            return handler
        biz_tools.append(tool(name=tname, description=_describe(meta),
                              input_schema=_schema_to_input(meta.get("params", {})))(make(tname)))
    # 2 server, 2 ns: business (MCP_NS) + chung (CORE_NS). session mount cả 2 (dict nhiều key).
    servers: dict[str, Any] = {MCP_NS: create_sdk_mcp_server(name=MCP_NS, version="1.0.0", tools=biz_tools)}
    allowed = [f"mcp__{MCP_NS}__{t}" for t in schemas]
    if core_tools:
        servers[CORE_NS] = create_sdk_mcp_server(name=CORE_NS, version="1.0.0", tools=core_tools)
        allowed += [f"mcp__{CORE_NS}__{t}" for t in builtin_names]
    if on_feedback is not None:
        allowed.append(f"mcp__{CORE_NS}__nop_phieu_phan_hoi")   # quên dòng này = tool bị harness chặn (bug 11/7)
    return servers, allowed
