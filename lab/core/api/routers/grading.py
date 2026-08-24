"""Grading router — cham/autograde/grades/grade-stats/rubric (L2 refactor 12/7 — split from api/app.py).
Path + response shape UNCHANGED. Shared state/helpers in api.deps. Helpers _layer1_for/
_spawn_grading_session are shared by the single-grade button + the batch grade, here (grading-internal)."""
from __future__ import annotations

import asyncio
import json
import time

import httpx
from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from api.deps import MISSIONS_DIR, _find_trace, _sessions, _spawn, _trace_for
from config import load_mission_cfg
from grading.grader import grading_labels, layer1, load_keys, resolve_key
from lang import load_pack
from grading.teacher import build_packet_text, build_teacher_bridge, CHAM_MODE
from grading.verify import verify_session
from store.db import Trace
from versioning import file_sha6, rubric_version

router = APIRouter()


def _grade_versions(mission: str, with_rubric: bool) -> tuple[str | None, str | None]:
    """(rubric_version, key_version) cho 1 lượt chấm — băm từ FILE trên đĩa NGAY lúc chấm (bytes thật
    sự nạp: cả L1 lẫn phiên chấm đều read_text() tươi mỗi lần, không cache). L1 code KHÔNG đọc rubric →
    with_rubric=False → rubric_version=None. key luôn dùng (L1 lẫn L2)."""
    md = MISSIONS_DIR / mission
    rv = rubric_version(md / "skills" / "rubric-cham.md") if with_rubric else None
    kv = file_sha6(md / "keys" / "answer-keys.json")
    return rv, kv


async def _layer1_for(t: Trace, mission: str, sid: str) -> tuple[dict, dict]:
    """L1 code ($0) for one answer: (l1_result, key). Shared by single-grade + batch-grade."""
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    static_ctx = ""
    try:
        async with httpx.AsyncClient() as c:
            r = await c.get(f"{cfg['tool_server']}/tools", timeout=5)
        static_ctx = r.text + "\n" + cfg.get("skill_text", "")
    except Exception:
        pass
    d = t.get(sid)
    key, _ = resolve_key(load_keys(MISSIONS_DIR / mission), d)
    key = key or {}
    # L6 (12/7): pick language-pack + domain-flags per mission config (default vi/bank →
    # byte-identical). load_pack reads language + config.grading.patterns; flags from config.grading.flags.
    pack = load_pack(cfg.get("language"), cfg)
    flags = (cfg.get("grading") or {}).get("flags") or None
    v = verify_session(t._events(sid), static_ctx, language=cfg.get("language"), cfg=cfg)
    red = v["summary"]["red_unsourced"]
    return layer1(d, key, red, pack, flags), key


def _spawn_grading_session(t: Trace, mission: str, sid: str, dossier: str, l1: dict,
                      model: str, author: str | None, provider: str | None = None) -> str:
    """SPAWN A GRADING SESSION for one answer (boss decision 12/7: every grading turn is a visible
    conversation — a batch grade is just N sessions in parallel). parent=the answer; the form is
    submitted via tool → grades. The reference score (code L1) is updated into the grades row after
    the session submits."""
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    rubric_p = MISSIONS_DIR / mission / "skills" / "rubric-cham.md"
    rubric = rubric_p.read_text() if rubric_p.exists() else ""
    bridge_factory = build_teacher_bridge(t, MISSIONS_DIR, mission, cfg, model, with_crm=True)
    d = t.get(sid)
    label = f"[CHẤM] bài {sid[:8]} · {d['question'][:70]}"
    first = (f"CHẤM BÀI session_id={sid} DƯỚI ĐÂY rồi nộp nop_phieu_cham.\n\n{dossier}")
    grading_sid = _spawn(mission, label, model, parent=sid, author=author, provider=provider,
                   tags=["grader", "grading"],
                   cfg_override={"skill_text": rubric + CHAM_MODE,
                                 "custom_bridge": bridge_factory, "feedback": False,
                                 "max_turns": 12, "max_budget_usd": 0.6},
                   first_message=first)

    async def _update_score() -> None:
        # wait for the session to submit the form → attach the reference score (code) to that grade
        for _ in range(120):
            await asyncio.sleep(3)
            row = t.conn.execute(
                "SELECT id, ref_score FROM grades WHERE session_id=? AND grader_session_id=?"
                " ORDER BY id DESC LIMIT 1", [sid, grading_sid]).fetchone()
            if row:
                if row["ref_score"] is None:
                    t.conn.execute("UPDATE grades SET ref_score=? WHERE id=?",
                                   [l1.get("ref_score"), row["id"]])
                    t.conn.commit()
                return
            s = _sessions.get(grading_sid)
            if s is None:   # session died/errored without submitting
                return

    asyncio.create_task(_update_score())
    return grading_sid


