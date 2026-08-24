"""Vietnamese LANGUAGE-PACK (L3 refactor 12/7) — LANGUAGE-DEPENDENT verify cross-check patterns.

Lifted VERBATIM from grading/verify.py (kept regex/dict/order identical → verify byte-identical).
A `language: vi` mission uses this default; to diverge, declare `config.grading.patterns` (hybrid
12/7 — core/lang is the default by language code, config overrides). A different domain `language: en`
uses lang/en.py.

The PACK holds: num_re (regex catching number + unit), unit (unit→factor), name_stop (sentence-initial-caps
words that are NOT names), honorific (honorifics preceding a proper name). _ID/_WORD are NOT here — they
are language-agnostic (letters+digits / Unicode word), kept in verify.py.
"""
from __future__ import annotations

import re

# numbers: 1200 · 1.200.000 · 1,2 · 5.2 · 18% — NOT glued to preceding letters/digits (avoid eating an ID tail like "RM004")
NUM_RE = re.compile(r"(?<![\w.,])(\d[\d.,]*\d|\d)\s*(%|tỷ|ty|tỉ|triệu|trieu|tr\b|nghìn|nghin|k\b)?",
                    re.IGNORECASE)
UNIT = {"tỷ": 1e9, "ty": 1e9, "tỉ": 1e9, "triệu": 1e6, "trieu": 1e6, "tr": 1e6,
        "nghìn": 1e3, "nghin": 1e3, "k": 1e3, "%": 1}
# common words often capitalized sentence-initially / honorifics — not a NAME that needs sourcing
NAME_STOP = {"anh", "chị", "cô", "chú", "ông", "bà", "em", "khách", "hàng", "ngân", "tôi",
             "hôm", "sáng", "chiều", "tối", "thứ", "chủ", "nếu", "trong", "với", "để", "các",
             "không", "có", "đây", "vâng", "lưu", "gợi", "tóm", "kết", "bước", "ưu", "theo"}
HONORIFIC = {"anh", "chị", "cô", "chú", "ông", "bà", "em", "bạn", "khách"}

# key_facts (grader L1): extract proper names + anchor money/terms from ground_truth (L4 refactor 12/7)
NAME_FACT_RE = re.compile(r"[A-ZĐ][a-zà-ỹ]+(?: [A-ZĐ][a-zà-ỹ]+)+")   # tên riêng ≥2 từ
MONEY_FACT_RE = re.compile(r"\d[\d.]{5,}đ|\d+ ?(?:tỷ|triệu|tr\b)|CÒN \d+ NGÀY")

PACK = {"num_re": NUM_RE, "unit": UNIT, "name_stop": NAME_STOP, "honorific": HONORIFIC,
        "name_fact_re": NAME_FACT_RE, "money_fact_re": MONEY_FACT_RE}
