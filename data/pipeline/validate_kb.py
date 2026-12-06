"""AMA-40: integrity and compatibility checks before data reaches retrieval (data-knowledge-base.md B9).

Errors block (exit code 1); warnings are reported only. Checks that need git-ignored files (raw/, processed/,
indexes/) run only where those folders exist, so CI checks the committed metadata.
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

from .common import DATA, read_jsonl, read_registry, sha256_file, sha256_text, split_list

REQUIRED = ("source_id", "source_type", "trust_level", "title", "publisher", "url", "language", "category_ids",
            "licence", "status")
CHUNK_COPY = ("source_type", "trust_level", "category_ids", "brand_ids", "model_ids")


def check(root: Path = DATA, version: str | None = None) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    _, rows = read_registry(root / "registry" / "sources.csv")
    reg = {}
    for n, r in enumerate(rows, 2):
        where = f"registry line {n} ({r.get('source_id')})"
        if r["source_id"] in reg:
            errors.append(f"{where}: duplicate source_id")
        reg[r["source_id"]] = r
        errors += [f"{where}: {c} is empty" for c in REQUIRED if not (r.get(c) or "").strip()]
        if r["status"] == "excluded" and not r.get("excluded_reason"):
            errors.append(f"{where}: excluded without excluded_reason")
        if r["status"] in ("collected", "ingested") and not (r.get("sha256") and r.get("retrieved_at")):
            errors.append(f"{where}: {r['status']} without sha256 or retrieved_at")

    # ---- raw files <-> registry (only where raw/ exists)
    raw = root / "raw"
    if raw.is_dir():
        by_slug = {sid.split(":", 1)[1]: r for sid, r in reg.items()}
        for f in sorted(p for p in raw.iterdir() if p.is_file() and not p.name.startswith(".")):
            r = by_slug.get(f.stem)
            if r is None:
                errors.append(f"raw/{f.name}: no registry row (unattributed file)")
            elif r.get("sha256") and sha256_file(f) != r["sha256"]:
                errors.append(f"raw/{f.name}: sha256 differs from the registry (file changed: register a new source)")
        for sid, r in reg.items():
            if r["status"] in ("collected", "ingested") and not list(raw.glob(sid.split(":", 1)[1] + ".*")):
                errors.append(f"{sid}: status {r['status']} but no raw file")

    # ---- vocabularies and model compatibility
    models = {x["model_id"]: x for x in read_jsonl(root / "vocab" / "models.jsonl")}
    codes = {x["error_code_id"]: x for x in read_jsonl(root / "vocab" / "error_codes.jsonl")}
    for sid, r in reg.items():
        brands, cats = split_list(r.get("brand_ids", "")), split_list(r.get("category_ids", ""))
        for m in split_list(r.get("model_ids", "")):
            if m not in models:
                errors.append(f"{sid}: unknown model {m}")
            elif models[m]["brand_id"] not in brands or models[m]["category_id"] not in cats:
                errors.append(f"{sid}: model {m} ({models[m]['brand_id']}, {models[m]['category_id']}) "
                              f"does not belong to the source's brands {brands} / categories {cats}")
    for cid, c in codes.items():
        for m in c.get("applies_to_models", []):
            if m in models and (models[m]["brand_id"], models[m]["category_id"]) != (c["brand_id"], c["category_id"]):
                errors.append(f"{cid}: model {m} is not a {c['brand_id']} {c['category_id']}")
    for path in sorted((root / "cards").glob("*.json")):
        card = json.loads(path.read_text(encoding="utf-8"))
        brands = card["applies_to"]["brand_ids"]
        for m in card["applies_to"]["model_ids"]:
            if m in models and (models[m]["category_id"] != card["category_id"]
                                or (brands and models[m]["brand_id"] not in brands)):
                errors.append(f"{card['card_id']}: model {m} does not match the card's category or brands")

    # ---- sections
    texts_dir = root / "processed" / "sections"
    seen_hash = collections.defaultdict(set)
    with_sections = set()
    for path in sorted((root / "sections").glob("*.jsonl")):
        metas = read_jsonl(path)
        texts = {t["section_id"]: t["text"] for t in read_jsonl(texts_dir / path.name)} if texts_dir.is_dir() else None
        for n, m in enumerate(metas, 1):
            sid, doc = m["section_id"], m["document_id"]
            with_sections.add(doc)
            if reg.get(doc, {}).get("status") != "ingested":
                errors.append(f"{sid}: its source {doc} is not an ingested registry row (orphan section)")
            if sid != f"{doc}#s{n:04d}" or m["order"] != n:
                errors.append(f"{sid}: IDs must run {doc}#s0001.. in order (found position {n})")
            if doc in seen_hash[m["text_sha256"]]:
                errors.append(f"{sid}: duplicate text inside {doc}")
            seen_hash[m["text_sha256"]].add(doc)
            if texts is not None:
                if sid not in texts:
                    errors.append(f"{sid}: no extracted text (run `pipeline extract`)")
                elif sha256_text(texts[sid]) != m["text_sha256"]:
                    errors.append(f"{sid}: text differs from its committed text_sha256 (section IDs must stay frozen)")
    for sid, r in reg.items():
        if r["status"] == "ingested" and sid not in with_sections:
            errors.append(f"{sid}: ingested but has no sections")
    dup = sum(1 for docs in seen_hash.values() if len(docs) > 1)
    if dup:
        warnings.append(f"{dup} section texts appear in more than one document (kept: separate sources)")

    # ---- frozen benchmark test splits (AMA-34)
    frozen = root / "benchmark" / "FROZEN.sha256"
    if frozen.exists():
        for line in frozen.read_text(encoding="utf-8").splitlines():
            digest, name = line.split(maxsplit=1)
            f = root / "benchmark" / name
            if not f.exists() or sha256_file(f) != digest:
                errors.append(f"benchmark/{name}: frozen test split changed or missing (write a new version instead)")

    # ---- index version (the given one, else the latest build if any)
    builds = sorted((root / "indexes").glob("kb-*/manifest.json"))
    if version or builds:
        path = root / "indexes" / version if version else max(
            (b.parent for b in builds), key=lambda p: json.loads((p / "manifest.json").read_text())["created_at"])
        errors += check_index(path, reg, root)
    return errors, warnings


def check_index(path: Path, reg: dict, root: Path) -> list[str]:
    import numpy as np

    v, errors = path.name, []
    m = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    chunks = read_jsonl(path / "chunks.jsonl")
    sections = {s["section_id"]: s for s in read_jsonl(path / "sections.jsonl")}
    sources = {s["source_id"]: s for s in read_jsonl(path / "sources.jsonl")}
    counts = {"sources": len(sources), "sections": len(sections), "chunks": len(chunks)}
    errors += [f"{v}: manifest says {m['counts'][k]} {k}, files have {n}" for k, n in counts.items()
               if m["counts"][k] != n]
    ids = collections.Counter(c["chunk_id"] for c in chunks)
    errors += [f"{v}: duplicate chunk_id {i}" for i, n in ids.items() if n > 1]
    for c in chunks:
        sec, src = sections.get(c["section_id"]), sources.get(c["document_id"])
        if sec is None or src is None or c["chunk_id"].split("@")[0] != c["section_id"]:
            errors.append(f"{v}: orphan chunk {c['chunk_id']}")
            continue
        diff = [k for k in CHUNK_COPY if c.get(k) != src.get(k)]
        if diff:
            errors.append(f"{v}: chunk {c['chunk_id']} metadata differs from its source: {', '.join(diff)}")
    for sid, s in sources.items():
        if not sid.startswith("card:") and reg.get(sid, {}).get("sha256") != s.get("sha256"):
            errors.append(f"{v}: source {sid} is no longer in the registry with the same checksum (stale index)")
    emb = path / "embeddings.npy"
    if m["embedding"]:
        if not emb.exists():
            errors.append(f"{v}: manifest names {m['embedding']['model']} but embeddings.npy is missing")
        else:
            shape = np.load(emb, mmap_mode="r").shape
            if shape != (len(chunks), m["embedding"]["dim"]):
                errors.append(f"{v}: embeddings shape {shape} != ({len(chunks)}, {m['embedding']['dim']})")
            if m["embedding"]["model"] != m["config"]["dense"]["model"]:
                errors.append(f"{v}: embedding model differs from the build config")
    return errors


def freeze_benchmark(root: Path = DATA) -> list[str]:
    """Record the checksum of every benchmark test split; validate fails if one changes afterwards."""
    bench = root / "benchmark"
    files = sorted(p.relative_to(bench).as_posix() for p in bench.glob("*/test*.jsonl"))
    (bench / "FROZEN.sha256").write_text("".join(f"{sha256_file(bench / f)}  {f}\n" for f in files), encoding="utf-8")
    return files


def run(version: str | None = None, root: Path = DATA, freeze: bool = False) -> int:
    if freeze:
        print("frozen:", ", ".join(freeze_benchmark(root)) or "no test split yet")
    errors, warnings = check(root, version)
    for e in errors:
        print("ERROR  ", e)
    for w in warnings:
        print("WARNING", w)
    skipped = [d for d in ("raw", "processed", "indexes") if not (root / d).is_dir()]
    print(f"{'FAILED' if errors else 'OK'}: {len(errors)} blocking error(s), {len(warnings)} warning(s)"
          + (f"; skipped checks on absent {', '.join(skipped)}/" if skipped else ""))
    return 1 if errors else 0
