"""Router missions — export/toolcall/skill/models/missions (L2 refactor 12/7 — split from api/app.py).
Path + response shape UNCHANGED. State/helper chung ở api.deps."""
from __future__ import annotations

import time

import httpx
import yaml
from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from api.deps import MISSIONS_DIR, PROVIDERS, _trace_for
from config import load_mission_cfg
from versioning import compose_tool_version, dir_sha6, file_sha6, rubric_version, skill_version

router = APIRouter()


@router.get("/missions/{mission}/export")
async def mission_export(mission: str, format: str = "jsonl", include_archived: bool = False):
    """Export the LEDGER (F5) → feed the train loop. jsonl = full record (turns+comments) · csv = flat."""
    import csv
    import io
    import json as _json
    recs = _trace_for(mission).export_records(mission, include_archived)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    if format == "csv":
        cols = ["session_id", "started_at", "model", "skill_version", "status", "batch_id",
                "author", "question", "answer_final", "verdict", "verdict_by", "labels",
                "cost_usd", "num_turns", "input_tokens", "output_tokens", "cache_read_tokens",
                "error", "archived"]
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in recs:
            w.writerow({**r, "labels": ";".join(r["labels"])})
        return PlainTextResponse(buf.getvalue(), media_type="text/csv", headers={
            "Content-Disposition": f'attachment; filename="{mission}-{stamp}.csv"'})
    if format != "jsonl":
        return {"error": "SAI_PARAM", "reason": f"format '{format}' — chỉ nhận jsonl | csv"}
    body = "\n".join(_json.dumps(r, ensure_ascii=False) for r in recs)
    return PlainTextResponse(body, media_type="application/x-ndjson", headers={
        "Content-Disposition": f'attachment; filename="{mission}-{stamp}.jsonl"'})


# ---------- playground (C2) + skill viewer (D2) + missions ----------

class ToolCall(BaseModel):
    name: str
    args: dict = {}


@router.post("/missions/{mission}/toolcall")
async def playground_call(mission: str, body: ToolCall):
    """Call the mission's tool server DIRECTLY (single-source with the MCP bridge) — side channel, no session involved."""
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    async with httpx.AsyncClient() as c:
        r = await c.post(f"{cfg['tool_server']}/call",
                         json={"name": body.name, "args": body.args}, timeout=30)
    return r.json()


@router.get("/missions/{mission}/skill")
async def get_skill(mission: str):
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    p = cfg["skill_path"]
    if not p.exists():
        return {"error": "KHÔNG_THẤY", "reason": str(p)}
    import time as _t
    return {"path": str(p), "version": _t.strftime("%Y-%m-%dT%H:%M:%S", _t.localtime(p.stat().st_mtime)),
            "text": p.read_text()}


@router.get("/models")
async def list_models():
    """MODEL TIER LADDER for the testlab dropdown + floor-test — read from configs/_base_.yaml
    (tunable, not hardcoded). Plus per-mission defaults so the FE preselects correctly."""
    base = MISSIONS_DIR.parent / "configs" / "_base_.yaml"
    models = []
    if base.exists():
        models = (yaml.safe_load(base.read_text()) or {}).get("models") or []
    if not models:
        models = [{"id": m, "role": None} for m in ("haiku", "sonnet", "opus")]
    defaults = {m["mission"]: m["model"] for m in (await list_missions())["missions"]}
    PROVIDERS.reload()
    return {"models": models, "default_by_mission": defaults,
            "providers": PROVIDERS.public_view(),
            "provider_default": PROVIDERS.default_name(),
            "note": "cost_usd do SDK tính theo giá Anthropic — provider ngoài (zai...) KHÔNG TIN số này",
            "source": str(base) if base.exists() else "(fallback trong code — thiếu _base_.yaml)"}


@router.get("/missions")
async def list_missions():
    out = []
    for cfg_file in MISSIONS_DIR.glob("*/config.yaml"):
        cfg = yaml.safe_load(cfg_file.read_text()) or {}
        if cfg.get("student"):
            out.append({"mission": cfg_file.parent.name,
                        "model": cfg["student"].get("model", "sonnet"),
                        "tool_server": cfg["student"].get("tool_server")})
    return {"missions": out}


