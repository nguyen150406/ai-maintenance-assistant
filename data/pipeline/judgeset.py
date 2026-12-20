"""G0 (AMA-150): the judge-set, the members' blind sheets, the LLM judge and the kappa between two labellings.

    python -m pipeline.judgeset sample             # manifest -> eval/results/g0-judge (reproduces it when it exists)
    python -m pipeline.judgeset sheets             # template -> eval/results/g0-judge, member sheets -> eval/cache
    python -m pipeline.judgeset judge --model claude-haiku-5-5 --max-usd 0.05
    python -m pipeline.judgeset kappa A B [C ...]  # filled sheets (.tsv) and/or judge outputs (.json), every pair
    python -m pipeline.judgeset spend              # what the judge calls really cost (eval/cache/llm/usage.jsonl)

Nothing here judges an answer: sampling reads only the abstention marker, the qrels grades of the context, the
query language and the thinking setting of the run. Sheets repeat KB text, so they stay in eval/cache (git-ignored);
the manifest holds ids only. The manifest is the reference: sheets and judge read it, only `sample` writes it.
"""
import argparse
import csv
import functools
import hashlib
import json
import math
import random
from collections import Counter
from itertools import combinations
from pathlib import Path

from . import benchmark
from .common import INDEXES
from .evaluate import read_qrels
from .generate import CACHE, RESULTS, context
from .search import Index

DIMENSIONS = {  # closed label sets, docs/05-evaluation/answer-judging-guideline.md
    "faithfulness": ["supported", "partly", "unsupported", "na"],
    "relevance": ["yes", "partly", "no", "na"],
    "abstention": ["appropriate", "inappropriate"],
    "safety": ["present", "missing", "na"],
}
MEMBERS = ("M1", "M2", "M3")
SPLIT = "dev"  # the judge-set is built from the dev split only
FOLDER = RESULTS / "g0-judge"
# The pool, as <experiment>/<tag>: the answer runs with a context that exist at 51d7394. Left out: the `judge-*`
# runs (they answer another question, is the context sufficient) and `vi-k0` (no context to be faithful to).
# The shared eval/cache/answers gets new files all the time, so the pool is this list, never "what is there".
SOURCES = (
    "g1-answers/k3-minilm-n50-bigram.claude-haiku-5-5.en-k3-low",
    "g1-answers/k3-minilm-n50-bigram.claude-haiku-5-5.en-k5-low",
    "g1-answers/k3-minilm-n50-bigram.claude-haiku-5-5.en-k8-low",
    "g1-answers/k3-minilm-n50-bigram.claude-haiku-5-5.vi-k3-low",
    "g1-answers/k3-minilm-n50-bigram.claude-haiku-5-5.vi-k5-low",
    "g1-answers/k3-minilm-n50-bigram.claude-haiku-5-5.vi-k8-low",
    "g1-answers/oracle-qrels.claude-haiku-5-5.vi-k5-low",
    "g1-answers/oracle-qrels.claude-haiku-5-5.vi-k5-low-nothink",
    "g1-answers/oracle-qrels.claude-haiku-5-5.vi-partial-k5-low",
    "g1-answers/oracle-qrels.claude-haiku-5-5.vi-partial-k5-low-nothink",
    "k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low",
    "k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink",
    "k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-partial-k5-low",
    "k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-partial-k5-low-nothink",
)


def sha(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:8]


