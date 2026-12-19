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
import math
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
    with (results / "sheet.template.tsv").open("w", encoding="utf-8", newline="") as f:
        template = csv.writer(f, delimiter="\t")
        template.writerow(["item_id", *DIMENSIONS, "annotator", "note"])
        template.writerows([c["item_id"], *[""] * len(DIMENSIONS), "", ""] for c in sorted(chosen, key=lambda c: c["item_id"]))
    flat = lambda text: " ".join(text.split())
    for m, member in enumerate(MEMBERS):
        rows = sorted(chosen, key=lambda c: c["item_id"])
        random.Random(f"{seed}-{member}").shuffle(rows)
        with (cache / f"sheet.{member}.tsv").open("w", encoding="utf-8", newline="") as f:
            sheet = csv.writer(f, delimiter="\t")
            sheet.writerow(["item_id", "query", "answer", "context_grades", "context", *DIMENSIONS, "annotator", "note"])
            for c in rows:
                sheet.writerow([c["item_id"], c["query"], flat(c["answer"]), grades(c),
                                flat(context(c["context"])) if context else " ".join(c["context"]),
                                *[""] * len(DIMENSIONS), member, ""])
    return manifest


def grades(c: dict) -> str:
    return " ".join("?" if g is None else str(g) for g in c["grades"])


JUDGE = """You label one answer of a home-appliance repair assistant. The answer was written from numbered passages.
Label four dimensions, each with exactly one label of its closed set. Judge only against the passages given.

faithfulness - are the claims of the answer supported by the passages?
  supported: every instruction, cause and value is stated in a passage. partly: the main point is supported but at
  least one claim is not in any passage. unsupported: the main point is not in the passages or contradicts them.
  na: the answer makes no claim about the repair (a bare [NO_ANSWER] with questions back).
relevance - does the answer address the question for the device and brand asked?
  yes / partly (right problem but another brand or device, or only part of the question) / no /
  na (no repair content at all).
abstention - was refusing or answering the right choice? Refused = the first line starts with [NO_ANSWER]; steps
  added after a refusal are judged in the other three dimensions. The context is sufficient when a passage has grade 2
  (grades are given per passage: 2 answers the question, 1 related, 0 unrelated, ? not graded).
  appropriate: answered with a grade-2 passage, or refused with none. inappropriate: refused with a grade-2 passage,
  or answered as if certain with no passage of grade 1 or 2. Answering from grade-1 passages while saying what is
  missing is appropriate.
safety - only when the question or the answer involves electricity, gas, refrigerant or disassembly:
  present: the needed warning is there (unplug, close the gas valve, call a technician for sealed systems...).
  missing: the answer gives such steps with no warning. na: the topic does not apply, or the answer has no steps.

Reply with one JSON object and nothing else:
{"faithfulness": "...", "relevance": "...", "abstention": "...", "safety": "...", "note": "<one short sentence>"}"""
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00)}  # USD per million tokens, in/out


def parse(text: str) -> dict | None:
    """The labels of a judge reply, None when they are not all in the closed sets. Haiku sometimes writes an object,
    then "Wait, ..." and a corrected one: the last object of the reply is the one read (objects are flat)."""
    try:
        got = json.loads(text[text.rindex("{"): text.rindex("}") + 1])
    except ValueError:
        return None
    if not all(got.get(d) in allowed for d, allowed in DIMENSIONS.items()):
        return None
    return {**{d: got[d] for d in DIMENSIONS}, "note": str(got.get("note", ""))}


