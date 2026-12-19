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
    code = "".join(s("error_code").upper().split())  # case and spaces only: codes such as RED-BLINK-2 keep their hyphens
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


LLM_FILTERS = ("llm", "llm-fallback")
_CLIENTS: dict = {}


def llm_filters(query: str, vocab: Vocab, vocab_path: Path, mode: str, model: str = "claude-haiku-5-5") -> dict | None:
    """`filters: llm` = the LLM slots; `llm-fallback` = the rule slots, and the LLM only when the rules find none."""
    from .detect import slot_filters
    from .llm import LLM

    if mode == "llm-fallback" and (f := slot_filters(query, vocab)):
        return f
    if vocab_path not in _CLIENTS:
        _CLIENTS[vocab_path] = (categories(vocab_path), LLM(model, effort="low", thinking="disabled"))
    return extract(query, vocab, *_CLIENTS[vocab_path])


SLOTS = ("category_id", "brand_id", "model_id", "error_code_id")


def accuracy(version: str = "kb-2026-12-10-53593f", model: str = "claude-haiku-5-5") -> dict:
    """Rule slots and LLM slots against the gold slots of dev and its `nodiac` and `xl` variants: per slot, how many
    were predicted, how many gold values exist and how many predictions equal the gold value (precision =
    hit/predicted, recall = hit/gold), plus every query where the two extractors differ. `calls`: the tokens, spend
    and latency of the LLM calls, from the client's log (llm_calls.usage), so a rerun from the cache reports the same."""
    from .common import DATA
    from .detect import slot_filters
    from .llm import LLM
    from .llm_calls import cache_key, usage

    bench, vocab_path = DATA / "benchmark" / "retrieval", DATA / "indexes" / version / "vocab"
    vocab, cats, llm = Vocab(vocab_path), categories(vocab_path), LLM(model, effort="low", thinking="disabled")
    gold = {q["query_id"]: q for q in read_jsonl(bench / "dev.jsonl")}
    report: dict = {"version": version, "model": model, "sets": {}}
    keys = []
    for name, path in (("dev", bench / "dev.jsonl"), ("nodiac", bench / "variants" / "dev.nodiac.jsonl"),
                       ("xl", bench / "variants" / "dev.xl.jsonl")):
        counts = {m: {s: {"predicted": 0, "gold": 0, "hit": 0} for s in SLOTS} for m in ("rules", "llm")}
        rows = []
        for q in read_jsonl(path):
            messages = [{"role": "user", "content": prompt(q["text"], vocab, cats)}]
            out = llm.chat(messages, max_tokens=200)
            keys.append(cache_key(llm, messages, max_tokens=200))
            found = {"rules": slot_filters(q["text"], vocab) or {}, "llm": validate(out["content"], vocab, cats) or {}}
            g = {s: gold[q["query_id"]].get(s) for s in SLOTS}
            for m, f in found.items():
                for s in SLOTS:
                    c = counts[m][s]
                    c["predicted"] += bool(f.get(s))
                    c["gold"] += bool(g[s])
                    c["hit"] += bool(f.get(s)) and f.get(s) == g[s]
            rows.append({"query_id": q["query_id"], "gold": {s: v for s, v in g.items() if v}, **found,
                         "raw": out["content"]})
        report["sets"][name] = {"n": len(rows), "counts": counts, "queries": rows,
                                "differ": [r["query_id"] for r in rows if r["rules"] != r["llm"]]}
    report["calls"] = usage(keys, model=model)
    return report


def changed(folder: Path, baseline: str = "g5-minilm-stage", system: str = "q1-llm") -> dict:
    """Per set, the queries whose nDCG@10 differs between the run records of the baseline and of the system (written by
    `pipeline eval`; a set without both records is left out)."""
    out = {}
    for name, suffix in (("dev", ""), ("nodiac", ".nodiac"), ("xl", ".xl")):
        a, b = (folder / f"{s}{suffix}.dev.json" for s in (baseline, system))
        if a.exists() and b.exists():
            pa, pb = (json.loads(p.read_text(encoding="utf-8"))["per_query"] for p in (a, b))
            out[name] = sorted(q for q in pa if pa[q]["ndcg@10"] != pb[q]["ndcg@10"])
    return out


if __name__ == "__main__":
    from .common import DATA

    folder = DATA.parent / "eval" / "results" / "q1-llm-slots"
    out = folder / "slots"  # a subfolder: the experiment folder itself holds only run records (write_summary reads *.json)
    out.mkdir(parents=True, exist_ok=True)
    rep = {**accuracy(), "retrieval_changed": changed(folder)}
    (out / "accuracy.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name, s in rep["sets"].items():
        print(name, s["n"], json.dumps(s["counts"]), "differ:", len(s["differ"]))
    print(rep["calls"], "nDCG@10 differs from the baseline:", rep["retrieval_changed"])
