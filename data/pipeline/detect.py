"""R6 (AMA-49): find the error codes, models and brands a query names, from the vocab frozen with the index.

Only what the text states: no gold slots. Used by query-adaptive fusion and the exact-match boost in evaluate.py,
and by language-aware fusion (Q3, AMA-85) for the words that read the same in Vietnamese and English.
"""
from __future__ import annotations

import re
from itertools import pairwise
from pathlib import Path

from .common import read_jsonl

TOKEN = re.compile(r"[A-Za-z0-9]+")


class Vocab:
    def __init__(self, path: Path):
        self.brands = {b["brand_id"]: b["name"].lower() for b in read_jsonl(path / "brands.jsonl")}
        self.codes: dict[str, list[dict]] = {}
        for e in read_jsonl(path / "error_codes.jsonl"):
            self.codes.setdefault(e["code"].upper(), []).append(e)
        self.models = [(m, [m["model_code"].upper(), *(v.upper() for v in m.get("variants") or [])])
                       for m in read_jsonl(path / "models.jsonl")]


def detect(text: str, vocab: Vocab) -> dict[str, set[str]]:
    """{"brand_ids", "model_ids", "error_code_ids"}. A token counts as a code only if it has a digit or is not all
    lowercase ("off", "of" and "cl" are words; "OFF", "dE" and "A3" are codes); two adjacent codes-like tokens are
    also tried joined ("OF OF" is Samsung's OFOF). When a brand is named, only its codes are kept, so a misread code
    ("OE" for LG's 0E) finds nothing."""
    low = text.lower()
    brands = {b for b, name in vocab.brands.items() if re.search(rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])", low)}
    toks = [t if any(c.isdigit() for c in t) or not t.islower() else None for t in TOKEN.findall(text)]
    cands = {t.upper() for t in toks if t} | {(a + b).upper() for a, b in pairwise(toks) if a and b}
    models = set()
    for t in cands:
        if len(t) >= 6 and re.search(r"\d", t) and re.search(r"[A-Z]", t):
            for m, codes in vocab.models:
                if any(c.startswith(t) or t.startswith(c) for c in codes):  # partial model codes (README convention 3)
                    models.add(m["model_id"])
                    brands.add(m["brand_id"])
    codes = {e["error_code_id"] for t in cands for e in vocab.codes.get(t, [])}
    if brands:
        codes = {c for c in codes if c.split(":", 1)[0] in brands}
    return {"brand_ids": brands, "model_ids": models, "error_code_ids": codes}


def crossing(text: str, vocab: Vocab) -> str:
    """Q3: the query words that read the same in Vietnamese and English: tokens with a digit (codes, model numbers,
    numbers), vocab error codes ("dE", "OE") and brand names. Empty if there are none."""
    low = text.lower()
    out = [t for t in TOKEN.findall(text) if any(c.isdigit() for c in t) or (not t.islower() and t.upper() in vocab.codes)]
    out += [n for n in vocab.brands.values() if re.search(rf"(?<![a-z0-9]){re.escape(n)}(?![a-z0-9])", low)]
    return " ".join(out)
