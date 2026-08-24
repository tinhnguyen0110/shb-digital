"""Router comments & verdict (L2 refactor 12/7 — split from api/app.py).
Path + response shape UNCHANGED. State/helper chung ở api.deps."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from api.deps import _find_trace

router = APIRouter()


# ---------- comments & verdict (B5/B6/C4 — append, author nullable) ----------

class NewComment(BaseModel):
    event_seq: int | None = None   # null = comment mức conversation
    verdict: str | None = None     # ✓ | ✗ | ⚠
    labels: list[str] | None = None
    text: str | None = None
    author: str | None = None


class SetVerdict(BaseModel):
    verdict: str | None = None     # null = bỏ chấm
    author: str | None = None


@router.post("/sessions/{sid}/comments")
async def add_comment(sid: str, body: NewComment):
    t = _find_trace(sid)
    if not t:
        return {"error": "KHÔNG_THẤY"}
    cid = t.add_comment(sid, body.event_seq, body.verdict, body.labels, body.text, body.author)
    return {"ok": True, "comment_id": cid}


@router.get("/sessions/{sid}/comments")
async def get_comments(sid: str):
    t = _find_trace(sid)
    return {"comments": t.comments(sid)} if t else {"error": "KHÔNG_THẤY"}


@router.post("/sessions/{sid}/verdict")
async def set_verdict(sid: str, body: SetVerdict):
    t = _find_trace(sid)
    if not t:
        return {"error": "KHÔNG_THẤY"}
    return t.set_verdict(sid, body.verdict, body.author)   # trả old để UI hiện trước khi đè (V3)


@router.delete("/sessions/{sid}/comments/{cid}")
async def delete_comment(sid: str, cid: int):
    """Delete one comment (D7) — the overall verdict re-syncs from the latest remaining conversation-level comment.
    Route is per-session (not top-level): comment id is AUTOINCREMENT per-DB, so missions collide on ids."""
    t = _find_trace(sid)
    if not t:
        return {"error": "KHÔNG_THẤY", "reason": f"session {sid}"}
    own = t.conn.execute("SELECT session_id FROM comments WHERE id=?", [cid]).fetchone()
    if not own or own["session_id"] != sid:
        return {"error": "KHÔNG_THẤY", "reason": f"comment {cid} không thuộc session {sid}"}
    return {"ok": True, **t.delete_comment(cid)}