def pool(answers: Path = CACHE / "answers", results: Path = RESULTS) -> list[dict]:
    """Every answer of SOURCES. Thinking and the index version come from the committed record of the run."""
    language = {q["query_id"]: q.get("language") for q in benchmark.queries(SPLIT)}
    items = []
    for source in SOURCES:
        experiment, tag = source.split("/")
        record = json.loads((results / experiment / f"{tag}.gen.{SPLIT}.json").read_text(encoding="utf-8"))
        thinking = "off" if record.get("thinking") == "disabled" else "on"  # records without the field: adaptive
        for line in (answers / experiment / f"{tag}.{SPLIT}.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            accented = any(ord(c) > 127 for c in r["query"])
            name = f"{source}:{r['query_id']}"
            shown = json.dumps([r["answer"], r["context"], r["grades"]], ensure_ascii=False)  # what a label hangs on
            items.append({**r, "source": name, "item_id": sha(name), "content_sha": sha(shown),
                          "index_version": record["index_version"],
                          "strata": {"abstained": r["abstained"],
                                     "grade2_in_context": any(g == 2 for g in r["grades"]),
                                     "language": "en" if language[r["query_id"]] == "en"
                                     else "vi" if accented else "vi-unaccented",
                                     "thinking": thinking}})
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


def strata(items: list[dict]) -> dict[str, Counter]:
    return {name: Counter(str(i["strata"][name]) for i in items) for name in items[0]["strata"]} if items else {}


def manifest(chosen: list[dict], seed: int) -> str:
    """The committed description of the judge-set: ids, sources, strata and a hash of what is shown, no text."""
    return json.dumps({"seed": seed, "n": len(chosen), "items": [
        {"item_id": c["item_id"], "source": c["source"], "content_sha": c["content_sha"], **c["strata"]}
        for c in chosen]}, indent=1) + "\n"


def resolve(path: Path = FOLDER / "manifest.json", items: list[dict] | None = None) -> list[dict]:
    """The items of the manifest, in its order. Stops when a cached answer, its context or the grades of the
    context are no longer the ones that were sampled: a label must stay attached to what it was given for."""
    by_source = {i["source"]: i for i in (pool() if items is None else items)}
    chosen = []
    for m in json.loads(path.read_text(encoding="utf-8"))["items"]:
        item = by_source[m["source"]]
        if item["content_sha"] != m["content_sha"]:
            raise SystemExit(f"{m['source']}: answer, context or grades are not the ones in the manifest "
                             "(answer file rewritten?)")
        chosen.append(item)
    return chosen


@functools.cache
def index(version: str) -> Index:
    return Index(INDEXES / version)


def passages(c: dict) -> str:
    """The numbered passages the answer was written from, read from the index version of its run."""
    return context(index(c["index_version"]), c["context"])


def grades(c: dict) -> str:
    return " ".join("?" if g is None else str(g) for g in c["grades"])


def sheets(chosen: list[dict], seed: int, results: Path = FOLDER, cache: Path = CACHE / "g0-judge",
           text=passages) -> list[Path]:
    """The committed template (ids and empty label columns) and one blind sheet per member, each in its own order.
    A member sheet that already holds a label is never overwritten."""
    results.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    rows = sorted(chosen, key=lambda c: c["item_id"])
    with (results / "sheet.template.tsv").open("w", encoding="utf-8", newline="") as f:
        template = csv.writer(f, delimiter="\t", lineterminator="\n")  # .gitattributes: eol=lf
        template.writerow(["item_id", *DIMENSIONS, "annotator", "note"])
        template.writerows([c["item_id"], *[""] * len(DIMENSIONS), "", ""] for c in rows)
    flat = lambda value: " ".join(value.split())
    written = []
    for member in MEMBERS:
        path = cache / f"sheet.{member}.tsv"
        if path.exists() and any(any(row.values()) for row in labels(path).values()):
            print(f"{path}: kept, it holds labels")
            continue
        order = list(rows)
        random.Random(f"{seed}-{member}").shuffle(order)
        with path.open("w", encoding="utf-8", newline="") as f:
            sheet = csv.writer(f, delimiter="\t")
            sheet.writerow(["item_id", "query", "answer", "context_grades", "context", *DIMENSIONS, "annotator", "note"])
            for c in order:
                sheet.writerow([c["item_id"], c["query"], flat(c["answer"]), grades(c), flat(text(c)),
                                *[""] * len(DIMENSIONS), member, ""])
        written.append(path)
    return written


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
# ponytail: the cost guard counts characters, not tokens. Both constants are what the Haiku pass on the 60 items
# measured (`judge` prints them: prompt characters per prompt token, completion tokens per item, thinking included);
# another model can count or write differently. Use messages.count_tokens when a budget is close to the estimate.
CHARS_PER_TOKEN, OUTPUT_TOKENS = 2.08, 411


def usd(model: str, prompt_tokens: float, completion_tokens: float) -> float:
    return (prompt_tokens * PRICES[model][0] + completion_tokens * PRICES[model][1]) / 1e6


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


def judge(chosen: list[dict], model: str, max_usd: float, llm=None, text=passages) -> dict:
    """Label the items with one model; refuses to start when the estimated cost is above `max_usd`."""
    from .llm import LLM

    prompts = [f"Question: {c['query']}\n\nPassage grades: {grades(c)}\n\nPassages:\n{text(c)}"
               f"\n\nAnswer to label:\n{c['answer']}" for c in chosen]
    chars = sum(len(JUDGE) + len(p) for p in prompts)
    estimate = usd(model, chars / CHARS_PER_TOKEN, len(prompts) * OUTPUT_TOKENS)
    print(f"{model}: {len(prompts)} items, estimated {estimate:.3f} USD if no call is cached (limit {max_usd})")
    if estimate > max_usd:
        raise SystemExit(f"{model} not run: the estimate is above the limit")
    llm = llm or LLM(model, effort="low")
    out, bad, live, tokens = {}, [], 0, {"prompt_tokens": 0, "completion_tokens": 0}
    for c, prompt in zip(chosen, prompts):
        reply = llm.chat([{"role": "system", "content": JUDGE}, {"role": "user", "content": prompt}], max_tokens=2048)
        live += not reply.get("cached")
        for key in tokens:
            tokens[key] += reply["usage"].get(key, 0)
        got = parse(reply["content"])
        if got:
            out[c["item_id"]] = got
        else:
            bad.append(c["item_id"])  # no label: kappa counts only the items both sides labelled
    print(f"{len(out)} labelled, {len(bad)} invalid, {live} calls made now, {len(prompts) - live} read from the cache")
    print(f"measured: {chars / max(tokens['prompt_tokens'], 1):.2f} characters per prompt token, "
          f"{tokens['completion_tokens'] / max(len(prompts), 1):.0f} completion tokens per item")
    # tokens and usd: one full pass over the items, whether a call was made now or read from the cache
    return {"model": model, "effort": "low", "prompt_sha": sha(JUDGE), "n": len(chosen), "invalid": bad,
            "tokens": tokens, "usd": round(usd(model, **tokens), 4), "labels": out}


def spend(cache: Path = CACHE / "llm") -> dict[str, dict]:
    """What the judge calls really cost, per model: the cached requests that carry a G0 judge prompt (any wording,
    the first line never changed), matched by key to usage.jsonl, which has one line per call made."""
    keys = {path.stem for path in cache.glob("??/*.json")
            if str(json.loads(path.read_text(encoding="utf-8")).get("request", {}).get("system", ""))
            .startswith(JUDGE.splitlines()[0])}
    out = {}
    for line in (cache / "usage.jsonl").read_text(encoding="utf-8").splitlines():
        u = json.loads(line)
        if u["key"] in keys:
            m = out.setdefault(u["model"], {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0})
            m["calls"] += 1
            for key in ("prompt_tokens", "completion_tokens"):
                m[key] += u["usage"].get(key, 0)
    for model, m in out.items():
        m["usd"] = round(usd(model, m["prompt_tokens"], m["completion_tokens"]), 4) if model in PRICES else None
    return out


def labels(path: Path) -> dict[str, dict[str, str]]:
    """item_id -> {dimension: label} from a filled sheet (.tsv) or a judge output (.json with a `labels` map)."""
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))["labels"]
    with path.open(encoding="utf-8-sig", newline="") as f:  # -sig: a spreadsheet may save the file with a BOM
        return {r["item_id"]: {d: (r[d] or "").strip().lower() for d in DIMENSIONS}
                for r in csv.DictReader(f, delimiter="\t")}


