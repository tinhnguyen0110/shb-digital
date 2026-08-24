"""Standard MACHINE ledger for the student runtime — schema SHARED by every mission. v2 (11/7):
comments/verdict (append) · templates CRUD · batches (snapshot) · replay · author nullable
· WAL for many users · tool_call id (F2) · usage/cache (F3).
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

# plain tool name from a string the student/scorer wrote in a form: drop the mcp__crm__ prefix THEN
# cut the free-text note after the name ("crm_search_interactions (1st time — ...)"→"crm_search_interactions").
# A valid tool name = [a-z0-9_]; take the first matching token, else return the stripped string (still groupable if messy).
_TOOL_NAME_RE = re.compile(r"[a-z0-9_]+", re.IGNORECASE)


def norm_tool_name(raw: str | None) -> str:
    s = (raw or "").split("__")[-1].strip()
    m = _TOOL_NAME_RE.match(s)
    return m.group(0) if m else s

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  mission TEXT NOT NULL,
  question TEXT NOT NULL,
  skill_version TEXT,      -- version-lock (13/7): "r7·ae68d7" — round từ header SKILL.md + sha6 file
  tool_version TEXT,       -- "f2ffd0" — code_version tool server TỰ KHAI qua /health lúc spawn (KHÔNG từ đĩa)
  world_version TEXT,      -- "2026-07-13·f2ffd0" — as_of·seedsha6 tool server tự khai (null nếu server cũ)
  model TEXT,
  status TEXT NOT NULL DEFAULT 'running',
  started_at TEXT NOT NULL,
  ended_at TEXT,
  cost_usd REAL,
  input_tokens INTEGER,
  output_tokens INTEGER,
  cache_read_tokens INTEGER,
  num_turns INTEGER,
  error TEXT,
  verdict TEXT,            -- ✓ | ✗ | ⚠ | NULL (tổng conversation, last-write)
  verdict_by TEXT,
  verdict_at TEXT,
  batch_id TEXT,
  parent_session_id TEXT,  -- replay từ session nào
  author TEXT              -- nullable — dùng chung là mặc định
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL,
  seq INTEGER NOT NULL,
  type TEXT NOT NULL,
  payload TEXT NOT NULL,
  ts TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_session ON events(session_id, seq);
CREATE TABLE IF NOT EXISTS comments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL,
  event_seq INTEGER,       -- NULL = comment mức conversation
  verdict TEXT,            -- ✓ | ✗ | ⚠ | NULL (comment thuần)
  labels TEXT,             -- JSON list chip: ["sai-số","thiếu-cờ"]
  text TEXT,
  author TEXT,
  ts TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_comments_session ON comments(session_id);
CREATE TABLE IF NOT EXISTS templates (
  id TEXT PRIMARY KEY,
  mission TEXT NOT NULL,
  name TEXT NOT NULL,
  items TEXT NOT NULL,     -- JSON [{question, expected?, group?}]
  author TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL,
  data TEXT NOT NULL,          -- JSON phiếu HỌC SINH (chỉ phần chủ quan)
  review TEXT,                 -- JSON phiếu NGƯỜI CHẤM phán từng đề xuất
  reviewed_by TEXT,
  ts TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_feedback_session ON feedback(session_id);
CREATE TABLE IF NOT EXISTS batches (
  id TEXT PRIMARY KEY,
  mission TEXT NOT NULL,
  template_id TEXT,
  name TEXT,
  model TEXT,
  snapshot TEXT NOT NULL,  -- JSON items ĐÃ SNAPSHOT lúc chạy (V4)
  author TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS grades (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT NOT NULL,
  verdict TEXT,            -- ✓ | ⚠ | ✗ | NULL (couldn't grade)
  layer INTEGER,           -- 0 = out of scope · 1 = code · 2 = LLM
  labels TEXT,             -- JSON
  reason TEXT,
  confidence TEXT,
  asked_teacher TEXT,
  grading_packet TEXT,     -- JSON: the WHOLE grading record (l1 facts, verify, coverage…) — to revisit
  model TEXT,              -- scorer model
  author TEXT,             -- scorer-v0
  grader_session_id TEXT,  -- 12/7: which TEACHER SESSION graded (NULL = autograde/one-shot scorer)
  ref_score INTEGER,       -- 12/7: REFERENCE score (code-computed) — not the main rule
  rubric_version TEXT,     -- version-lock (13/7): "v2·d493da" — thước từ header rubric-cham.md + sha6 (bytes ĐÃ dùng để chấm)
  key_version TEXT,        -- "cbc471" — sha6 answer-keys.json đã dùng
  ts TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_grades_session ON grades(session_id);
CREATE TABLE IF NOT EXISTS round_notes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mission TEXT NOT NULL,
  tag TEXT NOT NULL,       -- train round the note is about (session tag)
  note TEXT NOT NULL,      -- orchestrator's write-up: clusters, candidate cases, proposals
  author TEXT,
  ts TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_round_notes ON round_notes(mission, tag);
"""

