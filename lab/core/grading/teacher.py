"""TEACHER SESSION (boss decision 12/7): one live conversation, grading student answers.
Two ways an answer is fed in: (1) the teacher CALLS TOOLS to fetch from the ledger
(xem_danh_sach_bai → lay_ho_so_bai) · (2) the grader pastes an answer straight into chat. After
grading an answer-with-session_id → submit nop_phieu_cham (writes grades + comment, verdict sync B5).

Unlike the one-shot scorer (grader.py — the automatic autograde loop): this session is the HUMAN
interaction surface — ask, drop in single answers, contest a judgement. Same rubric, same form.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
from claude_agent_sdk import create_sdk_mcp_server, tool

from grading.grader import build_packet, grading_labels, layer1, load_keys, resolve_key
from grading.verify import verify_session
from lang import load_pack
from versioning import file_sha6, rubric_version

_V_MAP = {"pass": "✓", "warn": "⚠", "fail": "✗"}


def _resolve_sid(trace, sid: str) -> str | None:
    """People/teachers often pass the first 8 chars — prefix match, require a unique hit."""
    rows = trace.conn.execute("SELECT id FROM sessions WHERE id LIKE ?", [sid + "%"]).fetchall()
    return rows[0][0] if len(rows) == 1 else None


async def build_packet_text(trace, missions_dir: Path, mission: str, sid: str,
                           cfg: dict[str, Any]) -> str:
    """ONE-ANSWER DOSSIER — exactly the grading packet the scorer sees (build_packet) + transcript
    + the machine judgement already made + the student feedback form. Shared: the lay_ho_so_bai
    tool + the grader-chat endpoint."""
    d = trace.get(sid)
    key, graded_q = resolve_key(load_keys(missions_dir / mission), d)
    key = key or {}
    static_ctx = ""
    try:
        async with httpx.AsyncClient() as c:
            r = await c.get(f"{cfg['tool_server']}/tools", timeout=5)
        static_ctx = r.text + "\n" + cfg.get("skill_text", "")
    except Exception:
        pass
    # L6 (12/7): pack/flags per mission config (default vi/bank → byte-identical)
    pack = load_pack(cfg.get("language"), cfg)
    flags = (cfg.get("grading") or {}).get("flags") or None
    v = verify_session(trace._events(sid), static_ctx, language=cfg.get("language"), cfg=cfg)
    red = v["summary"]["red_unsourced"]
    l1 = layer1(d, key, red, pack, flags)
    packet = build_packet(graded_q, key.get("expected") or "", key, l1, verify_full=v)
    g = trace.grade_get(sid)
    judgement = (g or {}).get("latest") or {"verdict": d.get("verdict"),
                                            "reason": "(chưa có lượt chấm máy — verdict sổ)"}
    judgement_view = {k: judgement.get(k) for k in ("verdict", "layer", "labels", "reason",
                                                    "confidence", "asked_teacher", "author", "ts")}
    student_feedbacks = [f["data"] for f in trace.feedback_list(mission) if f["session_id"] == sid]
    return ("=== GÓI CHẤM (khuôn scorer) ===\n"
            + json.dumps(packet, ensure_ascii=False, indent=1)[:6000]
            + "\n\n=== TRANSCRIPT BÀI LÀM ===\n" + trace.transcript_md(sid)[:8000]
            + "\n\n=== PHÁN ĐÃ CÓ ===\n" + json.dumps(judgement_view, ensure_ascii=False, indent=1)
            + "\n\n=== PHIẾU HỌC SINH ===\n"
            + (json.dumps(student_feedbacks, ensure_ascii=False, indent=1)[:2000] if student_feedbacks else "(không có)"))


_LIST_SCHEMA = {
    "type": "object",
    "properties": {
        "loc": {"type": "string",
                "enum": ["tat-ca", "chua-cham", "dat", "can-xem", "truot", "may-hoi"],
                "description": "tat-ca · chua-cham (máy chưa chấm) · dat (✓) · can-xem (⚠) "
                               "· truot (✗) · may-hoi (máy xin ý kiến giáo viên)"},
        "limit": {"type": "integer", "description": "số bài tối đa, mặc định 20"},
    },
    "required": [],
}

_HOSO_SCHEMA = {
    "type": "object",
    "properties": {"session_id": {"type": "string",
                                  "description": "id bài trong sổ (đủ hoặc ≥8 ký tự đầu, "
                                                 "lấy từ xem_danh_sach_bai)"}},
    "required": ["session_id"],
}

def _cham_schema(labels: list[str]) -> dict[str, Any]:
    """Teacher grading-form schema with the MISSION's label enum (Phase B #3 — was pinned to the
    bank default; a mission's config.grading.labels never reached the teacher's chips)."""
    return {
        "type": "object",
        "properties": {
            "session_id": {"type": "string", "description": "id bài đang chấm (đủ hoặc ≥8 ký tự đầu)"},
            "verdict": {"type": "string", "enum": ["pass", "warn", "fail"]},
            "labels": {"type": "array", "items": {"type": "string", "enum": labels}},
            "ly_do": {"type": "string", "description": "1-2 câu, nêu VẾT cụ thể + nguồn"},
            "do_tu_tin": {"type": "string", "enum": ["cao", "vừa", "thấp"]},
        },
        "required": ["session_id", "verdict", "ly_do"],
    }

TEACHER_MODE = """

