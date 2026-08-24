"""Trace mixin — split from db.py (L1 refactor 12/7). Composed in store/db.py.
Do NOT import other mixins (avoid a cycle); import only store.base. Cross-mixin calls resolve via self."""
from __future__ import annotations

import json
import uuid
from typing import Any

from store.base import norm_tool_name


class QueryMixin:

    def answer(self, sid: str) -> dict[str, Any] | None:
        s = self.conn.execute("SELECT * FROM sessions WHERE id=?", [sid]).fetchone()
        if not s:
            return None
        # one turn can have several assistant_text (a warm-up line + the main answer) → GATHER ALL,
        # don't take the first (bug 11/7: the "answer" turn = "Let me look it up in parallel!" — lost the main answer)
        turns, current_q, texts = [], None, []
        for e in self._events(sid):
            if e["type"] in ("user", "lead_note"):
                if current_q is not None and texts:
                    turns.append({"question": current_q, "answer": "\n\n".join(texts)})
                current_q, texts = e["payload"]["text"], []
            elif e["type"] == "assistant_text" and current_q is not None:
                texts.append(e["payload"]["text"])
        if current_q is not None and texts:
            turns.append({"question": current_q, "answer": "\n\n".join(texts)})
        return {"session_id": sid, "mission": s["mission"], "model": s["model"],
                "status": s["status"], "cost_usd": s["cost_usd"], "num_turns": s["num_turns"],
                "verdict": s["verdict"], "turns": turns}


    def tool_calls(self, sid: str) -> list[dict[str, Any]]:
        """Pair tool_call (id từ SDK — F2) với tool_result (latency/result từ bridge), FIFO per tool."""
        calls, pending = [], {}
        for e in self._events(sid):
            p = e["payload"]
            if e["type"] == "tool_call":
                pending.setdefault(p["tool"], []).append(
                    {"seq": e["seq"], "id": p.get("id"), "tool": p["tool"], "args": p.get("args")})
            elif e["type"] == "tool_result":
                q = pending.get(p["tool"], [])
                c = q.pop(0) if q else {"tool": p["tool"], "args": None, "id": None}
                r = p.get("result") or {}
                c.update({"latency_ms": p.get("latency_ms"),
                          "size_tokens_est": p.get("size_tokens_est"),
                          "error": r.get("lỗi"),   # KEY core-sinh→error; VALUE đọc tool-result (giữ VN)
                          "kết quả tóm": r.get("kết quả") or r.get("lỗi") or (str(r)[:80] if r else None)})
                calls.append(c)
        return calls


    def transcript_md(self, sid: str) -> str:
        s = self.conn.execute("SELECT * FROM sessions WHERE id=?", [sid]).fetchone()
        if not s:
            return f"(không có session {sid})"
        lines = [f"# Session {sid} — {s['mission']} · {s['model']} · {s['status']}",
                 f"chi phí: ${s['cost_usd']} · turns: {s['num_turns']} · verdict: {s['verdict'] or 'chưa chấm'}", ""]
        for e in self._events(sid):
            t, p = e["type"], e["payload"]
            if t == "user":
                lines.append(f"## 🙋 HỎI [{e['seq']}]\n{p['text']}\n")
            elif t == "lead_note":
                lines.append(f"## 👤 LEAD XEN [{e['seq']}]{' · ' + p['author'] if p.get('author') else ''}\n{p['text']}\n")
            elif t == "tool_call":
                lines.append(f"→ **{p['tool']}** `{json.dumps(p.get('args'), ensure_ascii=False)}`")
            elif t == "tool_result":
                r = p.get("result") or {}
                lines.append(f"  ← {p.get('latency_ms')}ms · {r.get('kết quả') or r.get('lỗi') or str(r)[:100]}")
            elif t == "assistant_text":
                lines.append(f"\n## 🤖 ĐÁP [{e['seq']}]\n{p['text']}\n")
            elif t == "result":
                lines.append(f"— hết lượt: {p.get('subtype')} · ${p.get('cost_usd')} · {p.get('duration_ms')}ms\n")
        return "\n".join(lines)


    def stats(self, mission: str | None = None, tag: str | None = None) -> dict[str, Any]:
        # shared WHERE reaches all 5 sub-queries (agg/status/verdict/sids + tool loop) → tag scopes
        # everything at once (token-exact tags LIKE, same as the 3 tag-filtered endpoints).
        conds, p = [], []
        if mission:
            conds.append("mission = ?"); p.append(mission)
        if tag:
            conds.append("tags LIKE ?"); p.append(f'%"{tag}"%')
        w = ("WHERE " + " AND ".join(conds)) if conds else ""
        agg = self.conn.execute(
            f"SELECT COUNT(*) n, SUM(cost_usd) cost, AVG(cost_usd) avg_cost,"
            f" AVG(num_turns) avg_turns, SUM(output_tokens) out_tok,"
            f" SUM(cache_read_tokens) cache_tok FROM sessions {w}", p).fetchone()
        by_status = {r["status"]: r["n"] for r in self.conn.execute(
            f"SELECT status, COUNT(*) n FROM sessions {w} GROUP BY status", p)}
        by_verdict = {r["verdict"] or "chưa chấm": r["n"] for r in self.conn.execute(
            f"SELECT verdict, COUNT(*) n FROM sessions {w} GROUP BY verdict", p)}
        sids = [r["id"] for r in self.conn.execute(f"SELECT id FROM sessions {w}", p)]
        tool_use: dict[str, dict[str, Any]] = {}
        errors: dict[str, int] = {}
        for sid in sids:
            for c in self.tool_calls(sid):
                t = tool_use.setdefault(c["tool"], {"calls": 0, "errors": 0, "latency_ms_sum": 0})
                t["calls"] += 1
                t["latency_ms_sum"] += c.get("latency_ms") or 0
                if c.get("error"):                       # c["error"] = ROW error string (giữ)
                    t["errors"] += 1                     # COUNT trong tool_usage object (số nhiều)
                    errors[c["error"]] = errors.get(c["error"], 0) + 1
        for t in tool_use.values():
            t["latency_ms_avg"] = round(t.pop("latency_ms_sum") / t["calls"]) if t["calls"] else 0
        return {"mission": mission, "sessions": agg["n"], "by_status": by_status,
                "by_verdict": by_verdict,
                "cost_usd_total": round(agg["cost"] or 0, 4), "cost_usd_avg": round(agg["avg_cost"] or 0, 4),
                "turns_avg": round(agg["avg_turns"] or 0, 1), "output_tokens_total": agg["out_tok"],
                "cache_read_tokens_total": agg["cache_tok"],
                "tool_usage": tool_use, "errors_by_type": errors}


    def tool_history(self, mission: str, tool: str, limit: int = 50,
                     errors_only: bool = False) -> dict[str, Any]:
        """ANALYZE ONE TOOL (11/7): every call of one tool ACROSS sessions — in/out/latency/size to
        inspect payloads and tune the tool. Returns latency/size/error stats too."""
        calls: list[dict[str, Any]] = []
        for srow in self.conn.execute(
                "SELECT id, question FROM sessions WHERE mission=? ORDER BY started_at DESC", [mission]):
            pending: list[dict[str, Any]] = []
            for e in self._events(srow["id"]):
                p = e["payload"]
                if e["type"] == "tool_call" and p.get("tool") == tool:
                    pending.append({"args": p.get("args"), "ts": e["ts"], "seq": e["seq"]})
                elif e["type"] == "tool_result" and p.get("tool") == tool:
                    c = pending.pop(0) if pending else {"args": None, "ts": e["ts"], "seq": None}
                    r = p.get("result") or {}
                    calls.append({
                        "session_id": srow["id"], "question": srow["question"][:80],
                        "ts": c["ts"], "seq": c["seq"],
                        "args": c["args"],
                        "latency_ms": p.get("latency_ms"),
                        "size_tokens_est": p.get("size_tokens_est"),
                        "rows": p.get("rows"),
                        "error": r.get("lỗi"),   # KEY core-sinh→error; VALUE đọc tool-result (giữ VN)
                        "result": r,
                    })
        calls.sort(key=lambda c: c["ts"] or "", reverse=True)
        lat = [c["latency_ms"] for c in calls if c["latency_ms"] is not None]
        siz = [c["size_tokens_est"] for c in calls if c["size_tokens_est"] is not None]
        stats = {"calls": len(calls), "errors": sum(1 for c in calls if c["error"]),
                 "latency_ms": {"avg": round(sum(lat) / len(lat)) if lat else None,
                                "max": max(lat) if lat else None},
                 "size_tok": {"avg": round(sum(siz) / len(siz)) if siz else None,
                              "max": max(siz) if siz else None}}
        if errors_only:
            calls = [c for c in calls if c["error"]]
        return {"tool": tool, "stats": stats, "calls": calls[:limit]}


    def frictions(self, mission: str | None = None) -> list[dict[str, Any]]:
        w, p = ("WHERE mission = ?", [mission]) if mission else ("", [])
        out = []
        for r in self.conn.execute(f"SELECT id FROM sessions {w}", p):
            for c in self.tool_calls(r["id"]):
                if c.get("error"):
                    out.append({"session_id": r["id"], **c})
        return out