_SESSION_COLS_V2 = ["cache_read_tokens", "verdict", "verdict_by", "verdict_at",
                    "batch_id", "parent_session_id", "author", "archived", "provider", "tags",
                    # kill-resume (BE-1 12/7): cli_session_id = the CLI transcript id to resume after
                    # close-on-done / kill. resume_failed = flag '1' when revive mismatches the id (#555 cwd trap).
                    "cli_session_id", "resume_failed",
                    # version-lock (13/7): additive on the live table — CREATE IF NOT EXISTS won't touch it.
                    "tool_version", "world_version"]

# version-lock (13/7): rubric_version/key_version onto the LIVE grades table (same reason — the fresh
# CREATE only helps a brand-new db; existing rows get NULL = "trước version-lock", every API tolerates null).
_GRADES_COLS_V2 = ["rubric_version", "key_version"]


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")



class TraceBase:
    def __init__(self, db_path: str | Path):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")   # many readers/writers
        # busy_timeout (BE-1 12/7): all internal WRITEs are already serialized (1 connection, single
        # async thread, no await between execute+commit — an in-process race does NOT happen). A real
        # "database is locked" comes from a SECOND CONNECTION (TestClient/regen script/accidentally
        # running 2 runtimes) or a WAL checkpoint stall → busy_timeout lets SQLite WAIT+retry 5s
        # itself instead of throwing immediately.
        self.conn.execute("PRAGMA busy_timeout=5000")
        self.conn.executescript(SCHEMA)
        self._migrate()
        self._seq: dict[str, int] = {}


    def _migrate(self) -> None:
        have = {r[1] for r in self.conn.execute("PRAGMA table_info(sessions)")}
        for col in _SESSION_COLS_V2:
            if col not in have:
                self.conn.execute(f"ALTER TABLE sessions ADD COLUMN {col} TEXT")
        have_b = {r[1] for r in self.conn.execute("PRAGMA table_info(batches)")}
        if "tags" not in have_b:
            self.conn.execute("ALTER TABLE batches ADD COLUMN tags TEXT")
        # version-lock (13/7): rubric_version/key_version onto the live grades table.
        have_g = {r[1] for r in self.conn.execute("PRAGMA table_info(grades)")}
        for col in _GRADES_COLS_V2:
            if col not in have_g:
                self.conn.execute(f"ALTER TABLE grades ADD COLUMN {col} TEXT")
        self.conn.commit()

    # ---------- sessions & events ----------


    def event(self, sid: str, etype: str, payload: dict[str, Any]) -> None:
        if sid not in self._seq:
            row = self.conn.execute("SELECT MAX(seq) FROM events WHERE session_id=?", [sid]).fetchone()
            self._seq[sid] = row[0] or 0
        self._seq[sid] += 1
        self.conn.execute("INSERT INTO events (session_id, seq, type, payload, ts) VALUES (?,?,?,?,?)",
                          [sid, self._seq[sid], etype, json.dumps(payload, ensure_ascii=False), _now()])
        self.conn.commit()


    # ---------- API tracing cho process ----------

    def _events(self, sid: str) -> list[dict[str, Any]]:
        return [{"seq": r["seq"], "type": r["type"], "payload": json.loads(r["payload"]), "ts": r["ts"]}
                for r in self.conn.execute(
                    "SELECT seq, type, payload, ts FROM events WHERE session_id=? ORDER BY seq", [sid])]