class GradeRequest(BaseModel):
    model: str = "sonnet"
    provider: str | None = None
    author: str | None = None


@router.post("/sessions/{sid}/grade")
async def grade_answer(sid: str, body: GradeRequest):
    """GRADE-ANSWER BUTTON — spawn a visible grading session (parent=the answer). FE jumps to the
    session to watch live; after grading, ask follow-ups right in the session."""
    t = _find_trace(sid)
    if not t:
        return {"error": "KHÔNG_CÓ", "reason": f"session '{sid}' không có trong sổ"}
    d = t.get(sid)
    mission = d["mission"]
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    l1, _key = await _layer1_for(t, mission, sid)
    dossier = await build_packet_text(t, MISSIONS_DIR, mission, sid, cfg)
    try:
        grading_sid = _spawn_grading_session(t, mission, sid, dossier, l1, body.model, body.author, body.provider)
    except KeyError as e:
        return {"error": "PROVIDER", "reason": str(e.args[0])}
    return {"grading_session": grading_sid, "session_id": sid, "mission": mission,
            "next": f"xem live tại phiên {grading_sid}; hỏi tiếp = POST /sessions/{grading_sid}/say"}


class AutoGrade(BaseModel):
    session_ids: list[str] | None = None
    batch_id: str | None = None
    dry_run: bool = True           # calibration mode: KHÔNG ghi sổ
    model: str = "sonnet"


