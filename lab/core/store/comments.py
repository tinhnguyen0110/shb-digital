"""Trace mixin — split from db.py (L1 refactor 12/7). Composed in store/db.py.
Do NOT import other mixins (avoid a cycle); import only store.base. Cross-mixin calls resolve via self."""
from __future__ import annotations

import json
import uuid
from typing import Any

from store.base import _now


class CommentsMixin:

    # ---------- comments & verdict (append — V3; verdict tổng TỰ SYNC từ comment B5) ----------

    def add_comment(self, sid: str, event_seq: int | None, verdict: str | None,
                    labels: list[str] | None, text: str | None, author: str | None) -> int:
        cur = self.conn.execute(
            "INSERT INTO comments (session_id, event_seq, verdict, labels, text, author, ts)"
            " VALUES (?,?,?,?,?,?,?)",
            [sid, event_seq, verdict, json.dumps(labels or [], ensure_ascii=False), text, author, _now()])
        # B5 (steered 11/7 after a UI bug): the verdict judges the WHOLE CONVERSATION, event_seq is
        # just the ANCHOR for the comment (grade right at the bubble like the mock) → having a verdict
        # syncs the overall one, wherever it's anchored
        if verdict:
            self.conn.execute("UPDATE sessions SET verdict=?, verdict_by=?, verdict_at=? WHERE id=?",
                              [verdict, author, _now(), sid])
        self.conn.commit()
        return cur.lastrowid


    def comments(self, sid: str) -> list[dict[str, Any]]:
        out = []
        for r in self.conn.execute("SELECT * FROM comments WHERE session_id=? ORDER BY id", [sid]):
            d = dict(r)
            d["labels"] = json.loads(d["labels"] or "[]")
            out.append(d)
        return out


    def delete_comment(self, cid: int) -> dict[str, Any] | None:
        """Delete one comment (D7). If it's a conversation-level comment with a verdict → RE-SYNC the
        overall verdict per rule B5: take the LATEST remaining conversation-level comment with a verdict (none → ungrade)."""
        row = self.conn.execute("SELECT * FROM comments WHERE id=?", [cid]).fetchone()
        if not row:
            return None
        self.conn.execute("DELETE FROM comments WHERE id=?", [cid])
        resynced = None
        if row["verdict"]:
            last = self.conn.execute(
                "SELECT verdict, author, ts FROM comments WHERE session_id=?"
                " AND verdict IS NOT NULL ORDER BY id DESC LIMIT 1", [row["session_id"]]).fetchone()
            self.conn.execute("UPDATE sessions SET verdict=?, verdict_by=?, verdict_at=? WHERE id=?",
                              [last["verdict"] if last else None, last["author"] if last else None,
                               last["ts"] if last else None, row["session_id"]])
            resynced = last["verdict"] if last else None
        self.conn.commit()
        return {"deleted": cid, "session_id": row["session_id"], "verdict_sau_resync": resynced}


    def set_verdict(self, sid: str, verdict: str | None, author: str | None) -> dict[str, Any]:
        """Overall verdict — last-write-wins but returns the OLD VALUE so the UI can show it before overwriting."""
        old = self.conn.execute("SELECT verdict, verdict_by, verdict_at FROM sessions WHERE id=?",
                                [sid]).fetchone()
        self.conn.execute("UPDATE sessions SET verdict=?, verdict_by=?, verdict_at=? WHERE id=?",
                          [verdict, author, _now(), sid])
        self.conn.commit()
        self.add_comment(sid, None, verdict, None, "(verdict tổng)", author)
        return {"old": dict(old) if old else None, "new": verdict}

    # ---------- templates CRUD (E1) ----------

