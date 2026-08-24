"""Trace mixin — split from db.py (L1 refactor 12/7). Composed in store/db.py.
Do NOT import other mixins (avoid a cycle); import only store.base. Cross-mixin calls resolve via self."""
from __future__ import annotations

import json
import uuid
from typing import Any

# _now: e2e bug 12/7 — the L1 split missed this import, add_feedback threw NameError, student forms
# didn't reach the ledger (the autograde regression doesn't exercise this path; only shows in a real exam)
from store.base import _now, norm_tool_name


class FeedbackMixin:

    def add_feedback(self, sid: str, data: dict[str, Any]) -> int:
        cur = self.conn.execute("INSERT INTO feedback (session_id, data, ts) VALUES (?,?,?)",
                                [sid, json.dumps(data, ensure_ascii=False), _now()])
        self.conn.commit()
        return cur.lastrowid


    def review_feedback(self, fid: int, review: dict[str, Any], author: str | None) -> bool:
        cur = self.conn.execute("UPDATE feedback SET review=?, reviewed_by=? WHERE id=?",
                                [json.dumps(review, ensure_ascii=False), author, fid])
        self.conn.commit()
        return cur.rowcount > 0


    def feedback_list(self, mission: str, tag: str | None = None) -> list[dict[str, Any]]:
        out = []
        for r in self.conn.execute(
                "SELECT f.*, s.question, s.model, s.verdict FROM feedback f"
                " JOIN sessions s ON s.id = f.session_id WHERE s.mission=?"
                + (" AND s.tags LIKE ?" if tag else "") + " ORDER BY f.id DESC",
                [mission] + ([f'%"{tag}"%'] if tag else [])):
            d = dict(r)
            d["data"] = json.loads(d["data"])
            d["review"] = json.loads(d["review"]) if d["review"] else None
            # auto TRACE cross-check: is the tool mentioned in the form actually in the log?
            called = {c["tool"] for c in self.tool_calls(r["session_id"])}
            for key in ("tool_can_cai_thien", "danh_gia_output_tool"):
                for item in d["data"].get(key) or []:
                    if isinstance(item, dict) and item.get("ten"):
                        # forms often write the name with the mcp__crm__ prefix AND a free-text note in
                        # parens — normalize to the plain tool name before cross-checking
                        item["_co_vet_goi"] = norm_tool_name(item["ten"]) in called
            out.append(d)
        return out


    def feedback_aggregate(self, mission: str, tag: str | None = None) -> dict[str, Any]:
        """AGGREGATE v2 forms: multiple-choice → COUNT (X/N per closed question) + suggestions with
        ≥2 witnesses. Tolerates v1 forms. Extracted from the router (13/7) so the /feedback/aggregate
        endpoint AND round-report share one source (no drift). tag = scope to one round; empty = all."""
        from collections import defaultdict
        rows = self.feedback_list(mission, tag)
        n = len(rows)
        # count KEYS English (data); the agent SUBMITS VN enum values, mapped here.
        _OUT = {"thiếu": "missing", "đủ": "enough", "thừa": "excess"}
        dem = {"phai_tu_xu_tay": 0, "can_tool_moi": 0, "skill_vuong": 0,
               "muc_tu_tin": defaultdict(int),
               "output_tool": defaultdict(lambda: {"missing": 0, "enough": 0, "excess": 0, "unclear": 0})}
        agg: dict = defaultdict(lambda: {"witnesses": 0, "has_trace": 0, "sessions": [], "details": [],
                                         "grader_severity": []})

        def _yes(d: dict, flag: str, mota_key: str) -> str | None:
            v = (d.get(flag) or "").strip()
            if v == "có":
                return (d.get(mota_key) or "").strip() or "(không mô tả)"
            if v and v != "không":
                return v
            return None

        for r in rows:
            d = r["data"]
            dem["muc_tu_tin"][d.get("muc_tu_tin") or "?"] += 1
            for it in d.get("danh_gia_output_tool") or []:
                ten = norm_tool_name(it.get("ten")) or "?"
                o = it.get("output")
                if o in _OUT:
                    dem["output_tool"][ten][_OUT[o]] += 1
                if it.get("hieu_ngay") == "không":
                    dem["output_tool"][ten]["unclear"] += 1
                    k = f"KHÓ HIỂU · {ten}"
                    a = agg[k]; a["witnesses"] += 1; a["sessions"].append(r["session_id"])
                    a["has_trace"] += 1 if it.get("_co_vet_goi") else 0
                    a["details"].append((it.get("ghi_chu") or "")[:120])
                if o in ("thừa", "thiếu"):
                    k = f"OUTPUT {o.upper()} · {ten}"
                    a = agg[k]; a["witnesses"] += 1; a["sessions"].append(r["session_id"])
                    a["has_trace"] += 1 if it.get("_co_vet_goi") else 0
                    a["details"].append((it.get("ghi_chu") or "")[:120])
            for it in d.get("tool_can_cai_thien") or []:   # v1 compat
                k = f"CẢI THIỆN · {norm_tool_name(it.get('ten')) or '?'}"
                a = agg[k]; a["witnesses"] += 1; a["sessions"].append(r["session_id"])
                a["has_trace"] += 1 if it.get("_co_vet_goi") else 0
                a["details"].append(f"{it.get('vi_sao','')} → {it.get('de_xuat','')}"[:120])
            tool_moi = _yes(d, "can_tool_moi", "ten_tool_moi_va_lam_gi")
            if tool_moi is None and d.get("tool_muon_them"):     # v1
                tool_moi = "; ".join(f"{x.get('ten_de_xuat','')}: {x.get('vi_sao_can','')}"
                                     for x in d["tool_muon_them"])[:120]
            if tool_moi:
                dem["can_tool_moi"] += 1
                a = agg["TOOL MỚI"]; a["witnesses"] += 1; a["sessions"].append(r["session_id"])
                a["details"].append(tool_moi[:120])
            for flag, mota, label in (("phai_tu_xu_tay", "tu_xu_tay_mo_ta", "TỰ-XỬ-TAY"),
                                      ("skill_vuong", "skill_vuong_mo_ta", "SKILL-VƯỚNG")):
                v = _yes(d, flag, mota) or ((d.get(flag.removeprefix("phai_")) or "").strip()
                                            if flag == "phai_tu_xu_tay" else None)   # v1: tu_xu_tay
                if v:
                    dem[flag if flag != "phai_tu_xu_tay" else "phai_tu_xu_tay"] += 1
                    a = agg[label]; a["witnesses"] += 1; a["sessions"].append(r["session_id"])
                    a["details"].append(v[:120])
            if r.get("review"):
                for k2, v in r["review"].items():
                    if k2.startswith("_"):   # reserved per-slip key — not a suggestion bucket
                        continue
                    if isinstance(v, dict) and v.get("severity"):
                        agg[k2]["grader_severity"].append(v["severity"])
        # deterministic: -witnesses then suggestion key (stable across calls)
        out = sorted(({"suggestion": k, **v} for k, v in agg.items()),
                     key=lambda x: (-x["witnesses"], x["suggestion"]))
        dem["output_tool"] = {k: dict(v) for k, v in sorted(dem["output_tool"].items())}
        dem["muc_tu_tin"] = dict(sorted(dem["muc_tu_tin"].items()))
        return {"mission": mission, "total_feedbacks": n, "counts": dem, "aggregate": out,
                "how_to_read": "counts = X/total_feedbacks per closed question; witnesses ≥2 + has_trace > 0 = build candidate"}


    def feedback_coverage(self, mission: str) -> dict[str, Any]:
        total = self.conn.execute("SELECT COUNT(*) FROM sessions WHERE mission=? AND status!='error'",
                                  [mission]).fetchone()[0]
        have = self.conn.execute(
            "SELECT COUNT(DISTINCT f.session_id) FROM feedback f JOIN sessions s ON s.id=f.session_id"
            " WHERE s.mission=?", [mission]).fetchone()[0]
        missing = [r["id"] for r in self.conn.execute(
            "SELECT id FROM sessions WHERE mission=? AND status!='error'"
            " AND id NOT IN (SELECT session_id FROM feedback) ORDER BY started_at DESC LIMIT 20", [mission])]
        return {"total_sessions": total, "has_feedback": have, "missing_feedback": missing}

    # ---------- grades (tab GIÁO VIÊN — 11/7) ----------

