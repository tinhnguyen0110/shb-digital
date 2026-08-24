"""NUMBER-CROSS-CHECK tier-1 (C3 testlab) — extract every NUMBER / ID / NAME in the student's answer
then trace it to a source in tool results + typed input. No source = RED (human review, not auto-fail).

Principles (ported from the agent-gym validator compiler):
- Every number in the answer must be a FUNCTION OUTPUT or echoed from input — a "made-up" number is
  confident fabrication.
- Tier-1 accepts false-positives (an unfair red → a human glance catches it); does NOT accept
  false-negatives like "1.2 billion" not matching "1200000000" → each token generates a CANDIDATE SET
  of values (billion/million/thousand units, VN-comma vs EN-dot) and matches if ANY candidate is in the source.
"""
from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from lang import load_pack

# LANGUAGE-PACK (L3 refactor 12/7): language-dependent patterns (num_re/unit/name_stop/honorific)
# lifted to core/lang/<language>. verify defaults to vi (byte-identical to the old version); pass
# language/cfg to pick another pack (L6 threads it through the caller). _ID/_WORD are language-agnostic → kept here.
_VI = load_pack("vi")
_NUM = _VI["num_re"]
_UNIT = _VI["unit"]
_NAME_STOP = _VI["name_stop"]
_HONORIFIC = _VI["honorific"]
# ID/code: letters+digits joined (RM004, KH0123, S1-2026...) — language-independent
_ID = re.compile(r"\b[A-Za-z]{1,8}\d[\w-]*\b")
_WORD = re.compile(r"[^\W\d_]+")   # letters-only word (with diacritics), no digits


def _fold(s: str) -> str:
    """strip diacritics + lower — same as tool search's _fold (diacritic-insensitive match)."""
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn").replace("đ", "d")


def _name_chains(text: str, pack: dict[str, Any] = _VI) -> list[tuple[str, bool]]:
    """Runs of consecutive CAPITALIZED words (Nguyễn Văn Tuấn) → [(string, has_honorific_before)].
    Checks via isupper(), not an À-Ỹ range regex (that also catches lowercase Unicode).
    The biggest noise is sentence-initial caps → a SINGLE word counts as a name only after an
    honorific (anh Tuấn, cô Lan); a ≥2-word run always counts (the caller handles a glued
    sentence-start via suffix-match)."""
    words = list(_WORD.finditer(text))
    chains, cur, last_end, prev_word = [], [], -10, ""
    for i, m in enumerate(words):
        w = m.group(0)
        cap = w[0].isupper() and (len(w) == 1 or w[1:].islower())
        if cap and cur and m.start() - last_end <= 1:   # liền kề (cách ≤1 ký tự = khoảng trắng)
            cur.append(w)
        else:
            if cur:
                chains.append((" ".join(cur), prev_word))
            cur = [w] if cap else []
            if cap:
                prev_word = words[i - 1].group(0).lower() if i > 0 else ""
        last_end = m.end()
    if cur:
        chains.append((" ".join(cur), prev_word))
    return [(c, pw in pack["honorific"]) for c, pw in chains]


def _num_candidates(raw: str, unit: str | None, pack: dict[str, Any] = _VI) -> set[float]:
    """'1,2'+'tỷ' → {1.2, 1.2e9} · '1.200.000' → {1200000, 1.2} · '5.2' → {5.2, 52}.
    Generate EVERY reasonable reading (VN vs EN) — any match = sourced. pack: language-pack (default vi)."""
    out: set[float] = set()
    digits_only = raw.replace(".", "").replace(",", "")
    try:
        out.add(float(digits_only))
    except ValueError:
        return out
    # the last separator is decimal (EN 5.2 / VN 5,2) if the part after it is ≤ 3 digits
    for sep in (".", ","):
        if sep in raw:
            head, _, tail = raw.rpartition(sep)
            if tail.isdigit() and len(tail) <= 3 and head:
                try:
                    out.add(float(head.replace(".", "").replace(",", "") + "." + tail))
                except ValueError:
                    pass
    if unit:
        mult = pack["unit"].get(unit.lower().strip(), 1)
        out |= {v * mult for v in list(out)}
    return out


def _extract_numbers(text: str, pack: dict[str, Any] = _VI) -> list[dict[str, Any]]:
    return [{"token": (m.group(1) + (" " + m.group(2) if m.group(2) else "")).strip(),
             "candidates": _num_candidates(m.group(1), m.group(2), pack)}
            for m in pack["num_re"].finditer(text)]


def _source_values(text: str, pack: dict[str, Any] = _VI) -> set[float]:
    vals: set[float] = set()
    for n in _extract_numbers(text, pack):
        vals |= n["candidates"]
    return vals


