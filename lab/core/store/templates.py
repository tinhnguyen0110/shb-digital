"""Trace mixin — split from db.py (L1 refactor 12/7). Composed in store/db.py.
Do NOT import other mixins (avoid a cycle); import only store.base. Cross-mixin calls resolve via self."""
from __future__ import annotations

import json
import uuid
from typing import Any

from store.base import _now


class TemplatesMixin:

    # ---------- templates CRUD (E1) ----------

    def template_create(self, mission: str, name: str, items: list[dict], author: str | None) -> str:
        tid = uuid.uuid4().hex[:10]
        now = _now()
        self.conn.execute("INSERT INTO templates (id, mission, name, items, author, created_at,"
                          " updated_at) VALUES (?,?,?,?,?,?,?)",
                          [tid, mission, name, json.dumps(items, ensure_ascii=False), author, now, now])
        self.conn.commit()
        return tid


    def template_list(self, mission: str) -> list[dict[str, Any]]:
        return [{**dict(r), "items": json.loads(r["items"])} for r in self.conn.execute(
            "SELECT * FROM templates WHERE mission=? ORDER BY updated_at DESC", [mission])]


    def template_get(self, tid: str) -> dict[str, Any] | None:
        r = self.conn.execute("SELECT * FROM templates WHERE id=?", [tid]).fetchone()
        return {**dict(r), "items": json.loads(r["items"])} if r else None


    def template_update(self, tid: str, name: str | None, items: list[dict] | None) -> bool:
        t = self.template_get(tid)
        if not t:
            return False
        self.conn.execute("UPDATE templates SET name=?, items=?, updated_at=? WHERE id=?",
                          [name or t["name"],
                           json.dumps(items if items is not None else t["items"], ensure_ascii=False),
                           _now(), tid])
        self.conn.commit()
        return True


    def template_delete(self, tid: str) -> bool:
        cur = self.conn.execute("DELETE FROM templates WHERE id=?", [tid])
        self.conn.commit()
        return cur.rowcount > 0

    # ---------- batches (E2/E3 — snapshot V4) ----------


    # ---------- batches (E2/E3 — snapshot V4) ----------

    def batch_create(self, mission: str, template_id: str | None, name: str, model: str,
                     items: list[dict], author: str | None,
                     tags: list[str] | None = None) -> str:
        bid = uuid.uuid4().hex[:10]
        self.conn.execute("INSERT INTO batches (id, mission, template_id, name, model, snapshot,"
                          " author, created_at, tags) VALUES (?,?,?,?,?,?,?,?,?)",
                          [bid, mission, template_id, name, model,
                           json.dumps(items, ensure_ascii=False), author, _now(),
                           json.dumps(tags, ensure_ascii=False) if tags else None])
        self.conn.commit()
        return bid


    def batch_get(self, bid: str) -> dict[str, Any] | None:
        r = self.conn.execute("SELECT * FROM batches WHERE id=?", [bid]).fetchone()
        if not r:
            return None
        rows = self.list(batch_id=bid, limit=200)
        done = [s for s in rows if s["status"] not in ("running",)]
        return {**dict(r), "snapshot": json.loads(r["snapshot"]),
                "sessions": rows,
                "progress": {"total": len(rows), "done": len(done),
                             "cost_usd": round(sum(s["cost_usd"] or 0 for s in rows), 4),
                             "verdicts": {v: sum(1 for s in rows if s["verdict"] == v)
                                          for v in ("✓", "✗", "⚠")}}}


    def batch_list(self, mission: str) -> list[dict[str, Any]]:
        return [dict(r) for r in self.conn.execute(
            "SELECT id, mission, template_id, name, model, author, created_at FROM batches"
            " WHERE mission=? ORDER BY created_at DESC", [mission])]

    # ---------- API tracing cho process ----------

