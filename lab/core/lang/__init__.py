"""LANGUAGE-PACK loader (L3 refactor 12/7) — HYBRID (team-lead decision 12/7):
core/lang/<language> is the DEFAULT by language code; a mission overrides via config.grading.patterns.

load_pack(language, cfg) → {num_re, unit, name_stop, honorific}. A language without a pack → vi
(safe: the current domain). config.grading.patterns (if present) merges OVER the default per key.
"""
from __future__ import annotations

import re
from typing import Any

from lang import en, vi

_PACKS = {"vi": vi.PACK, "en": en.PACK}


def load_pack(language: str | None = None, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    base = dict(_PACKS.get((language or "vi").lower(), vi.PACK))
    patt = ((cfg or {}).get("grading") or {}).get("patterns") or {}
    if not patt:
        return base
    # override per key; regex/numbers passed as strings/lists in config → rebuild the object
    out = dict(base)
    if patt.get("num_regex"):
        out["num_re"] = re.compile(patt["num_regex"], re.IGNORECASE)
    if patt.get("unit"):
        out["unit"] = {k: float(v) for k, v in patt["unit"].items()}
    if patt.get("name_stopwords"):
        out["name_stop"] = set(patt["name_stopwords"])
    if patt.get("honorifics"):
        out["honorific"] = set(patt["honorifics"])
    if patt.get("name_fact_regex"):
        out["name_fact_re"] = re.compile(patt["name_fact_regex"])
    if patt.get("money_fact_regex"):
        out["money_fact_re"] = re.compile(patt["money_fact_regex"])
    return out
