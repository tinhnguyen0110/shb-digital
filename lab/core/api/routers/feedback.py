"""Router feedback (L2 refactor 12/7 — split from api/app.py).
Path + response shape UNCHANGED. State/helper chung ở api.deps."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from api.deps import _load_all_traces, _trace_for, _traces

router = APIRouter()


class FeedbackReview(BaseModel):
    review: dict            # {suggestion_key/idx: {severity: cao|xem-xét|bỏ, has_trace?: bool, note?}}
    author: str | None = None


@router.get("/missions/{mission}/feedback")
async def feedback_list(mission: str):
    """Student forms (with auto trace cross-check) + coverage — conversations without a form show immediately."""
    t = _trace_for(mission)
    return {"coverage": t.feedback_coverage(mission), "feedbacks": t.feedback_list(mission)}


@router.post("/feedback/{fid}/review")
async def feedback_review(fid: int, body: FeedbackReview):
    """The GRADER judges each suggestion in a form (mức_độ high/review/drop) — one combined review."""
    _load_all_traces()
    for t in _traces.values():
        if t.review_feedback(fid, body.review, body.author):
            return {"ok": True}
    return {"error": "KHÔNG_THẤY"}


@router.get("/missions/{mission}/feedback/aggregate")
async def feedback_aggregate(mission: str, tag: str | None = None):
    """AGGREGATE v2 forms: multiple-choice → COUNT (X/N per closed question) + suggestions with ≥2
    witnesses. Logic in store.feedback_aggregate (shared with round-report). tag = scope to a round."""
    return _trace_for(mission).feedback_aggregate(mission, tag)
