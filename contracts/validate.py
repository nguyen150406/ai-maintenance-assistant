"""Validate AMA data files against contracts/schemas and check cross-references.

Usage:
    python contracts/validate.py                    # validates contracts/fixtures
    python contracts/validate.py --root data        # validates the real dataset (same layout)

Expected layout under --root:
    vocab/{categories,brands,models,symptoms,error_codes}.jsonl
    registry/sources.csv
    sections/*.jsonl
    cards/*.json | cards/*.jsonl
    cases/*.jsonl                                  (optional)
    benchmark/retrieval/{dev,test}.jsonl           (optional)
    benchmark/retrieval/variants/<split>.<variant>.jsonl (optional)

Requires: jsonschema>=4.18 (pip install jsonschema).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
SCHEMA_DIR = HERE / "schemas"
BASE = "https://ama.example/schemas/"
LIST_COLUMNS = {"brand_ids", "category_ids", "model_ids"}


def load_registry() -> Registry:
    resources = []
    for path in SCHEMA_DIR.glob("*.schema.json"):
        schema = json.loads(path.read_text(encoding="utf-8"))
        resources.append((schema["$id"], Resource.from_contents(schema)))
    return Registry().with_resources(resources)


def validator(registry: Registry, name: str) -> Draft202012Validator:
    schema = registry.contents(BASE + name)
    return Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            rows.append((f"{path}:{n}", json.loads(line)))
    return rows


def read_cards(folder: Path) -> list[tuple[str, dict]]:
    out = []
    for path in sorted(folder.glob("*.json")):
        out.append((str(path), json.loads(path.read_text(encoding="utf-8"))))
    for path in sorted(folder.glob("*.jsonl")):
        out.extend(read_jsonl(path))
    return out


def read_sources(path: Path) -> list[tuple[str, dict]]:
    out = []
    with path.open(encoding="utf-8", newline="") as f:
        for n, row in enumerate(csv.DictReader(f), 2):
            clean = {}
            for key, value in row.items():
                value = (value or "").strip()
                if not value:
                    continue
                clean[key] = [v.strip() for v in value.split(";") if v.strip()] if key in LIST_COLUMNS else value
            out.append((f"{path}:{n}", clean))
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(HERE / "fixtures"))
    root = Path(parser.parse_args().root)
    registry = load_registry()
    errors: list[str] = []

    def check(records, schema_name):
        v = validator(registry, schema_name)
        for where, rec in records:
            for e in sorted(v.iter_errors(rec), key=lambda e: list(e.path)):
                loc = "/".join(map(str, e.path)) or "<root>"
                errors.append(f"{where}: [{schema_name}] {loc}: {e.message}")
        return {where: rec for where, rec in records}

    vocab = root / "vocab"
    cats = check(read_jsonl(vocab / "categories.jsonl"), "category.schema.json")
    brands = check(read_jsonl(vocab / "brands.jsonl"), "brand.schema.json")
    models = check(read_jsonl(vocab / "models.jsonl"), "device-model.schema.json")
    symptoms = check(read_jsonl(vocab / "symptoms.jsonl"), "symptom.schema.json")
    codes = check(read_jsonl(vocab / "error_codes.jsonl"), "error-code.schema.json")
    sources = check(read_sources(root / "registry" / "sources.csv"), "source.schema.json")
    sections = {}
    for path in sorted((root / "sections").glob("*.jsonl")):
        sections.update(check(read_jsonl(path), "section.schema.json"))
    cards = check(read_cards(root / "cards"), "repair-card.schema.json")
    ocr_files = sorted((root / "modules").glob("ocr_result.*.json"))
    ocr = check([(str(p), json.loads(p.read_text(encoding="utf-8"))) for p in ocr_files], "ocr-result.schema.json")
    cases = {}
    for path in sorted((root / "cases").glob("*.jsonl")):
        cases.update(check(read_jsonl(path), "diagnostic-case.schema.json"))
    queries = {}
    for path in sorted((root / "benchmark" / "retrieval").glob("*.jsonl")):
        queries.update(check(read_jsonl(path), "retrieval-query.schema.json"))
        for where, q in queries.items():
            if where.startswith(f"{path}:") and not q["query_id"].startswith(f"q-{path.stem}-"):
                errors.append(f"{where}: query_id must start with 'q-{path.stem}-'")
    variants = {}
    query_ids = {q["query_id"] for q in queries.values()}
    for path in sorted((root / "benchmark" / "retrieval" / "variants").glob("*.jsonl")):
        split, _, name = path.stem.partition(".")
        seen = set()
        for where, v in check(read_jsonl(path), "retrieval-query-variant.schema.json").items():
            variants[where] = v
            if v["variant"] != name or not v["query_id"].startswith(f"q-{split}-"):
                errors.append(f"{where}: belongs in variants/{v['query_id'].split('-')[1]}.{v['variant']}.jsonl")
            if v["query_id"] not in query_ids:
                errors.append(f"{where}: {v['query_id']} is not a retrieval query")
            if v["query_id"] in seen:
                errors.append(f"{where}: second {name} variant of {v['query_id']}")
            seen.add(v["query_id"])

    # ---- uniqueness -------------------------------------------------------
    def ids(table, key):
        seen = {}
        for where, rec in table.items():
            k = rec.get(key)
            if k in seen:
                errors.append(f"{where}: duplicate {key} {k!r} (first at {seen[k]})")
            seen.setdefault(k, where)
        return set(seen)

    cat_ids, brand_ids, model_ids = ids(cats, "category_id"), ids(brands, "brand_id"), ids(models, "model_id")
    symptom_ids, code_ids = ids(symptoms, "symptom_id"), ids(codes, "error_code_id")
    source_ids, section_ids, card_ids = ids(sources, "source_id"), ids(sections, "section_id"), ids(cards, "card_id")
    ids(cases, "case_id")
    ids(queries, "query_id")

    def need(where, kind, value, pool):
        if value not in pool:
            errors.append(f"{where}: unknown {kind} {value!r}")

    def check_evidence(where, refs):
        for ref in refs or []:
            need(where, "source", ref["document_id"], source_ids)
            need(where, "section", ref["section_id"], section_ids)
            if not ref["section_id"].startswith(ref["document_id"] + "#"):
                errors.append(f"{where}: section {ref['section_id']} does not belong to {ref['document_id']}")

    # ---- naming rules and references --------------------------------------
    for where, b in brands.items():
        for c in b.get("category_ids", []):
            need(where, "category", c, cat_ids)
    for where, m in models.items():
        need(where, "brand", m["brand_id"], brand_ids)
        need(where, "category", m["category_id"], cat_ids)
        expected = m["brand_id"] + ":" + re.sub(r"\s+", "", m["model_code"].split("/")[0]).lower()
        if m["model_id"] != expected:
            errors.append(f"{where}: model_id should be {expected!r}")
    for where, s in symptoms.items():
        need(where, "category", s["category_id"], cat_ids)
        if not s["symptom_id"].startswith(s["category_id"] + "."):
            errors.append(f"{where}: symptom_id must start with '{s['category_id']}.'")
    for where, c in codes.items():
        need(where, "brand", c["brand_id"], brand_ids)
        need(where, "category", c["category_id"], cat_ids)
        expected = f"{c['brand_id']}:{c['category_id']}:{c['code']}"
        if c["error_code_id"] != expected:
            errors.append(f"{where}: error_code_id should be {expected!r}")
        for m in c.get("applies_to_models", []):
            need(where, "model", m, model_ids)
        for s in c.get("symptom_ids", []):
            need(where, "symptom", s, symptom_ids)
        check_evidence(where, c.get("evidence"))
    for where, s in sources.items():
        for b in s.get("brand_ids", []):
            need(where, "brand", b, brand_ids)
        for c in s.get("category_ids", []):
            need(where, "category", c, cat_ids)
        for m in s.get("model_ids", []):
            need(where, "model", m, model_ids)
    for where, sec in sections.items():
        need(where, "source", sec["document_id"], source_ids)
        if not sec["section_id"].startswith(sec["document_id"] + "#"):
            errors.append(f"{where}: section_id must start with '{sec['document_id']}#'")
    for where, card in cards.items():
        cid = card["card_id"]
        need(where, "category", card["category_id"], cat_ids)
        if not cid.startswith(f"card:{card['category_id']}:"):
            errors.append(f"{where}: card_id must start with 'card:{card['category_id']}:'")
        for b in card["applies_to"]["brand_ids"]:
            need(where, "brand", b, brand_ids)
        for m in card["applies_to"]["model_ids"]:
            need(where, "model", m, model_ids)
        for s in card["trigger"].get("symptom_ids", []):
            need(where, "symptom", s, symptom_ids)
        for c in card["trigger"].get("error_code_ids", []):
            need(where, "error code", c, code_ids)
        overlap = set(card.get("authors", [])) & set(card.get("reviewed_by", []))
        if overlap:
            errors.append(f"{where}: reviewer must not be an author ({', '.join(sorted(overlap))})")
        seen_cause, seen_sec = set(), set()
        for cause in card["causes"]:
            for key, pool in (("cause_id", seen_cause), ("section_id", seen_sec)):
                if cause[key] in pool:
                    errors.append(f"{where}: duplicate {key} {cause[key]!r}")
                pool.add(cause[key])
            if not cause["section_id"].startswith(cid + "#"):
                errors.append(f"{where}: cause section_id must start with '{cid}#'")
            check_evidence(where, cause["evidence"])
            for step in cause["steps"]:
                check_evidence(where, step.get("evidence"))
            orders = [s["order"] for s in cause["steps"]]
            if orders != list(range(1, len(orders) + 1)):
                errors.append(f"{where}: steps of {cause['cause_id']} must be ordered 1..n")

    causes = {(card["card_id"], c["cause_id"]): c for card in cards.values() for c in card["causes"]}
    for where, case in cases.items():
        need(where, "category", case["category_id"], cat_ids)
        if not case["case_id"].startswith(f"case:{case['category_id']}:"):
            errors.append(f"{where}: case_id must start with 'case:{case['category_id']}:'")
        inp, exp = case["input"], case["expected"]
        if "brand_id" in inp:
            need(where, "brand", inp["brand_id"], brand_ids)
        if "model_id" in inp:
            need(where, "model", inp["model_id"], model_ids)
        for s in exp.get("symptom_ids", []):
            need(where, "symptom", s, symptom_ids)
        if "error_code_id" in exp:
            need(where, "error code", exp["error_code_id"], code_ids)
        for ref in exp.get("hypotheses", []) + exp.get("steps", []):
            cause = causes.get((ref["card_id"], ref["cause_id"]))
            if cause is None:
                errors.append(f"{where}: unknown card cause {ref['card_id']}/{ref['cause_id']}")
            elif "order" in ref:
                step = next((s for s in cause["steps"] if s["order"] == ref["order"]), None)
                if step is None or step["actor"] == "technician":
                    errors.append(f"{where}: step {ref['order']} of {ref['cause_id']} is missing or technician-only")
        check_evidence(where, case["evidence"])
        if set(case["authors"]) & set(case.get("reviewed_by", [])):
            errors.append(f"{where}: reviewer must not be an author")

    model_brand = {m["model_id"]: m["brand_id"] for m in models.values()}
    code_slots = {c["error_code_id"]: (c["brand_id"], c["category_id"]) for c in codes.values()}
    for where, q in queries.items():
        slots = {**q.get("hidden_facts", {}), **q}
        for key, kind, pool in (("category_id", "category", cat_ids), ("brand_id", "brand", brand_ids),
                                ("model_id", "model", model_ids), ("error_code_id", "error code", code_ids)):
            if key in slots:
                need(where, kind, slots[key], pool)
        if "model_id" in slots and slots.get("brand_id") != model_brand.get(slots["model_id"]):
            errors.append(f"{where}: model {slots['model_id']} needs brand_id {model_brand.get(slots['model_id'])!r}")
        if q.get("error_code_id") in code_slots and code_slots[q["error_code_id"]] != (q.get("brand_id"), q.get("category_id")):
            errors.append(f"{where}: error code {q['error_code_id']} disagrees with brand_id/category_id")
        if "error_code" in q:
            known = {cid.rsplit(":", 1)[1] for cid, (_, cat) in code_slots.items() if cat == slots.get("category_id")}
            if q["error_code"] not in known:
                errors.append(f"{where}: error_code {q['error_code']!r} is not a {slots.get('category_id')} code in the vocab")
            if "error_code_id" in q and not q["error_code_id"].endswith(":" + q["error_code"]):
                errors.append(f"{where}: error_code {q['error_code']!r} does not match error_code_id")

    total = sum(map(len, (cats, brands, models, symptoms, codes, sources, sections, cards, ocr, cases, queries, variants)))
    if errors:
        print("\n".join(errors))
        print(f"\nFAILED: {len(errors)} error(s) in {total} records under {root}")
        return 1
    print(f"OK: {total} records under {root} are valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
