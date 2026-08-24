"""Router teacher — grader-chat + teacher-session (L2 refactor 12/7 — split from api/app.py).
Path + response shape UNCHANGED. State/helper chung ở api.deps."""
from __future__ import annotations

import time

from fastapi import APIRouter
from pydantic import BaseModel

from api.deps import MISSIONS_DIR, _find_trace, _spawn, _trace_for
from config import load_mission_cfg
from grading.teacher import build_packet_text, build_teacher_bridge, TEACHER_MODE

router = APIRouter()


class GraderChat(BaseModel):
    question: str | None = None   # câu hỏi mở đầu; trống = giáo viên tóm căn cứ phán rồi chờ
    model: str = "sonnet"
    provider: str | None = None
    author: str | None = None


_GRADER_CHAT_MODE = """

# CHẾ ĐỘ HỘI THOẠI VỚI NGƯỜI CHẤM (không phải chấm bài mới)
Bạn nhận HỒ SƠ một bài ĐÃ chấm (gói chấm + transcript + phán đã ra + phiếu học sinh).
Nhiệm vụ: trả lời câu hỏi của người chấm về phán quyết. Luật:
- Mọi câu trả lời phải chỉ NGUỒN: answer key / bảng nguồn per-token / transcript / án lệ nào.
- Người chấm chỉ ra chỗ rubric thiếu hoặc phán sai → nhận định trung thực, rồi đề xuất
  DỰ THẢO ÁN LỆ đúng 1 dòng (bắt đầu bằng "DỰ THẢO ÁN LỆ:") để người chấm ký —
  KHÔNG tự coi là có hiệu lực.
- Không có tool nào trong phiên này — chỉ hội thoại. Không chấm lại, không đổi verdict;
  quyền đổi verdict thuộc người chấm.
"""


@router.post("/sessions/{sid}/grader-chat")
async def grader_chat(sid: str, body: GraderChat):
    """ASK THE TEACHER per-answer — open a session that reloads EXACTLY the grading packet the scorer
    saw + the judgement already made. Runs on the same runtime (tag grader, parent=the answer) →
    tracing/cost/comment for free."""
    t = _find_trace(sid)
    if not t:
        return {"error": "KHÔNG_CÓ", "reason": f"session '{sid}' không có trong sổ"}
    d = t.get(sid)
    mission = d["mission"]
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    rubric_p = MISSIONS_DIR / mission / "skills" / "rubric-cham.md"
    rubric = rubric_p.read_text() if rubric_p.exists() else ""
    packet = (await build_packet_text(t, MISSIONS_DIR, mission, sid, cfg)
              + "\n\n---\nCâu hỏi của người chấm: "
              + (body.question or "Tóm căn cứ phán trong 3 dòng (mỗi dòng kèm nguồn), rồi chờ câu hỏi."))
    label = f"[GIÁO VIÊN] bài {sid[:8]} · {d['question'][:70]}"
    try:
        new_sid = _spawn(mission, label, body.model, parent=sid, author=body.author,
                         provider=body.provider, tags=["grader"],
                         cfg_override={"skill_text": rubric + _GRADER_CHAT_MODE,
                                       "no_tools": True, "feedback": False,
                                       "max_turns": 30, "max_budget_usd": 1.0},
                         first_message=packet)
    except KeyError as e:
        return {"error": "PROVIDER", "reason": str(e.args[0])}
    return {"session_id": new_sid, "parent": sid, "mission": mission,
            "next": f"chat tiếp qua POST /sessions/{new_sid}/say (role=user)"}


class TeacherSession(BaseModel):
    model: str = "sonnet"
    provider: str | None = None
    author: str | None = None
    question: str | None = None   # lượt đầu; trống = giáo viên tự điểm sổ rồi chờ


@router.post("/missions/{mission}/teacher-session")
async def teacher_session(mission: str, body: TeacherSession):
    """TEACHER SESSION (boss decision 12/7) — one live conversation, with TOOLS to read the ledger +
    submit forms. Two ways to feed an answer: the teacher calls tools · the grader pastes directly.
    Keep chatting = /say role=user."""
    cfg = load_mission_cfg(MISSIONS_DIR, mission)
    rubric_p = MISSIONS_DIR / mission / "skills" / "rubric-cham.md"
    rubric = rubric_p.read_text() if rubric_p.exists() else ""
    t = _trace_for(mission)
    # with_crm: the teacher self-checks data when needed (boss 12/7 — can grade key-less questions too)
    bridge_factory = build_teacher_bridge(t, MISSIONS_DIR, mission, cfg, body.model, with_crm=True)
    label = f"[GIÁO VIÊN] phiên chấm {time.strftime('%d/%m %H:%M')}"
    first = body.question or ("Mở phiên chấm. Điểm sổ nhanh bằng xem_danh_sach_bai "
                              "(tổng + máy hỏi + chưa chấm), tóm 3-4 dòng rồi chờ bài.")
    try:
        sid = _spawn(mission, label, body.model, author=body.author, provider=body.provider,
                     tags=["grader"],
                     cfg_override={"skill_text": rubric + TEACHER_MODE,
                                   "custom_bridge": bridge_factory, "feedback": False,
                                   "max_turns": 100, "max_budget_usd": 3.0},
                     first_message=first)
    except KeyError as e:
        return {"error": "PROVIDER", "reason": str(e.args[0])}
    return {"session_id": sid, "mission": mission,
            "next": f"chat qua POST /sessions/{sid}/say (role=user)"}
