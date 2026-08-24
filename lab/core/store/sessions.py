"""Trace mixin — split from db.py (L1 refactor 12/7). Composed in store/db.py.
Do NOT import other mixins (avoid a cycle); import only store.base. Cross-mixin calls resolve via self."""
from __future__ import annotations

import json
import uuid
from typing import Any

from store.base import TraceBase, _now


class SessionsMixin:

    # ---------- sessions & events ----------

    def new_session(self, mission: str, question: str, skill_version: str, model: str,
                    batch_id: str | None = None, parent: str | None = None,
                    author: str | None = None, provider: str | None = None,
                    tags: list[str] | None = None,
                    tool_version: str | None = None, world_version: str | None = None) -> str:
        # tool_version/world_version (13/7): tool server TỰ KHAI qua /health lúc spawn — null nếu server
        # cũ chưa trả (không chặn spawn). Additive, mọi caller cũ vẫn chạy (2 tham số cuối mặc định None).
        sid = uuid.uuid4().hex[:12]
        self.conn.execute(
            "INSERT INTO sessions (id, mission, question, skill_version, tool_version, world_version,"
            " model, started_at, batch_id, parent_session_id, author, provider, tags)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [sid, mission, question, skill_version, tool_version, world_version, model, _now(),
             batch_id, parent, author, provider,
             json.dumps(tags, ensure_ascii=False) if tags else None])
        self.conn.commit()
        self._seq[sid] = 0
        return sid


    def set_status(self, sid: str, status: str, **fields: Any) -> None:
        sets, vals = ["status = ?"], [status]
        for k, v in fields.items():
            sets.append(f"{k} = ?"); vals.append(v)
        if status in ("done", "error", "interrupted"):
            sets.append("ended_at = ?"); vals.append(_now())
        self.conn.execute(f"UPDATE sessions SET {', '.join(sets)} WHERE id = ?", vals + [sid])
        self.conn.commit()


    def get(self, sid: str) -> dict[str, Any] | None:
        s = self.conn.execute("SELECT * FROM sessions WHERE id=?", [sid]).fetchone()
        if not s:
            return None
        return {**dict(s), "events": self._events(sid),
                "comments": self.comments(sid)}


    def sids_with_tag(self, sids: list[str], tag: str) -> set[str]:
        """Set of sids that HAVE the tag — 1 query, reads ONLY the tags column (doesn't load events like get()).
        Used to filter teacher sessions out of a grading batch (BE-1 12/7: replaces 2×t.get/sid + substring compare)."""
        if not sids:
            return set()
        ph = ",".join("?" * len(sids))
        rows = self.conn.execute(
            f"SELECT id FROM sessions WHERE id IN ({ph}) AND tags LIKE ?",
            sids + [f'%"{tag}"%']).fetchall()
        return {r[0] for r in rows}

    def distinct_tags(self, mission: str) -> list[str]:
        """Distinct session tags in a mission, sorted — for the train-round dropdown (13/7).
        tags is a per-session JSON array; flatten in Python (robust across SQLite JSON support)."""
        tags: set[str] = set()
        for (raw,) in self.conn.execute(
                "SELECT tags FROM sessions WHERE mission=? AND tags IS NOT NULL", [mission]):
            try:
                tags.update(json.loads(raw))
            except (ValueError, TypeError):
                pass
        return sorted(tags)


    def list(self, mission: str | None = None, limit: int = 50, status: str | None = None,
             model: str | None = None, verdict: str | None = None, q: str | None = None,
             batch_id: str | None = None, since: str | None = None,
             include_archived: bool = False, tag: str | None = None,
             exclude_tag: str | None = None) -> list[dict[str, Any]]:
        where, p = ["1=1"], []
        if not include_archived:
            where.append("(archived IS NULL OR archived = '')")
        for col, val in (("mission", mission), ("status", status), ("model", model),
                         ("verdict", verdict), ("batch_id", batch_id)):
            if val:
                where.append(f"{col} = ?"); p.append(val)
        if q:
            where.append("question LIKE ?"); p.append(f"%{q}%")
        if since:
            where.append("started_at > ?"); p.append(since)
        if tag:
            where.append("tags LIKE ?"); p.append(f'%"{tag}"%')
        if exclude_tag:
            # separate the 2 KINDS of conversation (boss 12/7): the student Chat tab excludes teacher ones
            where.append("(tags IS NULL OR tags NOT LIKE ?)"); p.append(f'%"{exclude_tag}"%')
        p.append(limit)
        # has_lead_note (G4): a sample-contamination flag right on the list row — the card shows 👤, stats filter clean samples
        return [dict(r) for r in self.conn.execute(
            f"SELECT s.*, EXISTS(SELECT 1 FROM events e WHERE e.session_id = s.id"
            f" AND e.type = 'lead_note') AS has_lead_note"
            f" FROM sessions s WHERE {' AND '.join(where)}"
            f" ORDER BY started_at DESC LIMIT ?", p)]

    # ---------- archive / delete (A8 — bulk) ----------


    # ---------- archive / delete (A8 — bulk) ----------

    def set_archived(self, sids: list[str], archived: bool) -> int:
        ph = ",".join("?" * len(sids))
        cur = self.conn.execute(
            f"UPDATE sessions SET archived = ? WHERE id IN ({ph})",
            [_now() if archived else None] + sids)
        self.conn.commit()
        return cur.rowcount


    def delete_sessions(self, sids: list[str]) -> int:
        """Hard delete — for test junk. If a sample is already in the stats, ARCHIVE it, don't delete."""
        ph = ",".join("?" * len(sids))
        self.conn.execute(f"DELETE FROM events WHERE session_id IN ({ph})", sids)
        self.conn.execute(f"DELETE FROM comments WHERE session_id IN ({ph})", sids)
        cur = self.conn.execute(f"DELETE FROM sessions WHERE id IN ({ph})", sids)
        self.conn.commit()
        for sid in sids:
            self._seq.pop(sid, None)
        return cur.rowcount

    # ---------- comments & verdict (append — V3; verdict tổng TỰ SYNC từ comment B5) ----------

