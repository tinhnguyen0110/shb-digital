"""English LANGUAGE-PACK (L3 refactor 12/7) — minimal BOOTSTRAP.

For a `language: en` mission. Enough for verify to run (English units, no VN honorifics); refine
further once there's a real en mission (proven via _smoke-en at L6). A diverging mission → override
`config.grading.patterns`.
"""
from __future__ import annotations

import re

# numbers: 1,200,000 · 1.2 · 5.2 · 18% · 3m/2bn/5k (English units) — comma thousands / dot decimal
NUM_RE = re.compile(r"(?<![\w.,])(\d[\d.,]*\d|\d)\s*(%|bn|billion|m\b|million|k\b|thousand)?",
                    re.IGNORECASE)
UNIT = {"bn": 1e9, "billion": 1e9, "m": 1e6, "million": 1e6, "k": 1e3, "thousand": 1e3, "%": 1}
# English has no name-glued honorific like Vietnamese; keep a few common titles + sentence-initial-caps stopwords
NAME_STOP = {"the", "a", "an", "this", "that", "if", "with", "for", "to", "in", "on", "and",
             "or", "not", "mr", "mrs", "ms", "dr", "customer", "client", "bank"}
HONORIFIC = {"mr", "mrs", "ms", "dr", "sir", "madam"}

# key_facts (grader L1): English proper names (≥2 capitalized words) + money $/m/bn/terms (L4 refactor 12/7)
NAME_FACT_RE = re.compile(r"[A-Z][a-z]+(?: [A-Z][a-z]+)+")
MONEY_FACT_RE = re.compile(r"\$\s?\d[\d,.]*|\d+ ?(?:bn|m|k|million|billion)\b|\d+ days? left", re.IGNORECASE)

PACK = {"num_re": NUM_RE, "unit": UNIT, "name_stop": NAME_STOP, "honorific": HONORIFIC,
        "name_fact_re": NAME_FACT_RE, "money_fact_re": MONEY_FACT_RE}
