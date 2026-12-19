"""G0 (AMA-150): the judge-set, the members' blind sheets and the kappa between two labellings of it.

    python -m pipeline.judgeset sample             # manifest -> eval/results/g0-judge, sheets -> eval/cache/g0-judge
    python -m pipeline.judgeset kappa A B [C ...]  # filled sheets (.tsv) and/or judge outputs (.json), every pair

Nothing here judges an answer: sampling reads only the abstention marker, the qrels grades of the context and the
query language. Sheets repeat KB text, so they stay in eval/cache (git-ignored); the manifest holds ids only.
"""
import argparse
import csv
import hashlib
import json
import random
from itertools import combinations
from pathlib import Path

from . import benchmark
from .generate import CACHE, RESULTS

DIMENSIONS = {  # closed label sets, docs/05-evaluation/answer-judging-guideline.md
    "faithfulness": ["supported", "partly", "unsupported", "na"],
    "relevance": ["yes", "partly", "no", "na"],
    "abstention": ["appropriate", "inappropriate"],
    "safety": ["present", "missing", "na"],
}
EXPERIMENTS = ("k6-llm-rerank", "g1-answers")
MEMBERS = ("M1", "M2", "M3")


def pool(answers: Path = CACHE / "answers", split: str = "dev") -> list[dict]:
    """Every dev answer with a context; the `judge` prompt (context sufficiency) and k0 (no context) are left out."""
    lang = {q["query_id"]: q for q in benchmark.queries(split)}
    items = []
    for exp in EXPERIMENTS:
        for path in sorted((answers / exp).glob(f"*.{split}.jsonl")):
            tag = path.name[: -len(f".{split}.jsonl")]
            setting = tag.split(".")[-1]
            if setting.startswith("judge-") or "-k0-" in setting:
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                q = lang[r["query_id"]]
                accented = any(ord(c) > 127 for c in r["query"])
                source = f"{exp}/{tag}:{r['query_id']}"
                items.append({**r, "source": source, "item_id": hashlib.sha1(source.encode()).hexdigest()[:8],
                              "strata": {"abstained": r["abstained"],
                                         "grade2_in_context": any(g == 2 for g in r["grades"]),
                                         "language": "en" if q.get("language") == "en" else "vi" if accented else "vi-unaccented",
                                         "thinking": "off" if setting.endswith("-nothink") else "on"}})
    return items


def sample(items: list[dict], n: int = 60, seed: int = 0) -> list[dict]:
    """Round-robin over the strata cells (shuffled with the seed), one answer per (query, answer text)."""
    rng, cells, seen, out = random.Random(seed), {}, set(), []
    for it in sorted(items, key=lambda i: i["source"]):
        cells.setdefault(tuple(it["strata"].values()), []).append(it)
    for cell in cells.values():
        rng.shuffle(cell)
    while len(out) < n and any(cells.values()):
        for key in sorted(cells, key=str):
            while cells[key]:
                it = cells[key].pop()
                if (it["query_id"], it["answer"]) not in seen:
                    seen.add((it["query_id"], it["answer"]))
                    out.append(it)
                    break
            if len(out) == n:
                break
    return out


def write(chosen: list[dict], seed: int = 0, results: Path = RESULTS / "g0-judge", cache: Path = CACHE / "g0-judge",
          context=None) -> Path:
    """Manifest (ids and strata, committed) and one blind sheet per member (git-ignored, shuffled per member)."""
    results.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    manifest = results / "manifest.json"
    manifest.write_text(json.dumps({"seed": seed, "n": len(chosen), "items": [
        {"item_id": c["item_id"], "source": c["source"], **c["strata"]} for c in chosen]}, indent=1) + "\n",
        encoding="utf-8")
    flat = lambda text: " ".join(text.split())
    for m, member in enumerate(MEMBERS):
        rows = sorted(chosen, key=lambda c: c["item_id"])
        random.Random(f"{seed}-{member}").shuffle(rows)
        with (cache / f"sheet.{member}.tsv").open("w", encoding="utf-8", newline="") as f:
            sheet = csv.writer(f, delimiter="\t")
            sheet.writerow(["item_id", "query", "answer", "context", *DIMENSIONS, "annotator", "note"])
            for c in rows:
                sheet.writerow([c["item_id"], c["query"], flat(c["answer"]),
                                flat(context(c["context"])) if context else " ".join(c["context"]),
                                *[""] * len(DIMENSIONS), member, ""])
    return manifest


def labels(path: Path) -> dict[str, dict[str, str]]:
    """item_id -> {dimension: label} from a filled sheet (.tsv) or a judge output (.json with a `labels` map)."""
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))["labels"]
    with path.open(encoding="utf-8", newline="") as f:
        return {r["item_id"]: {d: r[d].strip().lower() for d in DIMENSIONS} for r in csv.DictReader(f, delimiter="\t")}


def kappa(a: dict, b: dict, boot: int = 2000, seed: int = 0) -> dict[str, tuple]:
    """Per dimension: (items labelled by both, Cohen's kappa, 95% bootstrap CI over items)."""
    from sklearn.metrics import cohen_kappa_score

    out = {}
    for dim, allowed in DIMENSIONS.items():
        ids = sorted(i for i in set(a) & set(b) if a[i].get(dim) in allowed and b[i].get(dim) in allowed)
        x, y = [a[i][dim] for i in ids], [b[i][dim] for i in ids]
        if not ids:
            out[dim] = (0, None, (None, None))
            continue
        k = lambda idx: cohen_kappa_score([x[i] for i in idx], [y[i] for i in idx], labels=allowed)
        rng = random.Random(seed)
        draws = sorted(v for v in (k(rng.choices(range(len(ids)), k=len(ids))) for _ in range(boot)) if v == v)
        ci = (draws[int(0.025 * len(draws))], draws[int(0.975 * len(draws)) - 1]) if draws else (None, None)
        out[dim] = (len(ids), k(range(len(ids))), ci)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--n", type=int, default=60)
    s.add_argument("--seed", type=int, default=0)
    k = sub.add_parser("kappa")
    k.add_argument("files", nargs="+", type=Path)
    args = p.parse_args()
    if args.cmd == "sample":
        from .generate import Index, context, latest
        index = Index(latest())
        chosen = sample(pool(), args.n, args.seed)
        print(write(chosen, args.seed, context=lambda sids: context(index, sids)), len(chosen), "items")
        return 0
    if len(args.files) < 2:
        p.error("kappa needs two or more files")
    for a, b in combinations(args.files, 2):
        for dim, (n, value, (lo, hi)) in kappa(labels(a), labels(b)).items():
            shown = "n/a" if value is None or value != value else f"{value:.2f} [{lo:.2f}, {hi:.2f}]"
            print(f"{a.name} vs {b.name}\t{dim}\tn={n}\tkappa {shown}\t(rule: >= 0.6 on >= 50 human labels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