@router.post("/missions/{mission}/autograde")
async def autograde(mission: str, body: AutoGrade):
    """BATCH GRADE (12/7 — boss merged the architecture): L1 code ($0) filters clear cases (writes
    scorer-L1); cases needing judgement → SPAWN A VISIBLE GRADING SESSION (N sessions in parallel —
    'a batch grade is just scaling up grading one conversation'). Forms submitted via tool → grades
    like a single grade. dry_run=true: run L1 only, no ledger write, no spawn."""
    t = _trace_for(mission)
    sids = body.session_ids or []
    if body.batch_id:
        sids += [s["id"] for s in t.list(mission, limit=200, batch_id=body.batch_id)]
    gv = t.sids_with_tag(sids, "grader")          # 1 query, tags column only — don't grade teacher sessions
    sids = [s for s in sids if s not in gv]
    if not sids:
        return {"error": "THIẾU_PARAM", "reason": "cần session_ids hoặc batch_id"}
    cfg = load_mission_cfg(MISSIONS_DIR, mission)

    results = []
    pending_judge: list[tuple[str, dict]] = []      # (sid, l1) cần phiên chấm
    for sid in sids:
        d = t.get(sid)
        multi = sum(1 for e in d["events"] if e["type"] == "user") > 1
        l1, key = await _layer1_for(t, mission, sid)
        # MULTI-TURN → luôn ép L2 (sếp chốt 14/7: chấm CÂU TRẢ LỜI lượt-cuối, bất-thường-mới-đi-sâu;
        # rẻ không lo — gói sub). Trước đây multi-turn KEYLESS bị vứt "chấm tay" (VỠ-2, verify phiên
        # thật 14/7: đáp đúng vẫn verdict=None) — bất đối xứng vô lý với single-turn-keyless (được
        # self-check). Nay: có key → L2 chấm theo key lượt-cuối (resolve_key đã lấy lượt cuối); keyless
        # → L2 self-check (teacher tự tra + đọc transcript, soi lượt trước khi bất thường). L1-counter
        # trộn lượt nên KHÔNG dùng verdict L1 cho multi-turn — chỉ L2.
        if multi:
            pending_judge.append((sid, l1))
            continue
        if key and l1["verdict"] is not None:
            r = {"session_id": sid, **l1}
            results.append(r)
            if not body.dry_run:
                rv, kv = _grade_versions(mission, with_rubric=False)   # L1 = key only, no rubric
                t.add_grade(sid, r, model="code", author="scorer-L1", rubric_version=rv, key_version=kv)
                for c in t.comments(sid):
                    if c["author"] in ("scorer-L1", "grader-chat"):
                        t.delete_comment(c["id"])
                t.add_comment(sid, None, r["verdict"], None,
                              f"[scorer-L1] {r.get('reason', '')}", "scorer-L1")
        else:
            pending_judge.append((sid, l1))

    session_map: dict[str, str] = {}
    if not body.dry_run:
        for sid, l1 in pending_judge:
            dossier = await build_packet_text(t, MISSIONS_DIR, mission, sid, cfg)
            session_map[sid] = _spawn_grading_session(t, mission, sid, dossier, l1, body.model, "scorer-lô")
        # wait for the sessions to submit forms (poll grades; 5-min timeout for the whole batch).
        # Check the exact PAIR (answer, the session just spawned) — NOT grader_session_id IS NOT NULL
        # globally (case BE-1 12/7: an answer already graded by an earlier session would be counted
        # 'done' unfairly). EARLY-EXIT when a session CANNOT submit anymore: terminal status
        # (idle/error/interrupted) OR it dropped out of _sessions. Key point (advisor caught 12/7):
        # _consume SWALLOWS SDK errors → a session out of budget / done-without-a-tool-call /
        # errored-mid-turn STAYS in _sessions with status idle/error → relying on 'p not in
        # _sessions' alone would hang the full 5'. Status only flips terminal at ResultMessage —
        # AFTER _handle_grade writes the grade (if submitted) → an already-submitted session is
        # caught by 'got' first, no race.
        def _is_done(s: str, p: str) -> bool:
            got = t.conn.execute(
                "SELECT 1 FROM grades WHERE session_id=? AND grader_session_id=? LIMIT 1",
                [s, p]).fetchone()
            if got:
                return True
            row = t.conn.execute("SELECT status FROM sessions WHERE id=?", [p]).fetchone()
            return (row is not None and row["status"] in ("idle", "error", "interrupted")) \
                or p not in _sessions
        for _ in range(100):
            await asyncio.sleep(3)
            if all(_is_done(sid, grading_sid) for sid, grading_sid in session_map.items()):
                break
        for sid, grading_sid in session_map.items():
            row = t.conn.execute(
                "SELECT verdict, reason, labels, ref_score FROM grades WHERE session_id=?"
                " AND grader_session_id=? ORDER BY id DESC LIMIT 1", [sid, grading_sid]).fetchone()
            if row:
                results.append({"session_id": sid, "verdict": row["verdict"], "layer": 2,
                                "reason": row["reason"], "labels": json.loads(row["labels"] or "[]"),
                                "ref_score": row["ref_score"], "grading_session": grading_sid})
            else:
                results.append({"session_id": sid, "verdict": None, "layer": 2,
                                "reason": "phiên chấm chưa nộp phiếu (xem phiên)",
                                "grading_session": grading_sid, "scorer_error": True})
    else:
        for sid, l1 in pending_judge:
            results.append({"session_id": sid, **l1, "layer": 2,
                            "reason": "(dry_run) cần phiên chấm — " + str(l1.get("escalate_to_l2"))})
    return {"mission": mission, "dry_run": body.dry_run, "n": len(results),
            "grading_session": session_map, "results": results}


# ---------- tab GIÁO VIÊN (11/7) ----------

@router.get("/missions/{mission}/grades")
async def grades_list(mission: str, verdict: str | None = None, asking_only: bool = False,
                      grader_sid: str | None = None, tag: str | None = None):
    """List of graded answers (latest turn per answer). grader_sid = only answers THAT TEACHER
    SESSION graded (each session has its own list — boss 12/7); empty = the whole ledger.
    tag = scope to one train round (session tag); empty = all rounds."""
    return {"mission": mission,
            "graded": _trace_for(mission).grades_list(mission, verdict, asking_only, grader_sid, tag)}


