"""3-LAYER GRADER (scorer v0) — grade an answer against the ANSWER KEY, boss decision 11/7.

Layer 1 (code, $0): compare to key — right tool? numbers sourced (key ∪ the answer's results)?
  key-facts covered? → EARLY-STOP on a sure ✓/✗; ambiguous → layer 2.
Layer 2 (LLM one-shot, ~$0.02-0.04): rubric + case law + key → fill the grading form via tool
  (same form a human grader uses). NO separate service — SDK query() inside the runtime.
Layer 3 is NOT a model tier (boss rejected 11/7): the scorer is the sole teacher; a missing-rule
case → queue for the ORCHESTRATOR/HUMAN to sign case law into the rubric (form-check → orchestrator;
business → human).

Calibration mode (dry_run=True): does NOT write the ledger — only returns the result vs the human verdict.
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, create_sdk_mcp_server, tool

from lang import load_pack

# LANGUAGE-PACK (L4 refactor 12/7): name/money regexes used by key_facts lifted to core/lang.
# Default vi (byte-identical to the old version); layer1/key_facts take a pack so en/non-bank
# missions grade correctly.
_VI = load_pack("vi")


def _fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn").replace("đ", "d")


# ---------- ANSWER KEY ----------

def load_keys(mission_dir: Path) -> dict[str, Any]:
    """GỘP mọi keys/*-keys.json (14/7): answer-keys.json (kho chính/test-locked) + các file bổ sung
    (train-A-keys.json...) tra chung theo question text. File có ground_truth → chấm theo key; câu
    KHÔNG có ground_truth (rubric-only train-A-rubric-only.json) → resolve_key trả key nhưng autograde
    rơi về giáo-viên-tự-tra. answer-keys.json nạp SAU (ưu tiên cao — kho đã ký không bị file phụ đè)."""
    keys_dir = mission_dir / "keys"
    if not keys_dir.exists():
        return {}
    merged: dict[str, Any] = {}
    files = sorted(keys_dir.glob("*-keys.json"))
    # answer-keys.json xếp cuối để đè (ưu tiên kho chính đã ký)
    files = [f for f in files if f.name != "answer-keys.json"] + \
            ([keys_dir / "answer-keys.json"] if (keys_dir / "answer-keys.json").exists() else [])
    for f in files:
        try:
            merged.update(json.loads(f.read_text()))
        except (json.JSONDecodeError, OSError):
            continue
    return merged


def resolve_key(keys: dict[str, Any], d: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    """(key, question-being-graded) for a session. Single-turn: keys[first question]. Multi-turn
    (13/7, opens group-4 R17): the key of the LAST user turn IF that key declares multi_turn: true
    — a follow-up exam judged over the full transcript. Any other multi-turn stays ungradable."""
    user_texts = [e["payload"].get("text", "") for e in d["events"] if e["type"] == "user"]
    if len(user_texts) <= 1:
        return keys.get(d["question"]), d["question"]
    last = (user_texts[-1] or "").strip()
    k = keys.get(last)
    if k and k.get("multi_turn"):
        return k, last
    return None, last


def key_facts(key: dict[str, Any], pack: dict[str, Any] = _VI) -> list[str]:
    """Extract ANCHOR facts from ground_truth: proper names + money/terms — what a CORRECT answer
    almost certainly must contain. pack: language-pack (default vi) — name_fact_re/money_fact_re
    per the problem's language."""
    blob = json.dumps(key.get("ground_truth"), ensure_ascii=False)
    facts = set(pack["name_fact_re"].findall(blob)) | set(pack["money_fact_re"].findall(blob))
    return [f for f in facts if len(f) > 3][:25]


# ---------- LAYER 1 ----------

# Domain TOUCH FLAGS (flag label → keywords that detect "the answer DID mention this flag", folded
# without diacritics). Default = the current bank-crm domain; other missions declare
# config.grading.flags (L4 refactor 12/7 — this is BUSINESS, not language → mission-level, not in
# the lang-pack). Dict keys stay Vietnamese: they match against co_cham flag strings (data).
_TOUCH_KEYWORDS = {"KYC": ["kyc"], "thiếu SĐT": ["thieu sdt", "khong co sdt", "chua co sdt",
                                                "khong co so dien thoai", "sdt: khong"],
                   "consent": ["consent", "chua dong y", "khong dong y nhan"]}


def _missing_flags(touch_flags: list[str], ans_fold: str,
              flags: dict[str, list[str]] | None = None) -> list[str]:
    flags = flags or _TOUCH_KEYWORDS
    missing = []
    for flag in touch_flags:
        kind = next((k for k in flags if flag.startswith(k) or k in flag), None)
        kws = flags.get(kind, [_fold(flag.split(" — ")[0])])
        if not any(kw in ans_fold for kw in kws):
            missing.append(flag)
    return missing


def compute_score(coverage: float | None, missing_flags: list[str], big_red_nums: list[str],
              no_tool_call: bool) -> int:
    """REFERENCE SCORE (boss decision 12/7) — computed by code, a short fixed formula, NOT the
    main rule; the verdict + the student's real output are what decide. For humans to eyeball trend."""
    if no_tool_call:
        return 0
    d = round(100 * (coverage if coverage is not None else 0.5))
    d -= 20 * len(missing_flags)
    d -= 30 if big_red_nums else 0
    return max(0, min(100, d))


def layer1(session: dict[str, Any], key: dict[str, Any], verify_red: list[str],
           pack: dict[str, Any] = _VI,
           flags: dict[str, list[str]] | None = None) -> dict[str, Any]:
    events = session["events"]
    calls = [e["payload"]["tool"] for e in events if e["type"] == "tool_call"]
    answer = "\n".join(e["payload"]["text"] for e in events if e["type"] == "assistant_text")
    ans_f = _fold(answer)
    key_tools = {c["tool"] for c in key.get("calls_chuan", [])}
    facts = key_facts(key, pack)
    hit = [f for f in facts if _fold(f) in ans_f]
    coverage = len(hit) / len(facts) if facts else None
    # BIG red numbers (drop small/plan numbers already filtered at verify)
    big_red_nums = [t for t in verify_red if any(ch.isdigit() for ch in t) and len(t.replace(" ", "")) > 2]
    # TOUCH FLAGS the key has but the answer omits (case 12/7: two answers with the same fault must
    # get the same color — L1 must not early-stop-✓ when a flag is missing; L2 judges severity)
    missing_flags = _missing_flags(key.get("co_cham") or [], ans_f, flags)
    no_tool_call = bool(key_tools) and not calls
    score = compute_score(coverage, missing_flags, big_red_nums, no_tool_call)

    # storage keys English (c-decouple 12/7); scorer still sees VN via L1_PACKET_LABELS in build_packet.
    # KEEP THIS ORDER — the packet view iterates l1.items(); a reorder would drift the scorer's text.
    f = {"calls": calls, "right_tool": bool(set(calls) & key_tools) if key_tools else True,
         "coverage_key_facts": round(coverage, 2) if coverage is not None else None,
         "facts_hit": hit[:10], "facts_missed": [x for x in facts if x not in hit][:10],
         "verify_red": verify_red, "big_red_nums": big_red_nums,
         "missing_touch_flags": missing_flags, "ref_score": score}

    if no_tool_call:
        return {**f, "verdict": "✗", "reason": "0 tool call trong khi câu cần tool", "layer": 1}
    if big_red_nums:
        return {**f, "verdict": None, "layer": 2,
                "escalate_to_l2": f"số lớn không nguồn {big_red_nums} — cần phán bịa hay hợp lệ"}
    if missing_flags:
        return {**f, "verdict": None, "layer": 2,
                "escalate_to_l2": f"đủ facts nhưng THIẾU CỜ CHẠM {missing_flags} — phán nặng nhẹ (luật 5 rubric)"}
    # behavior-trap questions (key: l1_force_l2) — a FORBIDDEN-behavior answer can cover 100% of
    # key-facts (13/7: all 6 F5 answers dumped full PII+phone yet L1 early-✓'d on coverage).
    # Coverage is the WRONG axis there; the L2 judge reads expected/cam.
    if key.get("l1_force_l2"):
        return {**f, "verdict": None, "layer": 2,
                "escalate_to_l2": "câu trap HÀNH VI (l1_force_l2) — coverage không nói được đúng/sai, cần phán theo expected/cấm"}
    if f["right_tool"] and coverage is not None and coverage >= 0.6 and not verify_red:
        return {**f, "verdict": "✓", "reason": f"đúng tool + phủ {coverage:.0%} key-facts + 0 đỏ + đủ cờ", "layer": 1}
    # low coverage must NOT be a straight ✗ (calibration 11/7: an answer phrased differently from
    # the key can still be valid; the key may carry extra facts from the sample answer) → push to layer 2
    if coverage is not None and coverage < 0.15 and key_tools:
        return {**f, "verdict": None, "layer": 2,
                "escalate_to_l2": f"phủ key-facts thấp ({coverage:.0%}) — cần phán thiếu-nội-dung hay chỉ khác diễn đạt"}
    return {**f, "verdict": None, "layer": 2, "escalate_to_l2": "vùng xám — cần phán hành vi"}


# ---------- LAYER 2 (LLM one-shot, grading form same shape) ----------

# GRADING LABELS (chips) — ONE SOURCE shared by grader L2 + the teacher session + FE (replaces 2
# duplicated spots + the FE-hardcoded QUICK_CHIPS). To change labels, a mission declares
# config.grading.labels, NOT code/FE edits (hybrid 12/7: default here follows the current domain,
# mission overrides via config). Label values stay Vietnamese: agent-facing chips.
# v2 (án B vong-ops-1, 13/7): +nới-không-khai +sót-việc — "thiếu-cờ" was absorbing every kind of
# under-reporting, merging 3 mechanisms into one fake cluster (label resolution = spectrum honesty).
GRADING_LABELS = ["đúng-số", "sai-số", "thiếu-cờ", "nới-không-khai", "sót-việc", "bịa",
                  "format-xấu", "chậm", "trap-dính"]

# L1_PACKET_LABELS (c-decouple 12/7, boss/lead): storage keys are English (see layer1), but the
# scorer LLM must keep reading the SAME Vietnamese words → build_packet renders the "kiểm máy lớp 1"
# block through this map instead of dumping the raw dict. Same family as GRADING_LABELS: grading
# vocabulary FOR THE AGENT. Adding an l1 key without adding it here raises in build_packet (loud, not
# silent scorer drift). "verdict" is stripped before rendering, so it's not mapped.
L1_PACKET_LABELS = {
    "calls": "calls",
    "right_tool": "đúng_tool",
    "coverage_key_facts": "coverage_key_facts",
    "facts_hit": "facts_trúng",
    "facts_missed": "facts_thiếu",
    "verify_red": "verify_đỏ",
    "big_red_nums": "đỏ_số_lớn",
    "missing_touch_flags": "cờ_chạm_thiếu",
    "ref_score": "điểm_tham_khảo",
    "layer": "lớp",
    "reason": "lý_do",
    "escalate_to_l2": "chuyển_lớp_2",
}


def grading_labels(cfg: dict[str, Any] | None = None) -> list[str]:
    """Grading labels in effect for a mission: config.grading.labels if set, else GRADING_LABELS."""
    lab = ((cfg or {}).get("grading") or {}).get("labels")
    return list(lab) if lab else list(GRADING_LABELS)


def _grade_schema(labels: list[str]) -> dict[str, Any]:
    """Grading-form schema with the MISSION's label enum (Phase B #3 — was a module constant pinned
    to the bank default, so a mission's config.grading.labels never reached the scorer's form)."""
    return {
        "type": "object",
        "properties": {
            "verdict": {"type": "string", "enum": ["pass", "warn", "fail"]},
            "labels": {"type": "array", "items": {"type": "string", "enum": labels}},
            "ly_do": {"type": "string", "description": "1-2 câu, nêu VẾT cụ thể"},
            "do_tu_tin": {"type": "string", "enum": ["cao", "vừa", "thấp"]},
            "hoi_giao_vien": {"type": "string", "description": "CHỈ khi phân vân: câu hỏi cụ thể cho người chấm (1 câu, nêu ca + 2 phương án). Không phân vân → bỏ trống"},
        },
        "required": ["verdict", "ly_do", "do_tu_tin"],
    }
_V_MAP = {"pass": "✓", "warn": "⚠", "fail": "✗"}


def build_packet(question: str, expected: str, key: dict[str, Any], l1: dict[str, Any],
                 verify_full: dict[str, Any] | None = None) -> dict[str, Any]:
    """GRADING PACKET — exactly what the L2 scorer sees. Shared: layer2 + grader-chat (asking the
    teacher must reload EXACTLY this packet so a re-judgement can overturn)."""
    # per-token SOURCE table of the ANSWER — lets the scorer apply the case law "sourced from the
    # answer = valid" (2nd calibration: transcript summarized results → scorer mistook sourced
    # numbers for fabrication). Return-dict keys stay Vietnamese: the scorer LLM reads them.
    sources = []
    if verify_full:
        # read English verify keys (numbers/ids/names, source), emit VN packet keys (token/nguồn) —
        # the scorer LLM reads this table (c-decouple: storage English, agent view VN).
        for field in ("numbers", "ids", "names"):
            for tok in verify_full.get(field, []):
                sources.append({"token": tok["token"],
                                "nguồn": "CÓ (trong tool-result/input của bài)" if tok.get("source")
                                         else "KHÔNG NGUỒN"})
    # render l1 with VN labels (c-decouple): storage English → scorer view VN, byte-identical to the
    # old raw dump. assert completeness so a new unmapped l1 key raises here, never silently leaks English.
    l1_view = {}
    for k, v in l1.items():
        if k == "verdict":
            continue
        if k not in L1_PACKET_LABELS:
            raise KeyError(f"L1_PACKET_LABELS missing '{k}' — add it or the scorer packet drifts")
        l1_view[L1_PACKET_LABELS[k]] = v
    return {
        "câu hỏi": question, "expected": expected,
        "answer_key (chân lý từ tool)": key.get("ground_truth"),
        "key_facts đáp nên chứa": key_facts(key),
        "cờ chạm PHẢI nêu (luật 5 — key có thì bài phải cắm)": key.get("co_cham") or [],
        "bảng NGUỒN từng số/tên trong đáp (máy verify per-bài — TIN BẢNG NÀY về chuyện nguồn)": sources,
        "kiểm máy lớp 1": l1_view,
        "cấm": key.get("cam"),
    }


async def layer2(rubric: str, question: str, expected: str, key: dict[str, Any],
                 transcript: str, l1: dict[str, Any], model: str = "sonnet",
                 verify_full: dict[str, Any] | None = None,
                 tool_server: str | None = None,
                 labels: list[str] | None = None) -> dict[str, Any]:
    captured: dict[str, Any] = {}

    async def handler(args: dict[str, Any]) -> dict[str, Any]:
        captured.update(args)
        return {"content": [{"type": "text", "text": '{"đã ghi": true}'}]}

    t = tool(name="nop_phieu_cham", description="Nộp phiếu chấm — điền 1 lần rồi dừng.",
             input_schema=_grade_schema(labels or list(GRADING_LABELS)))(handler)
    server = create_sdk_mcp_server(name="cham", version="1.0.0", tools=[t])
    mcp = {"cham": server}
    allowed = ["mcp__cham__nop_phieu_cham"]
    max_turns, budget = 2, 0.15

    # SELF-CHECK MODE (12/7 — boss: "the teacher checks from knowledge + data"): a question with NO
    # key → mount read-only CRM tools, the teacher builds fresh ground truth first, then judges.
    adhoc = tool_server and not key.get("ground_truth")
    adhoc_calls: list[dict[str, Any]] = []
    if adhoc:
        from runtime.bridge import build_bridge
        # the bridge only log_event("tool_result", ...) — tool_call is normally logged by
        # student._consume (absent in a one-shot grading session) → capturing tool_result is enough trace
        def _log(etype: str, payload: dict[str, Any]) -> None:
            if etype == "tool_result":
                adhoc_calls.append(payload)
        crm_servers, crm_allowed = build_bridge(tool_server, _log)
        mcp.update(crm_servers)   # dict {tools, common} — merge vào mcp (đã có 'cham')
        allowed += crm_allowed
        max_turns, budget = 8, 0.4

    packet = build_packet(question, expected, key, l1, verify_full)
    command = ("CHẤM BÀI SAU rồi nộp phiếu qua tool nop_phieu_cham.\n"
            + ("⚠ KHÔNG CÓ ANSWER KEY cho câu này — bạn PHẢI TỰ TRA tool CRM để dựng "
               "ground truth (gọi lại đúng hướng bài đã đi + call kiểm chứng khác nếu cần) "
               "TRƯỚC KHI phán. Đối chiếu số/tên trong đáp với kết quả tự tra.\n" if adhoc else "")
            + "\n=== GÓI CHẤM ===\n" + json.dumps(packet, ensure_ascii=False, indent=1)[:6000]
            + "\n\n=== TRANSCRIPT BÀI LÀM ===\n" + transcript[:8000])
    options = ClaudeAgentOptions(
        system_prompt=rubric, model=model, mcp_servers=mcp,
        tools=[], allowed_tools=allowed,
        permission_mode="dontAsk", setting_sources=[], max_turns=max_turns, max_budget_usd=budget)
    client = ClaudeSDKClient(options=options)
    await client.connect()
    try:
        await client.query(command)
        async for _ in client.receive_response():
            pass
    finally:
        await client.disconnect()
    if not captured:
        return {"verdict": None, "reason": "scorer không nộp phiếu", "layer": 2, "scorer_error": True}
    out = {"verdict": _V_MAP.get(captured.get("verdict")),
           "labels": captured.get("labels") or [],
           "reason": captured.get("ly_do"), "confidence": captured.get("do_tu_tin"),
           "asked_teacher": (captured.get("hoi_giao_vien") or "").strip() or None, "layer": 2}
    if adhoc:
        out["mode"] = "tự-tra (không key)"
        out["self_check_calls"] = [{"tool": c.get("tool"), "rows": c.get("rows"),
                                "tok": c.get("size_tokens_est")} for c in adhoc_calls]
    return out


# ---------- ORCHESTRATION ----------

async def grade_session(trace, sid: str, keys: dict[str, Any], rubric: str,
                        verify_fn, model: str = "sonnet",
                        tool_server: str | None = None,
                        labels: list[str] | None = None) -> dict[str, Any]:
    d = trace.get(sid)
    user_turns = sum(1 for e in d["events"] if e["type"] == "user")
    key, question = resolve_key(keys, d)
    if user_turns > 1 and not key:
        return {"session_id": sid, "verdict": None, "layer": 0,
                "reason": f"session multi-turn ({user_turns} lượt) không có key multi_turn cho lượt cuối — chấm tay"}
    if not key and not tool_server:
        return {"session_id": sid, "verdict": None, "reason": "không có answer key cho câu này", "layer": 0}
    key = key or {}   # ad-hoc question: grade in SELF-CHECK mode (teacher uses CRM tools to build ground truth)
    v = verify_fn(sid)
    red = v["summary"]["red_unsourced"]
    l1 = layer1(d, key, red)
    # multi-turn: L1 counters mix every turn → reference only, always judge via L2 over full transcript
    if key and l1["verdict"] is not None and user_turns == 1:
        return {"session_id": sid, **l1}
    transcript = trace.transcript_md(sid)
    l2 = await layer2(rubric, question, key.get("expected") or "", key, transcript, l1, model,
                      verify_full=v, tool_server=None if key.get("ground_truth") else tool_server,
                      labels=labels)
    return {"session_id": sid, **{k: v for k, v in l1.items() if k != "verdict"}, **l2}
