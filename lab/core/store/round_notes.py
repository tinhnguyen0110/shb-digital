"""Trace mixin — split from db.py (L1 refactor 12/7). Composed in store/db.py.
Do NOT import other mixins (avoid a cycle); import only store.base. Cross-mixin calls resolve via self."""
from __future__ import annotations

from typing import Any

from store.base import _now


class RoundNotesMixin:

    # ---------- round notes (13/7): orchestrator's write-up per train round, IN the ledger ----------

    def add_round_note(self, mission: str, tag: str, note: str, author: str | None) -> int:
        cur = self.conn.execute(
            "INSERT INTO round_notes (mission, tag, note, author, ts) VALUES (?,?,?,?,?)",
            [mission, tag, note, author, _now()])
        self.conn.commit()
        return cur.lastrowid

    def round_notes(self, mission: str, tag: str | None = None) -> list[dict[str, Any]]:
        """Notes for a mission, newest first. tag = scope to one round; empty = all rounds."""
        sql = "SELECT * FROM round_notes WHERE mission=?"
        params: list[Any] = [mission]
        if tag:
            sql += " AND tag=?"
            params.append(tag)
        sql += " ORDER BY id DESC"
        return [dict(r) for r in self.conn.execute(sql, params)]

    def delete_round_note(self, mission: str, note_id: int) -> bool:
        """Delete one note by id (scoped to mission so a wrong mission can't delete it). True if removed."""
        cur = self.conn.execute("DELETE FROM round_notes WHERE id=? AND mission=?", [note_id, mission])
        self.conn.commit()
        return cur.rowcount > 0
