"""CORE CLI — mission-agnostic boot-ritual commands (Phase B #4/#5, 13/7).

    python3 -m cli reanchor <mission>     # shift the seed world to today's clock (idempotent)
    python3 -m cli regen-keys <mission>   # re-run calls_chuan against the tool server, refresh ground_truth

Both used to live as per-mission scripts (bank seed/reanchor.py, keys/regen_keys.py); the LOGIC is
identical for every mission — only the data (db path, date columns, touch-flag rules, tool server)
differs, so the data moved into config.yaml and the logic moved here:

    world:
      seed_db: seed/crm-S1.db
      seed_anchor: "2026-07-10"
      date_cols: [[holdings, maturity_date], ...]
    grading:
      touch_flags:
        id_keys: ["mã KH"]
        id_suffix_keys: ["khách"]        # values like "Tên — KH00001" → id after the last "— "
        rules:
          - {key: kyc, contains: pending, label: "KYC pending"}
          - {key: "sđt", empty_means_missing: true, label: "thiếu SĐT"}
          - {key: "consent marketing", equals: "không", label: "consent KHÔNG"}
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

MISSIONS_DIR = Path(__file__).resolve().parent.parent / "missions"
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _cfg(mission: str) -> dict[str, Any]:
    return yaml.safe_load((MISSIONS_DIR / mission / "config.yaml").read_text()) or {}


def reanchor(mission: str) -> int:
    """Shift every configured date column by (today − stored anchor). Idempotent via _meta.
    Same battle-tested logic as the bank script (incl. the fetchall-before-update rule — a live
    cursor while updating looped forever on 12/7)."""
    cfg = _cfg(mission)
    w = cfg.get("world") or {}
    if not w.get("seed_db") or not w.get("date_cols"):
        print(f"mission '{mission}' khai world.seed_db + world.date_cols trong config.yaml trước")
        return 1
    db_path = MISSIONS_DIR / mission / w["seed_db"]
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS _meta (key TEXT PRIMARY KEY, value TEXT)")
    row = conn.execute("SELECT value FROM _meta WHERE key='anchor'").fetchone()
    anchor = date.fromisoformat(row[0] if row else str(w.get("seed_anchor", date.today())))
    today = date.today()
    delta = (today - anchor).days
    if delta == 0:
        print(f"anchor already {today} — no-op")
        return 0
    shift = timedelta(days=delta)

    def bump(m: re.Match) -> str:
        try:
            return (date.fromisoformat(m.group(0)) + shift).isoformat()
        except ValueError:
            return m.group(0)

    n_cells = 0
    for table, col in w["date_cols"]:
        rows = conn.execute(
            f"SELECT rowid, {col} FROM {table} WHERE {col} IS NOT NULL").fetchall()
        for rowid, val in rows:
            if not isinstance(val, str) or not _DATE_RE.search(val):
                continue
            new = _DATE_RE.sub(bump, val)
            if new != val:
                conn.execute(f"UPDATE {table} SET {col}=? WHERE rowid=?", [new, rowid])
                n_cells += 1
    conn.execute("INSERT OR REPLACE INTO _meta (key, value) VALUES ('anchor', ?)", [today.isoformat()])
    conn.commit()
    print(f"re-anchor {anchor} → {today} (+{delta} days) · {n_cells} date cells shifted")
    return 0


def _extract_touch_flags(gt: Any, tf: dict[str, Any]) -> list[str]:
    """Machine-extract touch flags from ground_truth per config rules. Empty rules → empty flags.
    Keeps the two hard-won bank lessons: a flag fires only when the field is PRESENT (absent ≠
    missing — cờ-oan 12/7) and ids also live inside 'khách: Tên — KH00001' strings (13/7)."""
    id_keys = tf.get("id_keys") or []
    suffix_keys = tf.get("id_suffix_keys") or []
    rules = tf.get("rules") or []
    flags: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            ma = next((node[k] for k in id_keys if node.get(k)), None)
            if not ma:
                for k in suffix_keys:
                    v = node.get(k)
                    if isinstance(v, str) and "— " in v:
                        ma = v.rsplit("— ", 1)[-1].strip()
                        break
            if ma:
                for r in rules:
                    key = r["key"]
                    if key not in node:
                        continue
                    val = str(node[key]).strip()
                    hit = ((r.get("contains") and r["contains"].lower() in val.lower())
                           or (r.get("equals") and val.lower() == str(r["equals"]).lower())
                           or (r.get("empty_means_missing") and val in ("", "None", "KHÔNG CÓ")))
                    if hit:
                        flags.append(f"{r['label']} — {ma}")
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(gt)
    return list(dict.fromkeys(flags))


def regen_keys(mission: str) -> int:
    """Re-run calls_chuan against the LIVE tool server → refresh ground_truth + co_cham.
    expected/cam/hanh_vi (the human-signed part) stay untouched. READ-only calls belong in
    calls_chuan — never a WRITE tool (it would litter the outbox every regen)."""
    import httpx
    cfg = _cfg(mission)
    tool_server = ((cfg.get("student") or {}).get("tool_server")) or "http://localhost:8950"
    tf = ((cfg.get("grading") or {}).get("touch_flags")) or {}
    keys_path = MISSIONS_DIR / mission / "keys" / "answer-keys.json"
    if not keys_path.exists():
        print(f"mission '{mission}' không có keys/answer-keys.json")
        return 1
    keys = json.loads(keys_path.read_text())
    for q, k in keys.items():
        gt = []
        for call in k.get("calls_chuan", []):
            r = httpx.post(f"{tool_server}/call",
                           json={"name": call["tool"], "args": call["args"]}, timeout=30)
            gt.append({"call": call, "result": r.json()})
        k["ground_truth"] = gt if len(gt) > 1 else (gt[0]["result"] if gt else None)
        k["co_cham"] = _extract_touch_flags(k["ground_truth"], tf)
        print(f"✓ {q[:55]} · {len(gt)} call · flags: {k['co_cham'] or '—'}")
    keys_path.write_text(json.dumps(keys, ensure_ascii=False, indent=1))
    print(f"regen done: {len(keys)} keys → {keys_path}")
    return 0


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("reanchor", "regen-keys"):
        print(__doc__)
        return 1
    cmd, mission = sys.argv[1], sys.argv[2]
    return reanchor(mission) if cmd == "reanchor" else regen_keys(mission)


if __name__ == "__main__":
    sys.exit(main())