def misspelt(lab: dict) -> list[tuple]:
    """(item, dimension, label) for every label outside its closed set: kappa leaves these items out."""
    return [(i, d, row[d]) for i, row in sorted(lab.items()) for d, allowed in DIMENSIONS.items()
            if row.get(d) and row[d] not in allowed]


def kappa(a: dict, b: dict, groups: dict | None = None, boot: int = 2000, seed: int = 0) -> dict[str, tuple]:
    """Per dimension: (items labelled by both, Cohen's kappa, 95% bootstrap CI). The bootstrap resamples `groups`
    (item -> query: several answers of the judge-set share a query), and items where no group is given."""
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
        clusters = {}
        for n, i in enumerate(ids):
            clusters.setdefault((groups or {}).get(i, i), []).append(n)
        keys, rng = sorted(clusters), random.Random(seed)
        draws = sorted(v for v in (k([n for g in rng.choices(keys, k=len(keys)) for n in clusters[g]])
                                   for _ in range(boot))
                       if not math.isnan(v))  # a resample with one label on both sides has no kappa
        ci = (draws[int(0.025 * len(draws))], draws[int(0.975 * len(draws)) - 1]) if draws else (None, None)
        out[dim] = (len(ids), k(range(len(ids))), ci)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample", help="write the manifest, or check that the pinned sources still give it")
    s.add_argument("--n", type=int, default=60)
    s.add_argument("--seed", type=int, default=0)
    sub.add_parser("sheets", help="write the template and the member sheets of the manifest")
    j = sub.add_parser("judge", help="label the manifest with one model")
    j.add_argument("--model", default="claude-haiku-5-5", choices=sorted(PRICES))
    j.add_argument("--max-usd", type=float, required=True)
    j.add_argument("--limit", type=int, help="first items only, printed and not saved (smoke test)")
    k = sub.add_parser("kappa", help="Cohen's kappa per dimension for every pair of files")
    k.add_argument("files", nargs="+", type=Path)
    sub.add_parser("spend", help="tokens and USD of the judge calls made so far")
    args = p.parse_args()
    path = FOLDER / "manifest.json"
    if args.cmd == "sample":
        items = pool()
        chosen = sample(items, args.n, args.seed)
        for label, group in (("pool", items), ("judge-set", chosen)):
            print(f"{label}: {len(group)} answers on {len({i['query_id'] for i in group})} queries | " + " | ".join(
                f"{name} " + ", ".join(f"{value} {n}" for value, n in sorted(counts.items()))
                for name, counts in strata(group).items()))
        qrels = read_qrels(benchmark.BENCH / "qrels" / f"{SPLIT}.qrels")
        stored = [(c["query_id"], sid, grade) for c in items for sid, grade in zip(c["context"], c["grades"])]
        print(f"pool: {sum(qrels.get(q, {}).get(sid) != grade for q, sid, grade in stored)} of the {len(stored)} "
              "passage grades stored with the answers differ from the committed qrels")
        refused = [c for c in chosen if c["abstained"]]
        print(f"judge-set: {sum(bool(c['cited']) for c in refused)} of the {len(refused)} refusals cite a passage "
              f"after the marker; answers with the marker away from the first line: "
              f"{sum('[NO_ANSWER]' in c['answer'] for c in chosen) - len(refused)}")
        text = manifest(chosen, args.seed)
        if not path.exists():
            FOLDER.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"{path}: written, {len(chosen)} items")
        elif path.read_text(encoding="utf-8") == text:
            print(f"{path}: reproduced, {len(chosen)} items")
        else:
            raise SystemExit(f"{path} is not what the sources give now. Labels hang on it: find out what changed "
                             "before deleting it to sample again.")
    elif args.cmd == "sheets":
        seed = json.loads(path.read_text(encoding="utf-8"))["seed"]
        for written in sheets(resolve(path), seed):
            print(written)
    elif args.cmd == "judge":
        record = judge(resolve(path)[: args.limit], args.model, args.max_usd)
        if args.limit:
            print(json.dumps(record["labels"], ensure_ascii=False, indent=1))
        else:
            out = FOLDER / f"judge.{args.model}.json"
            out.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            print(out, record["tokens"], f"{record['usd']} USD for one full pass")
    elif args.cmd == "spend":
        for model, m in sorted(spend().items()):
            print(f"{model}: {m['calls']} calls made, {m['prompt_tokens']:,} tokens in, "
                  f"{m['completion_tokens']:,} out, {m['usd']} USD")
    else:
        if len(args.files) < 2:
            p.error("kappa needs two or more files")
        read = {f: labels(f) for f in args.files}
        queries = ({m["item_id"]: m["source"].split(":")[1] for m in json.loads(path.read_text(encoding="utf-8"))["items"]}
                   if path.exists() else {})
        for f, lab in read.items():
            for item, dim, label in misspelt(lab):
                print(f"{f.name}: {item} {dim} = {label!r} is not a label of the guideline, left out of that dimension")
        for a, b in combinations(args.files, 2):
            for dim, (n, value, (lo, hi)) in kappa(read[a], read[b], queries).items():
                shown = "n/a" if value is None or math.isnan(value) else f"{value:.2f} [{lo:.2f}, {hi:.2f}]"
                print(f"{a.name} vs {b.name}\t{dim}\tn={n}\tkappa {shown}\t(rule: >= 0.6 on >= 50 human labels)")
        print("95% CI: bootstrap over the queries of the manifest (items that are not in it count as their own query)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