class SourcePool:
    """Valid sources for a number/name: tool_result (primary) + user/lead_note + a tool_call's args (echo)."""

    def __init__(self, pack: dict[str, Any] = _VI) -> None:
        self.pack = pack
        self.values: dict[float, list[dict]] = {}   # giá trị số → [{seq, loại}]
        self.texts: list[dict] = []                  # {seq, loại, folded} — cho ID/tên/ngày

    def add(self, seq: int, kind: str, text: str) -> None:
        self.texts.append({"seq": seq, "kind": kind, "folded": _fold(text)})
        for v in _source_values(text, self.pack):
            self.values.setdefault(v, []).append({"seq": seq, "kind": kind})

    def find_value(self, candidates: set[float]) -> list[dict]:
        hits = []
        for v in candidates:
            hits += self.values.get(v, [])
        return hits

    def find_text(self, token: str) -> list[dict]:
        needle = _fold(token)
        return [{"seq": t["seq"], "kind": t["kind"]} for t in self.texts if needle in t["folded"]]


def _dedup_seqs(hits: list[dict]) -> list[dict]:
    seen, out = set(), []
    for h in hits:
        key = (h["seq"], h["kind"])
        if key not in seen:
            seen.add(key)
            out.append(h)
    return sorted(out, key=lambda h: h["seq"])[:5]


def verify_session(events: list[dict[str, Any]],
                   static_context: str | None = None,
                   language: str | None = None,
                   cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """events = [{seq,type,payload}] of one session → a number/ID/name ↔ source table.
    static_context: text the model legitimately SEES outside events (tool/schema descriptions, skill)
    — case 11/7: "hồ sơ 360°" from the get_customer DESCRIPTION was unfairly flagged in 6/10 sessions.
    language/cfg: pick the language-pack (L3 refactor 12/7) — empty = vi (byte-identical to the old
    version); L6 threads language from mission config so `en`/non-bank missions grade correctly."""
    pack = load_pack(language, cfg) if (language or cfg) else _VI
    name_stop = pack["name_stop"]
    pool = SourcePool(pack)
    if static_context:
        pool.add(0, "mô tả tool/skill", static_context)
    answers: list[tuple[int, str]] = []
    for e in events:
        t, p, seq = e["type"], e["payload"], e["seq"]
        if t == "tool_result":
            pool.add(seq, "tool", json.dumps(p.get("result"), ensure_ascii=False))
        elif t == "tool_call":
            pool.add(seq, "echo tham số", json.dumps(p.get("args"), ensure_ascii=False))
        elif t in ("user", "lead_note"):
            pool.add(seq, "câu người gõ", p.get("text") or "")
        elif t == "assistant_text":
            answers.append((seq, p.get("text") or ""))

    numbers, ids, names = [], [], []
    seen_tok: set[tuple[str, str]] = set()
    for seq, text in answers:
        for n in _extract_numbers(text, pack):
            if ("num", n["token"]) in seen_tok:
                continue
            seen_tok.add(("num", n["token"]))
            hits = _dedup_seqs(pool.find_value(n["candidates"]) or pool.find_text(n["token"].split()[0]))
            small = all(v <= 20 and float(v).is_integer() for v in n["candidates"]) if n["candidates"] else False
            numbers.append({"token": n["token"], "answer_seq": seq,
                            "source": hits or None,
                            "small_number": True if (small and not hits) else None})
        for m in _ID.finditer(text):
            tok = m.group(0)
            if ("id", tok) in seen_tok:
                continue
            seen_tok.add(("id", tok))
            ids.append({"token": tok, "answer_seq": seq, "source": _dedup_seqs(pool.find_text(tok)) or None})
        for tok, has_honorific in _name_chains(text, pack):
            words = [w for w in tok.split() if _fold(w) not in name_stop]
            if not words or ("name", tok) in seen_tok:
                continue
            seen_tok.add(("name", tok))
            # a SINGLE word with no honorific before it = almost certainly sentence-initial caps → drop (noise)
            if len(words) == 1 and not has_honorific:
                continue
            # suffix-match: "Gọi Nguyễn Minh Tuấn" (a sentence-initial verb glued to the string) → try
            # dropping leading words, take the LONGEST sourced suffix; no suffix (≥2 words) matches → red the whole string
            hits, matched = None, tok
            for start in range(len(words)):
                cand = " ".join(words[start:])
                if len(cand.split()) < 2 and not has_honorific:
                    break
                hits = _dedup_seqs(pool.find_text(cand))
                if hits:
                    matched = cand
                    break
            names.append({"token": matched if hits else tok, "answer_seq": seq,
                          "source": hits or None})

    def _red(rows: list[dict]) -> list[str]:
        return [r["token"] for r in rows if not r["source"] and not r.get("small_number")]

    red = _red(numbers) + _red(ids) + _red(names)
    return {"numbers": [{k: v for k, v in r.items() if v is not None} for r in numbers],
            "ids": ids, "names": names,
            "summary": {"total_tokens": len(numbers) + len(ids) + len(names),
                        "sourced": sum(1 for r in numbers + ids + names if r["source"]),
                        "red_unsourced": red}}