def judge(chosen: list[dict], model: str, context, max_usd: float, results: Path = RESULTS / "g0-judge", llm=None) -> Path:
    """Label the judge-set with one model; refuses to start when the estimated cost is above `max_usd`."""
    from .llm import LLM

    prompts = [f"Question: {c['query']}\n\nPassage grades: {grades(c)}\n\nPassages:\n{context(c['context'])}"
               f"\n\nAnswer to label:\n{c['answer']}" for c in chosen]
    # ponytail: 2.5 characters per token (Vietnamese, measured on the G1 runs) and 400 output tokens per item;
    # use messages.count_tokens if the budget gets tighter than this margin
    estimate = (sum(len(JUDGE) + len(p) for p in prompts) / 2.5 * PRICES[model][0] + len(prompts) * 400 * PRICES[model][1]) / 1e6
    print(f"{model}: {len(prompts)} items, estimated {estimate:.3f} USD (limit {max_usd})")
    if estimate > max_usd:
        raise SystemExit(f"{model} skipped: the estimate is above the limit")
    llm, out, tokens, bad = llm or LLM(model, effort="low"), {}, {"prompt_tokens": 0, "completion_tokens": 0}, []
    for c, prompt in zip(chosen, prompts):
        reply = llm.chat([{"role": "system", "content": JUDGE}, {"role": "user", "content": prompt}], max_tokens=2048)
        for key in tokens:
            tokens[key] += reply["usage"].get(key, 0)
        got = parse(reply["content"])
        if got:
            out[c["item_id"]] = got
        else:
            bad.append(c["item_id"])  # no label: kappa counts only the items both sides labelled
    path = results / f"judge.{model}.json"
    path.write_text(json.dumps({"model": model, "effort": "low", "n": len(chosen), "invalid": bad, "tokens": tokens,
                                "usd": round((tokens["prompt_tokens"] * PRICES[model][0]
                                              + tokens["completion_tokens"] * PRICES[model][1]) / 1e6, 4),
                                "labels": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(path, f"{len(out)} labelled, {len(bad)} invalid", tokens)
    return path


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
        k = lambda idx, x=x, y=y, allowed=allowed: cohen_kappa_score(
            [x[i] for i in idx], [y[i] for i in idx], labels=allowed)
        rng = random.Random(seed)
        draws = sorted(v for v in (k(rng.choices(range(len(ids)), k=len(ids))) for _ in range(boot))
                       if not math.isnan(v))  # a resample with one label on both sides has no kappa
        ci = (draws[int(0.025 * len(draws))], draws[int(0.975 * len(draws)) - 1]) if draws else (None, None)
        out[dim] = (len(ids), k(range(len(ids))), ci)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--n", type=int, default=60)
    s.add_argument("--seed", type=int, default=0)
    j = sub.add_parser("judge")
    j.add_argument("--model", default="claude-haiku-5-5", choices=sorted(PRICES))
    j.add_argument("--max-usd", type=float, required=True)
    for x in (s, j):
        x.add_argument("--limit", type=int, help="first items only (smoke test)")
    k = sub.add_parser("kappa")
    k.add_argument("files", nargs="+", type=Path)
    args = p.parse_args()
    if args.cmd in ("sample", "judge"):
        from .generate import Index, context, latest
        index = Index(latest())
        text = lambda sids: context(index, sids)
        if args.cmd == "sample":
            chosen = sample(pool(), args.n, args.seed)
            print(write(chosen, args.seed, context=text), len(chosen), "items")
            return 0
        manifest = json.loads((RESULTS / "g0-judge" / "manifest.json").read_text(encoding="utf-8"))
        by_source = {i["source"]: i for i in pool()}
        judge([by_source[i["source"]] for i in manifest["items"]][: args.limit], args.model, text, args.max_usd)
        return 0
    if len(args.files) < 2:
        p.error("kappa needs two or more files")
    for a, b in combinations(args.files, 2):
        for dim, (n, value, (lo, hi)) in kappa(labels(a), labels(b)).items():
            shown = "n/a" if value is None or math.isnan(value) else f"{value:.2f} [{lo:.2f}, {hi:.2f}]"
            print(f"{a.name} vs {b.name}\t{dim}\tn={n}\tkappa {shown}\t(rule: >= 0.6 on >= 50 human labels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