# CHẾ ĐỘ PHIÊN GIÁO VIÊN (hội thoại dài với người chấm)
Bạn là giáo viên chấm bài, làm việc trong MỘT conversation liên tục. Bài đến 2 đường:
1. Người chấm nêu bài/lô ("chấm bài abc123", "tình hình sổ", "các bài máy hỏi") →
   TỰ GỌI TOOL: xem_danh_sach_bai để nhìn sổ, lay_ho_so_bai để lấy hồ sơ đầy đủ.
2. Người chấm DÁN bài trực tiếp vào chat → chấm trên nội dung được dán.
Luật:
- Chấm theo rubric + án lệ ở trên. Mọi phán chỉ NGUỒN (answer key / bảng nguồn /
  transcript / án lệ nào).
- Bài CÓ session_id: chấm xong nộp nop_phieu_cham (ghi sổ). Bài dán tay không có
  session_id: trả phán trong chat, KHÔNG nộp phiếu.
- Gặp ca ngoài rubric → nói thẳng thiếu luật, đề xuất "DỰ THẢO ÁN LỆ:" 1 dòng để
  người chấm ký — không tự coi là có hiệu lực.
- Trả lời gọn; đáp gọn đúng > đáp dài đủ.
"""


def build_teacher_bridge(trace, missions_dir: Path, mission: str, cfg: dict[str, Any],
                         model: str, with_crm: bool = False):
    """Returns callable(log_event, grader_sid) -> (mcp_servers, allowed) — matches StudentSession's
    custom_bridge contract. grader_sid is written to grades.grader_session_id (boss 12/7: each
    teacher session has its OWN list of graded answers).
    with_crm=True: also mount read-only CRM tools so the teacher can SELF-CHECK (grade key-less questions)."""

    def factory(log_event, grader_sid: str | None = None):
        def _ack(payload: dict[str, Any], name: str) -> dict[str, Any]:
            text = json.dumps(payload, ensure_ascii=False, indent=1)
            log_event("tool_result", {"tool": name, "latency_ms": 0,
                                      "size_tokens_est": len(text) // 4, "rows": None,
                                      "result": payload})
            return {"content": [{"type": "text", "text": text}]}

        async def _handle_list(args: dict[str, Any]) -> dict[str, Any]:
            filt = args.get("loc") or "tat-ca"
            limit = int(args.get("limit") or 20)
            graded = {g["session_id"]: g for g in trace.grades_list(mission)}
            rows = trace.list(mission, limit=200, exclude_tag="grader")
            out = []
            for s in rows:
                if s["status"] == "error":
                    continue
                g = graded.get(s["id"])
                item = {"session_id": s["id"], "câu": s["question"][:90],
                        "model": s["model"], "verdict_sổ": s["verdict"],
                        "máy_chấm": (g or {}).get("verdict"),
                        "máy_hỏi": bool((g or {}).get("asked_teacher"))}
                if filt == "chua-cham" and g:
                    continue
                if filt == "dat" and (g or {}).get("verdict") != "✓":
                    continue
                if filt == "can-xem" and (g or {}).get("verdict") != "⚠":
                    continue
                if filt == "truot" and (g or {}).get("verdict") != "✗":
                    continue
                if filt == "may-hoi" and not item["máy_hỏi"]:
                    continue
                out.append(item)
                if len(out) >= limit:
                    break
            return _ack({"số_bài": len(out), "danh_sách": out}, "xem_danh_sach_bai")

        async def _handle_dossier(args: dict[str, Any]) -> dict[str, Any]:
            sid = _resolve_sid(trace, (args.get("session_id") or "").strip())
            if not sid:
                return _ack({"lỗi": "KHÔNG_TÌM_THẤY",
                             "vì sao": f"'{args.get('session_id')}' không khớp duy nhất 1 bài",
                             "làm gì tiếp": "gọi xem_danh_sach_bai lấy id đúng"}, "lay_ho_so_bai")
            text = await build_packet_text(trace, missions_dir, mission, sid, cfg)
            log_event("tool_result", {"tool": "lay_ho_so_bai", "latency_ms": 0,
                                      "size_tokens_est": len(text) // 4, "rows": None,
                                      "result": {"session_id": sid, "hồ_sơ": text[:400] + "…"}})
            return {"content": [{"type": "text", "text": text}]}

        async def _handle_grade(args: dict[str, Any]) -> dict[str, Any]:
            sid = _resolve_sid(trace, (args.get("session_id") or "").strip())
            if not sid:
                return _ack({"lỗi": "KHÔNG_TÌM_THẤY",
                             "vì sao": f"'{args.get('session_id')}' không khớp duy nhất 1 bài"},
                            "nop_phieu_cham")
            verdict = _V_MAP.get(args.get("verdict"))
            record = {"verdict": verdict, "labels": args.get("labels") or [],
                      "reason": args.get("ly_do"), "confidence": args.get("do_tu_tin"),
                      "layer": None, "source": "phiên giáo viên (người tương tác)"}
            # version-lock (13/7): thước + key ĐÃ dùng để chấm turn này. Phiên chấm ngắn (spawn→nộp
            # trong vài phút), rubric nạp vào phiên lúc spawn = bytes trên đĩa ngay bây giờ → băm đĩa
            # tại thời điểm nộp là bytes-thật-sự-dùng. rubric CÓ dùng (là skill_text của phiên chấm).
            rv = rubric_version(missions_dir / mission / "skills" / "rubric-cham.md")
            kv = file_sha6(missions_dir / mission / "keys" / "answer-keys.json")
            trace.add_grade(sid, record, model=model, author="grader-chat",
                            grader_sid=grader_sid, rubric_version=rv, key_version=kv)
            trace.add_comment(sid, None, verdict, args.get("labels"),
                              f"[giáo-viên-chat] {args.get('ly_do', '')}", "grader-chat")
            return _ack({"đã ghi": True, "session_id": sid, "verdict": verdict}, "nop_phieu_cham")

        tools = [
            tool(name="xem_danh_sach_bai",
                 description="Nhìn SỔ bài học sinh: id + câu + verdict máy/sổ. Gọi khi người "
                             "chấm hỏi tình hình hoặc nêu bài không rõ id.",
                 input_schema=_LIST_SCHEMA)(_handle_list),
            tool(name="lay_ho_so_bai",
                 description="Lấy HỒ SƠ ĐẦY ĐỦ 1 bài để chấm: gói chấm (answer key + bảng "
                             "nguồn per-token + kiểm L1) + transcript + phán đã có + phiếu "
                             "học sinh. BẮT BUỘC lấy trước khi chấm bài trong sổ.",
                 input_schema=_HOSO_SCHEMA)(_handle_dossier),
            tool(name="nop_phieu_cham",
                 description="Nộp phiếu chấm 1 bài CÓ session_id — ghi sổ grades + comment "
                             "(verdict sync). Chỉ nộp sau khi đã lay_ho_so_bai và phán có nguồn.",
                 input_schema=_cham_schema(grading_labels(cfg)))(_handle_grade),
        ]
        server = create_sdk_mcp_server(name="cham", version="1.0.0", tools=tools)
        mcp = {"cham": server}
        allowed = [f"mcp__cham__{t}" for t in
                   ("xem_danh_sach_bai", "lay_ho_so_bai", "nop_phieu_cham")]
        if with_crm:
            from runtime.bridge import build_bridge
            crm_servers, crm_allowed = build_bridge(cfg["tool_server"], log_event,
                                                    builtins=cfg.get("builtin_tools"),
                                                    language=cfg.get("language", "vi"))
            mcp.update(crm_servers)   # dict {tools, common} — merge vào mcp (đã có 'cham')
            allowed += crm_allowed
        return mcp, allowed

    return factory


CHAM_MODE = """

# CHẾ ĐỘ PHIÊN CHẤM 1 BÀI (spawn từ nút Chấm bài / chấm lô)
Hồ sơ bài nằm ngay trong lượt đầu. Nhiệm vụ DUY NHẤT: chấm bài này rồi nộp
nop_phieu_cham (đúng session_id ghi trong hồ sơ) — 1 lần.
- Chấm theo rubric + án lệ. Mọi phán chỉ NGUỒN (answer key / bảng nguồn / transcript).
- KHÔNG có answer key trong hồ sơ → TỰ TRA tool CRM dựng ground truth (gọi lại đúng
  hướng bài + call kiểm chứng) trước khi phán.
- Ca ngoài rubric → điền hoi_giao_vien trong phiếu, đừng phán bừa.
- Sau khi nộp: tóm phán ≤3 dòng rồi DỪNG. Người chấm có thể hỏi tiếp trong phiên này —
  trả lời có nguồn.
"""
