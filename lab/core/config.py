"""Read a mission's config.yaml — the SOLE GATE core↔mission (contract §1.5 REFACTOR-PLAN).

Split from student.py (L0 refactor 12/7): load_mission_cfg is shared by runtime + api + grading,
kept separate so every layer imports one source.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_mission_cfg(missions_dir: Path, mission: str, store: str | None = None) -> dict[str, Any]:
    import yaml
    cfg = yaml.safe_load((missions_dir / mission / "config.yaml").read_text()) or {}
    st = cfg.get("student") or {}
    skill_path = missions_dir / mission / st.get("skill", "skills/rm-copilot/SKILL.md")
    user_ctx = (st.get("user_context") or "").strip()
    # store override (multi-tenant, 14/7): harness cấp store nào thì render user_context store đó.
    # Ưu tiên user_context_template (có "{store}") khi POST /sessions truyền store; không truyền →
    # giữ user_context default. Identity là harness cấp — học sinh KHÔNG tự đoán store.
    if store:
        tmpl = (st.get("user_context_template") or user_ctx).strip()
        user_ctx = tmpl.format(store=store) if "{store}" in tmpl else user_ctx
    skill_text = skill_path.read_text() if skill_path.exists() else ""
    if user_ctx:
        # identity is harness-provided — sits ABOVE the skill (skill = the general craft, identity = this session)
        skill_text = f"# BỐI CẢNH PHIÊN (harness cấp)\n{user_ctx}\n\n{skill_text}"
    return {
        "tool_server": st.get("tool_server", "http://localhost:8950"),
        "skill_path": skill_path,
        "skill_text": skill_text,
        "model": st.get("model", "sonnet"),
        "max_turns": int(st.get("max_turns", 10)),
        "max_budget_usd": float(st.get("max_budget_usd", 0.5)),
        "feedback": bool(st.get("feedback", False)),
        # Phase B #1 (13/7): core builtins a mission opts into (e.g. [calc]) — mounted by the bridge
        "builtin_tools": list(st.get("builtin_tools") or []),
        # Phase B #2: mission-specific feedback form (JSON Schema file, mission-relative path).
        # None → core default _FEEDBACK_SCHEMA (vi). ASCII property keys — API rule 11/7.
        "feedback_schema": (json.loads((missions_dir / mission / st["feedback_schema_file"]).read_text())
                            if st.get("feedback_schema_file") else None),
        "trace_db": missions_dir / mission / "ledger" / "trace.db",
        # L6 (12/7): surface language + grading section so grader/verify pick the right pack
        # (§1.5 config-contract). Default vi = the current domain → old missions byte-identical.
        "language": cfg.get("language", "vi"),
        "grading": cfg.get("grading") or {},
    }
