"""Router templates + batches (L2 refactor 12/7 — split from api/app.py).
Path + response shape UNCHANGED. State/helper chung ở api.deps."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from api.deps import MISSIONS_DIR, _load_all_traces, _spawn, _trace_for, _traces
from config import load_mission_cfg

router = APIRouter()


# ---------- templates CRUD (E1) ----------

class TemplateBody(BaseModel):
    name: str
    items: list[dict]              # [{question, expected?, group?}]
    author: str | None = None


@router.get("/missions/{mission}/templates")
async def templates_list(mission: str):
    return {"templates": _trace_for(mission).template_list(mission)}


@router.post("/missions/{mission}/templates")
async def template_create(mission: str, body: TemplateBody):
    tid = _trace_for(mission).template_create(mission, body.name, body.items, body.author)
    return {"ok": True, "template_id": tid}


@router.get("/templates/{tid}")
async def template_get(tid: str):
    _load_all_traces()
    for t in _traces.values():
        tpl = t.template_get(tid)
        if tpl:
            return tpl
    return {"error": "KHÔNG_THẤY"}


@router.put("/templates/{tid}")
async def template_update(tid: str, body: TemplateBody):
    _load_all_traces()
    for t in _traces.values():
        if t.template_update(tid, body.name, body.items):
            return {"ok": True}
    return {"error": "KHÔNG_THẤY"}


@router.delete("/templates/{tid}")
async def template_delete(tid: str):
    _load_all_traces()
    for t in _traces.values():
        if t.template_delete(tid):
            return {"ok": True}
    return {"error": "KHÔNG_THẤY"}


# ---------- batches (E2/E3 — snapshot at run time, 1 session per question) ----------

class NewBatch(BaseModel):
    template_id: str | None = None
    items: list[dict] | None = None   # hoặc truyền câu trực tiếp
    name: str = ""
    model: str | None = None
    author: str | None = None
    provider: str | None = None
    tags: list[str] | None = None   # gắn cho CẢ batch — mỗi session nhận tags này để query ở list


@router.post("/missions/{mission}/batches")
async def batch_create(mission: str, body: NewBatch):
    t = _trace_for(mission)
    items = body.items
    if body.template_id:
        tpl = t.template_get(body.template_id)
        if not tpl:
            return {"error": "KHÔNG_THẤY", "reason": f"template '{body.template_id}'"}
        items = tpl["items"]                  # SNAPSHOT tại đây (V4)
        name = body.name or tpl["name"]
    else:
        name = body.name or "batch lẻ"
    if not items:
        return {"error": "THIẾU_PARAM", "reason": "Cần template_id hoặc items."}
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    model = body.model or cfg["model"]
    bid = t.batch_create(mission, body.template_id, name, model, items, body.author, body.tags)
    try:
        sids = [_spawn(mission, it["question"], model, batch_id=bid, author=body.author,
                       provider=body.provider, tags=body.tags)
                for it in items]
    except KeyError as e:
        return {"error": "PROVIDER", "reason": str(e.args[0]),
                "next": "GET /models xem danh sách provider + has_key"}
    return {"ok": True, "batch_id": bid, "sessions": sids}


@router.get("/missions/{mission}/batches")
async def batch_list(mission: str):
    return {"batches": _trace_for(mission).batch_list(mission)}


@router.get("/batches/{bid}")
async def batch_get(bid: str):
    _load_all_traces()
    for t in _traces.values():
        b = t.batch_get(bid)
        if b:
            return b
    return {"error": "KHÔNG_THẤY"}
