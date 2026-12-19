"""Q1 (AMA-131): the slots of a query from an LLM instead of the rules in detect.py.

One call per query: the model sees the closed vocabularies and returns a JSON object; `validate` keeps only values
of the vocabulary, so a hallucinated brand or code becomes no filter instead of a wrong one. The result has the shape
of `detect.slot_filters`, so it goes to `lexical.allowed` as it is.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .common import read_jsonl
from .detect import Vocab

PROMPT = """A home user asks about a household appliance. Fill four slots from the question, each with a value copied from the lists below, or null when the question does not state it. Do not guess: a slot the question does not name is null. The question may be Vietnamese typed without diacritics ("may giat" is "máy giặt"), and an error code may be mistyped (the letter O for the digit 0): return the code as the list writes it.

Categories (category_id: names):
{categories}

Brands (brand_id: name):
{brands}

Error codes (brand_id, category_id: codes):
{codes}

Models (brand_id: model codes):
{models}

Question: {query}

Reply with one JSON object and nothing else: {{"category_id": ..., "brand_id": ..., "error_code": ..., "model_code": ...}}"""


def categories(path: Path) -> dict[str, str]:
    return {c["category_id"]: " / ".join(c["name"].values()) for c in read_jsonl(path / "categories.jsonl")}


def prompt(query: str, vocab: Vocab, cats: dict[str, str]) -> str:
    codes: dict[tuple, list[str]] = {}
    for code, entries in sorted(vocab.codes.items()):
        for e in entries:
            codes.setdefault((e["brand_id"], e["category_id"]), []).append(code)
    models: dict[str, list[str]] = {}
    for m, names in vocab.models:
        models.setdefault(m["brand_id"], []).append(names[0])
    lines = lambda d: "\n".join(f"{k if isinstance(k, str) else ', '.join(k)}: {v if isinstance(v, str) else ', '.join(v)}"
                                for k, v in d.items()) or "(none)"
    return PROMPT.format(categories=lines(cats), brands=lines(vocab.brands), codes=lines(codes), models=lines(models),
                         query=query)


def validate(raw: str, vocab: Vocab, cats: set[str] | dict) -> dict | None:
    """Filters from the model's reply. Anything outside the vocabulary is dropped; a code or model is kept only when
    it names exactly one entry for the stated brand and category (the same one-value rule as the rule slots)."""
    found = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        d = json.loads(found.group()) if found else {}
    except json.JSONDecodeError:
        d = {}
    s = lambda k: d[k].strip() if isinstance(d, dict) and isinstance(d.get(k), str) else ""
    category = s("category_id") if s("category_id") in cats else None
    brand = s("brand_id").lower() if s("brand_id").lower() in vocab.brands else None
    code = re.sub(r"[^A-Z0-9]", "", s("error_code").upper())
    entries = {e["error_code_id"] for e in vocab.codes.get(code, [])
               if (not brand or e["brand_id"] == brand) and (not category or e["category_id"] == category)}
    model = re.sub(r"\s", "", s("model_code").upper())
    models = {m["model_id"] for m, names in vocab.models if model in names and (not brand or m["brand_id"] == brand)}
    one = lambda x: next(iter(x)) if len(x) == 1 else None
    f = {"category_id": category, "brand_id": brand, "model_id": one(models), "error_code_id": one(entries)}
    return {k: v for k, v in f.items() if v} or None


def extract(query: str, vocab: Vocab, cats: dict[str, str], llm) -> dict | None:
    """`llm`: pipeline.llm.LLM("claude-haiku-5-5", effort="low", thinking="disabled")."""
    out = llm.chat([{"role": "user", "content": prompt(query, vocab, cats)}], max_tokens=200)
    return validate(out["content"], vocab, cats)