# ---------- round notes (13/7): orchestrator's per-round write-up IN the ledger ----------

class RoundNote(BaseModel):
    tag: str
    note: str
    author: str | None = None


@router.post("/missions/{mission}/round-notes")
async def add_round_note(mission: str, body: RoundNote):
    """Write the orchestrator's round write-up (clusters, candidate cases, proposals) into the
    ledger so it shows in the UI next to the data, not only in chat."""
    nid = _trace_for(mission).add_round_note(mission, body.tag, body.note, body.author)
    return {"ok": True, "id": nid}


@router.get("/missions/{mission}/round-notes")
async def get_round_notes(mission: str, tag: str | None = None):
    """Round notes for a mission, newest first. tag = scope to one round; empty = all."""
    return {"mission": mission, "notes": _trace_for(mission).round_notes(mission, tag)}


@router.delete("/missions/{mission}/round-notes/{note_id}")
async def delete_round_note(mission: str, note_id: int):
    """Delete one round note by id (self-service cleanup — e.g. a mistaken test note)."""
    ok = _trace_for(mission).delete_round_note(mission, note_id)
    return {"ok": ok} if ok else {"error": "KHÔNG_CÓ", "reason": f"note id {note_id} không có trong {mission}"}


@router.get("/missions/{mission}/tags")
async def mission_tags(mission: str):
    """Distinct session tags — for the train-round dropdown (FE picks a round to scope views)."""
    return {"mission": mission, "tags": _trace_for(mission).distinct_tags(mission)}


@router.get("/missions/{mission}/registry")
async def mission_registry(mission: str):
    """VERSION-LOCK (13/7): version của MỌI mảnh đang phục vụ 1 mission — 5 version live + bộ dò 'quên
    restart' tool server.
    - live.skill/rubric/key_version: băm FILE trên đĩa NGAY (nguồn sự thật là đĩa cho các mảnh core nạp).
    - live.tool_version/world_version: tool server TỰ KHAI qua /health = code PROCESS đang chạy.
    - disk_tool_version: băm tools/ trên đĩa (dir_sha6 CHUẨN, khớp thuật toán server).
    - stale_tool_server: process ≠ đĩa → ĐÃ SỬA tool nhưng CHƯA restart :8950 (bẫy hay dính nhất)."""
    md = MISSIONS_DIR / mission
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    live_tool = live_world = None
    ts = cfg.get("tool_server")
    if ts:
        try:
            async with httpx.AsyncClient() as c:
                h = (await c.get(f"{ts.rstrip('/')}/health", timeout=2.0)).json()
            live_tool, live_world = h.get("code_version"), h.get("world_version")
        except Exception:
            pass                        # server down/cũ → tool/world_version live = None (không chặn)
    # phủ builtin: hậu tố +b GIỐNG nhau cả 2 vế → triệt tiêu khi so stale (đúng nghĩa: :8950 không phục
    # vụ builtin nên không thể stale vì builtin), nhưng tool_version GHI RA phản ánh cả code builtin.
    bt = cfg.get("builtin_tools")
    live_tool = compose_tool_version(live_tool, bt)
    disk_tool = compose_tool_version(dir_sha6(md / "tools"), bt) if (md / "tools").exists() else None
    # stale CHỈ khẳng định khi BIẾT cả hai; server không khai (None) → 'unknown', không vu oan stale.
    stale = (live_tool is not None and disk_tool is not None and live_tool != disk_tool)
    return {
        "mission": mission,
        "live": {
            "skill_version": skill_version(cfg["skill_path"]),
            "tool_version": live_tool,
            "world_version": live_world,
            "rubric_version": rubric_version(md / "skills" / "rubric-cham.md"),
            "key_version": file_sha6(md / "keys" / "answer-keys.json"),
        },
        "disk_tool_version": disk_tool,
        "stale_tool_server": stale,
        "tool_server_reachable": live_tool is not None,
    }