@router.get("/missions/{mission}/grades/{sid}")
async def grade_detail(mission: str, sid: str):
    """ONE GRADED-ANSWER DOSSIER — 3 pieces side by side: grading packet (machine-provided) + the
    grading form (scorer-submitted, every turn) + the student feedback form. Plus answer key + the
    final answer to compare against."""
    t = _trace_for(mission)
    d = t.get(sid)
    if not d:
        return {"error": "KHÔNG_CÓ", "reason": f"session '{sid}' không có trong sổ mission này"}
    g = t.grade_get(sid)
    key, _ = resolve_key(load_keys(MISSIONS_DIR / mission), d)
    student_feedbacks = [f for f in t.feedback_list(mission) if f["session_id"] == sid]
    ans = t.answer(sid) or {}
    return {"session_id": sid, "question": d["question"], "model": d["model"],
            "provider": d.get("provider"), "batch_id": d.get("batch_id"),
            "verdict_ledger": d.get("verdict"), "verdict_by": d.get("verdict_by"),
            "final_answer": (ans.get("turns") or [{}])[-1].get("answer"),
            "machine_grade": g,                       # None = not yet machine-graded
            "answer_key": key,
            "student_feedback": student_feedbacks,
            "comments": d["comments"]}


@router.get("/missions/{mission}/grade-stats")
async def grade_stats(mission: str, tag: str | None = None):
    """Student-answer stats: per-question × per-model (2 tiers), % machine-asked, cost.
    tag = scope to one train round (session tag); empty = all rounds."""
    return _trace_for(mission).grade_stats(mission, tag)


@router.get("/missions/{mission}/round-report")
async def round_report(mission: str, tag: str, compare: str | None = None):
    """ONE read-only page per train round (6 blocks: verdict/label dist, stratified sample reasons,
    feedback dist, cross-view, round notes). compare=B adds per-cell delta A−B on verdict/label dist.
    Replaces the orchestrator's ad-hoc scripts — machine tidies the tray, judgement is the human's."""
    return _trace_for(mission).round_report(mission, tag, compare)


@router.get("/missions/{mission}/rubric")
async def rubric_get(mission: str):
    p = MISSIONS_DIR / mission / "skills" / "rubric-cham.md"
    return PlainTextResponse(p.read_text() if p.exists() else "", media_type="text/markdown")


@router.get("/missions/{mission}/grading-labels")
async def grading_labels_get(mission: str):
    """GRADING LABELS (chips) in effect for a mission — one source for FE replacing the hardcoded
    QUICK_CHIPS (additive 12/7). To change labels, declare config.grading.labels; FE self-updates."""
    import yaml
    cfg_file = MISSIONS_DIR / mission / "config.yaml"
    cfg = (yaml.safe_load(cfg_file.read_text()) or {}) if cfg_file.exists() else {}
    return {"mission": mission, "labels": grading_labels(cfg)}


class Precedent(BaseModel):
    text: str
    author: str | None = None


@router.post("/missions/{mission}/rubric/precedent")
async def rubric_precedent(mission: str, body: Precedent):
    """SIGN CASE LAW — a judgement from grader-chat/the queue flows into the live rubric, not lost
    in chat. Appended to the end of the CASE-LAW section (before KHI PHÂN VÂN), dated + signed — auditable."""
    p = MISSIONS_DIR / mission / "skills" / "rubric-cham.md"
    if not p.exists():
        return {"error": "KHÔNG_CÓ_RUBRIC", "reason": f"{p} chưa tồn tại"}
    line = f"- [{time.strftime('%d/%m')} · {body.author or 'người chấm'}] {body.text.strip()}"
    content = p.read_text()
    marker = "\n## KHI PHÂN VÂN"
    if marker in content:
        content = content.replace(marker, f"{line}\n{marker}", 1)
    else:
        content = content.rstrip() + "\n" + line + "\n"
    p.write_text(content)
    return {"ok": True, "precedent": line, "rubric": str(p)}
