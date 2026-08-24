"""Trace mixin — split from db.py (L1 refactor 12/7). Composed in store/db.py.
Do NOT import other mixins (avoid a cycle); import only store.base. Cross-mixin calls resolve via self."""
from __future__ import annotations

import json
import uuid
from typing import Any

from store.base import _now


class GradesMixin:

    # ---------- grades (tab GIÁO VIÊN — 11/7) ----------

    def add_grade(self, sid: str, result: dict[str, Any], model: str,
                  author: str = "scorer-v0", grader_sid: str | None = None,
                  rubric_version: str | None = None, key_version: str | None = None) -> int:
        """Write one FULL grading turn (append — every grading turn is auditable).
        result = record from grade_session; grading_packet kept whole so the TEACHER tab can open the dossier.
        grader_sid = the teacher session that graded (NULL = one-shot autograde).
        rubric_version/key_version (13/7 version-lock): thước + key ĐÃ DÙNG để chấm turn này — caller
        băm từ bytes THẬT SỰ nạp (không băm lại đĩa: sửa rubric giữa lô sẽ lệch). None = trước version-lock."""
        cur = self.conn.execute(
            "INSERT INTO grades (session_id, verdict, layer, labels, reason, confidence,"
            " asked_teacher, grading_packet, model, author, grader_session_id, ref_score,"
            " rubric_version, key_version, ts)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [sid, result.get("verdict"), result.get("layer"),
             json.dumps(result.get("labels") or [], ensure_ascii=False),
             result.get("reason"), result.get("confidence"), result.get("asked_teacher"),
             json.dumps(result, ensure_ascii=False), model, author, grader_sid,
             result.get("ref_score"), rubric_version, key_version, _now()])
        self.conn.commit()
        return cur.lastrowid


    def grades_list(self, mission: str, verdict: str | None = None,
                    asking_only: bool = False, grader_sid: str | None = None,
                    tag: str | None = None) -> list[dict[str, Any]]:
        """List of graded answers — 1 row/session (the LATEST grading turn), joined with sessions.
        grader_sid: only answers THAT TEACHER SESSION graded (boss 12/7 — each session has its own list).
        tag: only sessions carrying this tag (train-round view — same token-exact match as list())."""
        extra = " AND g.grader_session_id = ?" if grader_sid else ""
        tag_sql = " AND s.tags LIKE ?" if tag else ""
        params = [mission] + ([grader_sid] if grader_sid else [])
        rows = self.conn.execute(
            "SELECT g.*, s.question, s.model AS student_model, s.provider, s.batch_id,"
            " s.status, s.verdict AS verdict_so, s.verdict_by, s.cost_usd, s.started_at"
            " FROM grades g JOIN sessions s ON s.id = g.session_id"
            " WHERE s.mission=? AND g.id = (SELECT MAX(id) FROM grades WHERE session_id=g.session_id"
            + (" AND grader_session_id=?" if grader_sid else "") + ")"
            + extra + tag_sql + " ORDER BY g.id DESC",
            params + ([grader_sid] if grader_sid else []) + ([f'%"{tag}"%'] if tag else []))
        out = []
        for r in rows:
            d = dict(r)
            d["labels"] = json.loads(d["labels"] or "[]")
            d.pop("grading_packet", None)   # light list — full dossier via grade_get
            if verdict and d["verdict"] != verdict:
                continue
            if asking_only and not d["asked_teacher"]:
                continue
            out.append(d)
        return out


    def grade_get(self, sid: str) -> dict[str, Any] | None:
        """Grading dossier for one answer: EVERY grading turn (latest first) + the full grading_packet."""
        rows = [dict(r) for r in self.conn.execute(
            "SELECT * FROM grades WHERE session_id=? ORDER BY id DESC", [sid])]
        if not rows:
            return None
        for d in rows:
            d["labels"] = json.loads(d["labels"] or "[]")
            d["grading_packet"] = json.loads(d["grading_packet"]) if d["grading_packet"] else None
        return {"session_id": sid, "latest": rows[0], "all_grades": rows}


    def grade_stats(self, mission: str, tag: str | None = None) -> dict[str, Any]:
        """Student-answer stats for the TEACHER tab: per-question × per-model (2 tiers floor/target).
        Verdict source = sessions.verdict (already synced from comments — machine + human last-write).
        tag: scope to one train round. MUST filter all 4 sub-queries or spectrum/totals won't reconcile."""
        # bare `FROM sessions` uses `tags`; the JOIN-sessions queries use `s.tags`.
        tp = [f'%"{tag}"%'] if tag else []
        rows = self.conn.execute(
            "SELECT question, model, verdict, COUNT(*) n, SUM(cost_usd) cost"
            " FROM sessions WHERE mission=? AND status NOT IN ('error') AND archived IS NOT 1"
            + (" AND tags LIKE ?" if tag else "")
            + " GROUP BY question, model, verdict", [mission] + tp).fetchall()
        per: dict[tuple[str, str], dict[str, Any]] = {}
        for r in rows:
            k = (r["question"], r["model"] or "?")
            c = per.setdefault(k, {"question": r["question"], "model": r["model"],
                                   "n": 0, "✓": 0, "⚠": 0, "✗": 0, "ungraded": 0, "cost_usd": 0.0})
            c["n"] += r["n"]
            c[r["verdict"] if r["verdict"] in ("✓", "⚠", "✗") else "ungraded"] += r["n"]
            c["cost_usd"] = round(c["cost_usd"] + (r["cost"] or 0), 4)
        asked = self.conn.execute(
            "SELECT COUNT(*) FROM grades g JOIN sessions s ON s.id=g.session_id"
            " WHERE s.mission=? AND g.asked_teacher IS NOT NULL AND g.asked_teacher != ''"
            + (" AND s.tags LIKE ?" if tag else ""),
            [mission] + tp).fetchone()[0]
        # COUNT grading-form LABELS × model tier (12/7: aggregate grading forms like student forms
        # — countable multiple-choice, no need for a "batch report" someone writes as prose)
        labels_count: dict[str, dict[str, int]] = {}
        for r in self.conn.execute(
                "SELECT g.labels, s.model FROM grades g JOIN sessions s ON s.id=g.session_id"
                " WHERE s.mission=? AND g.id = (SELECT MAX(id) FROM grades WHERE session_id=g.session_id)"
                + (" AND s.tags LIKE ?" if tag else ""),
                [mission] + tp):
            for lb in json.loads(r["labels"] or "[]"):
                d2 = labels_count.setdefault(lb, {})
                d2[r["model"] or "?"] = d2.get(r["model"] or "?", 0) + 1
        total_graded = self.conn.execute(
            "SELECT COUNT(DISTINCT g.session_id) FROM grades g JOIN sessions s ON s.id=g.session_id"
            " WHERE s.mission=?" + (" AND s.tags LIKE ?" if tag else ""),
            [mission] + tp).fetchone()[0]
        by_model: dict[str, dict[str, int]] = {}
        for c in per.values():
            m = by_model.setdefault(c["model"] or "?", {"n": 0, "✓": 0, "⚠": 0, "✗": 0, "ungraded": 0})
            for k2 in ("n", "✓", "⚠", "✗", "ungraded"):
                m[k2] += c[k2]
        return {"mission": mission,
                "total_machine_graded": total_graded, "asked_grader": asked,
                "per_model": by_model,
                "labels_by_model": labels_count,
                "per_question_model": sorted(per.values(), key=lambda x: (x["question"], x["model"] or ""))}


    def export_records(self, mission: str, include_archived: bool = False) -> list[dict[str, Any]]:
        """Export the LEDGER (F5) — 1 record/session, enough to feed the train loop: question, final answer, verdict,
        labels merged from comments, cost, version. Does NOT include events (heavy — fetch separately via /sessions/{id})."""
        out = []
        for s in self.list(mission, limit=100000, include_archived=include_archived):
            ans = self.answer(s["id"]) or {}
            cmts = self.comments(s["id"])
            labels = sorted({lb for c in cmts for lb in c["labels"]})
            out.append({
                "session_id": s["id"], "mission": s["mission"], "started_at": s["started_at"],
                "model": s["model"], "provider": s.get("provider"),
                "skill_version": s["skill_version"], "status": s["status"],
                "batch_id": s["batch_id"], "parent_session_id": s["parent_session_id"],
                "author": s["author"], "archived": bool(s.get("archived")),
                "tags": json.loads(s["tags"]) if s.get("tags") else [],
                "question": s["question"],
                "answer_final": (ans.get("turns") or [{}])[-1].get("answer"),
                "turns": ans.get("turns") or [],
                "verdict": s["verdict"], "verdict_by": s["verdict_by"], "verdict_at": s["verdict_at"],
                "labels": labels,
                "comments": [{"event_seq": c["event_seq"], "verdict": c["verdict"],
                              "labels": c["labels"], "text": c["text"], "author": c["author"],
                              "ts": c["ts"]} for c in cmts],
                "cost_usd": s["cost_usd"], "num_turns": s["num_turns"],
                "input_tokens": s["input_tokens"], "output_tokens": s["output_tokens"],
                "cache_read_tokens": s["cache_read_tokens"], "error": s["error"],
            })
        return out


    # ---------- round report (13/7): one read-only page per train round, replaces ad-hoc scripts ----------

    _SEVERITY = {"✗": 0, "⚠": 1, "✓": 2}   # heavy first (for stratified sampling)

    def _sample_reasons(self, mission: str, tag: str, k: int = 3) -> dict[str, list[dict[str, Any]]]:
        """Per label-cluster with ≥2 answers, pick ≤k STRATIFIED samples, DETERMINISTIC (2 calls =
        same). Rule: round-robin over models (cover every model first), severity-heavy first within a
        model, session_id as the final unique tiebreak. reason FULL (uncut)."""
        rows = self.grades_list(mission, tag=tag)
        # bucket answers by each label they carry (a session can join multiple clusters)
        clusters: dict[str, list[dict[str, Any]]] = {}
        for r in rows:
            item = {"session_id": r["session_id"], "student_model": r["student_model"],
                    "verdict": r["verdict"], "labels": r["labels"], "reason": r["reason"]}
            for lb in r["labels"] or []:
                clusters.setdefault(lb, []).append(item)
        out: dict[str, list[dict[str, Any]]] = {}
        for label in sorted(clusters):                       # stable cluster order
            answers = clusters[label]
            if len(answers) < 2:
                continue
            by_model: dict[str, list[dict[str, Any]]] = {}
            for a in answers:
                by_model.setdefault(a["student_model"] or "?", []).append(a)
            for m in by_model:
                by_model[m].sort(key=lambda a: (self._SEVERITY.get(a["verdict"], 3), a["session_id"]))
            models = sorted(by_model)                        # FIXED (alphabetical) model order — pinned
            picks: list[dict[str, Any]] = []
            target = min(k, len(answers))
            rnd = 0
            while len(picks) < target:
                for m in models:                             # round-robin = cover all models FIRST
                    if rnd < len(by_model[m]):
                        picks.append(by_model[m][rnd])
                        if len(picks) == target:
                            break
                rnd += 1
            out[label] = picks
        return out

    def _round_versions(self, mission: str, tag: str) -> dict[str, list[str | None]]:
        """DISTINCT versions dùng trong 1 vòng (version-lock 13/7): 3 từ sessions (skill/tool/world) +
        2 từ grades (rubric/key). Mỗi khoá = list các version PHÂN BIỆT đã thấy (sort, None cuối cùng =
        có bài 'trước version-lock'). ≥2 phần tử ở 1 khoá = vòng TRỘN version (cảnh báo khi so sánh)."""
        tp = f'%"{tag}"%'
        out: dict[str, list[str | None]] = {}

        def _distinct(sql: str) -> list[str | None]:
            seen = [r[0] for r in self.conn.execute(sql, [mission, tp])]
            # None (NULL) sort riêng — đặt cuối, giá trị thật sort trước
            vals = sorted(v for v in seen if v is not None)
            if any(v is None for v in seen):
                vals.append(None)
            return vals

        for col in ("skill_version", "tool_version", "world_version"):
            out[col] = _distinct(
                f"SELECT DISTINCT {col} FROM sessions WHERE mission=? AND tags LIKE ?"
                " AND status NOT IN ('error') AND archived IS NOT 1")
        for col in ("rubric_version", "key_version"):
            out[col] = _distinct(
                f"SELECT DISTINCT g.{col} FROM grades g JOIN sessions s ON s.id=g.session_id"
                f" WHERE s.mission=? AND s.tags LIKE ?"
                " AND g.id = (SELECT MAX(id) FROM grades WHERE session_id=g.session_id)")
        return out

    def round_report(self, mission: str, tag: str, compare: str | None = None) -> dict[str, Any]:
        """One read-only page for a train round (6 blocks). compare=B adds delta on verdict/label dist."""
        gs = self.grade_stats(mission, tag)
        verdict_dist = {m: {kk: v[kk] for kk in ("✓", "⚠", "✗", "n")}
                        for m, v in sorted(gs["per_model"].items())}
        # label_dist: labels_by_model is {label: {model: count}} — keep sorted for determinism
        label_dist = {lb: dict(sorted(mc.items())) for lb, mc in sorted(gs["labels_by_model"].items())}
        versions = self._round_versions(mission, tag)
        report: dict[str, Any] = {
            "mission": mission, "tag": tag,
            "versions": versions,             # version-lock (13/7): 5 mảnh, list distinct/vòng
            "verdict_dist": verdict_dist,
            "label_dist": label_dist,
            "sample_reasons": self._sample_reasons(mission, tag),
            "feedback_dist": self.feedback_aggregate(mission, tag),
            "round_notes": self.round_notes(mission, tag),
        }
        # cross_view: put grader-label clusters and student-form suggestions SIDE BY SIDE, no judgement.
        left = [{"label": lb, "count": sum(mc.values()), "models": sorted(mc)}
                for lb, mc in sorted(label_dist.items())]
        right = [{"suggestion": s["suggestion"], "witnesses": s["witnesses"],
                  "tools": sorted({d.split(" · ")[-1] for d in s.get("details", []) if " · " in d})}
                 for s in report["feedback_dist"]["aggregate"]]
        report["cross_view"] = {"grader_labels": left, "student_forms": right}
        if compare:
            cg = self.grade_stats(mission, compare)
            b_verdict = {m: {kk: v[kk] for kk in ("✓", "⚠", "✗", "n")}
                         for m, v in cg["per_model"].items()}
            b_label = {lb: dict(mc) for lb, mc in cg["labels_by_model"].items()}
            for m in sorted(set(verdict_dist) | set(b_verdict)):
                a_row = verdict_dist.get(m, {"✓": 0, "⚠": 0, "✗": 0, "n": 0})
                b_row = b_verdict.get(m, {"✓": 0, "⚠": 0, "✗": 0, "n": 0})
                verdict_dist[m] = {**a_row, "compare": b_row,
                                   "delta": {kk: a_row.get(kk, 0) - b_row.get(kk, 0)
                                             for kk in ("✓", "⚠", "✗", "n")}}
            for lb in sorted(set(label_dist) | set(b_label)):
                a_lm = label_dist.get(lb, {})
                b_lm = b_label.get(lb, {})
                label_dist[lb] = {"A": a_lm, "compare": b_lm,
                                  "delta": {m: a_lm.get(m, 0) - b_lm.get(m, 0)
                                            for m in sorted(set(a_lm) | set(b_lm))}}
            report["compare"] = compare
            # version_diff (version-lock 13/7): mảnh nào ĐỔI giữa vòng A và B — "so cái này với cái kia
            # có công bằng không". Chỉ liệt kê mảnh KHÁC nhau; giống nhau ("y nguyên") bỏ qua cho gọn.
            b_versions = self._round_versions(mission, compare)
            _VN = {"skill_version": "skill", "tool_version": "tool", "world_version": "thế-giới",
                   "rubric_version": "thước", "key_version": "key"}
            diff = {}
            for col in ("skill_version", "tool_version", "world_version", "rubric_version", "key_version"):
                a_v, b_v = versions.get(col, []), b_versions.get(col, [])
                if a_v != b_v:
                    diff[_VN[col]] = {"A": a_v, compare: b_v}
            report["version_diff"] = diff
            # compare_warning CHỈ khi có bài THIẾU version (None trong list) — so sánh mà 1 vế không biết
            # chạy version nào thì delta chỉ tham khảo. Đủ version cả 2 vế = so sánh chắc, không cảnh báo.
            all_lists = list(versions.values()) + list(b_versions.values())
            if any(None in lst for lst in all_lists):
                report["compare_warning"] = ("một số bài THIẾU version (trước version-lock) — "
                                             "delta chỉ tham khảo")
        return report

