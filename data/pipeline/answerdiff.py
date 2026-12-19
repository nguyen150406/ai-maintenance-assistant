"""Counts over answer files of `pipeline generate`, without judging the answers.

noise: several runs of one setting on the same contexts (a cached run and live reruns): which queries abstain in how
many runs, and how far the answers of two runs are apart. contexts (G2): the context variants of one experiment
against their baseline: tokens, contexts and answers that differ, abstentions against the spread of the reruns, and
what the new calls cost.

A source is always named, never "whatever is in the folder": `<experiment>/<tag>` stands for the answers in
eval/cache/answers/<experiment>/<tag>.<split>.jsonl and the record eval/results/<experiment>/<tag>.gen.<split>.json.
"""
from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

from . import benchmark
from .analysis import run_of
from .common import INDEXES, read_jsonl
from .evaluate import RESULTS
from .generate import build, context, messages, percentile
from .llm import claude_body
from .models import CACHE, sha
from .passages import select
from .search import Index

PRICE = {"claude-haiku-5-5": (0.10, 0.50)}  # USD per million tokens in, out
LIMIT = context.__defaults__[0]  # characters of a full section that the context keeps


def load(source: str, split: str, answers: Path = CACHE / "answers") -> dict[str, dict]:
    return {r["query_id"]: r for r in read_jsonl(answers / f"{source}.{split}.jsonl")}


def record(source: str, split: str, results: Path = RESULTS) -> dict:
    return json.loads((results / f"{source}.gen.{split}.json").read_text(encoding="utf-8"))


def jaccard(a: str, b: str) -> float:
    """Overlap of the word sets of two answers (lower-cased, split on white space)."""
    x, y = set(a.lower().split()), set(b.lower().split())
    return len(x & y) / len(x | y) if x | y else 1.0


def spread(runs: list[dict[str, dict]]) -> dict[str, int]:
    """In how many of the runs each query abstained."""
    return {q: sum(run[q]["abstained"] for run in runs) for q in runs[0]}


def ids(queries) -> str:
    return ", ".join(sorted(q.rsplit("-", 1)[-1] for q in queries)) or "none"


def usd(model: str, tokens_in: int, tokens_out: int) -> float:
    return (tokens_in * PRICE[model][0] + tokens_out * PRICE[model][1]) / 1e6


def same_contexts(runs: list[dict[str, dict]]) -> None:
    if any(run.keys() != runs[0].keys() or any(run[q]["context"] != runs[0][q]["context"] for q in run)
           for run in runs):
        raise SystemExit("the runs do not share their queries and contexts: they are not runs of one setting")


def matched(index: Index, sids: list[str], query: str) -> list[tuple[tuple, str]]:
    """Per section: (positions kept, chunks in the section) of the `chunks` context, and the matched chunk's text."""
    source = select(index, sids, query, "chunks")[1]
    return [(source.sections[s]["kept"], source.sections[s]["text"]) for s in sids]


def noise(experiment: str, sources: list[str], split: str = "dev", results: Path = RESULTS,
          answers: Path = CACHE / "answers") -> Path:
    runs, recs = [load(s, split, answers) for s in sources], [record(s, split, results) for s in sources]
    same_contexts(runs)
    count, n = spread(runs), len(runs)
    abstained = [{q for q in run if run[q]["abstained"]} for run in runs]
    grade2 = {q for q, r in runs[0].items() if 2 in r["grades"]}
    lines = [f"# {experiment}: {n} runs of one setting on the same contexts ({split})", "",
             (f"{len(count)} queries, {len(grade2)} of them with a grade-2 section in the context. Setting: "
             f"`{recs[0]['system']}`, {recs[0]['model']}, prompt `{recs[0]['prompt']}`, k {recs[0]['k']}, effort "
             f"{recs[0]['effort']}, thinking {recs[0]['thinking']}."), "",
             "| Run | Source | Calls | Abstained | On | Of them with a grade-2 section | In this run only |",
             "|---|---|---|---|---|---|---|"]
    for i, (source, rec, a) in enumerate(zip(sources, recs, abstained), 1):
        lines.append(f"| {i} | `{source}` | {'live' if rec['live'] else 'cache'} | {len(a)} | {ids(a)} | "
                     f"{ids(a & grade2)} | {ids(q for q in a if count[q] == 1)} |")
    some = {q for q in count if 0 < count[q] < n}
    lines += ["", (f"Abstained in all {n} runs: {ids(q for q in count if count[q] == n)}. In none: "
              f"{sum(c == 0 for c in count.values())} queries. In some: {len(some)} queries ({ids(some)}), "
              f"{len(some & grade2)} of them with a grade-2 section in the context ({ids(some & grade2)})."), "",
              "| Query | Abstained in | Runs | Grades of the context |", "|---|---|---|---|"]
    for q in sorted(q for q in count if count[q]):
        lines.append(f"| {q} | {count[q]} of {n} | {' '.join(str(i) for i, a in enumerate(abstained, 1) if q in a)} "
                     f"| {' '.join(map(str, runs[0][q]['grades']))} |")
    lines += ["", "Answers of two runs: word-set Jaccard over all queries (`answerdiff.jaccard`).", "",
              "| Runs | Identical answers | Jaccard mean | Jaccard min | Abstention decisions that differ |",
              "|---|---|---|---|---|"]
    for (i, a), (j, b) in combinations(enumerate(runs, 1), 2):
        overlap = [jaccard(a[q]["answer"], b[q]["answer"]) for q in a]
        lines.append(f"| {i} and {j} | {sum(a[q]['answer'] == b[q]['answer'] for q in a)} | "
                     f"{sum(overlap) / len(overlap):.2f} | {min(overlap):.2f} | "
                     f"{len(abstained[i - 1] ^ abstained[j - 1])} |")
    live = [r for r in recs if r["live"]]
    tin, tout = (sum(r["tokens"][key] for r in live) for key in ("prompt_tokens", "completion_tokens"))
    lines += ["", (f"Live runs: {sum(r['queries'] for r in live)} calls, {tin:,} tokens in, {tout:,} out, "
              f"{usd(recs[0]['model'], tin, tout):.3f} USD (from the records; a live call is not in `usage.jsonl`).")]
    path = results / experiment / f"noise-{split}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(path.read_text(encoding="utf-8"))
    return path


def contexts(experiment: str, tags: list[str], reruns: list[str], split: str = "dev", results: Path = RESULTS,
             answers: Path = CACHE / "answers", root: Path = benchmark.BENCH, llm_cache: Path = CACHE / "llm") -> Path:
    """tags[0] is the baseline; reruns are sources of the baseline setting, the first of them the cached run."""
    rows = [load(f"{experiment}/{t}", split, answers) for t in tags]
    recs = [record(f"{experiment}/{t}", split, results) for t in tags]
    again = [load(s, split, answers) for s in reruns]
    same_contexts([rows[0], *again])
    base, rec0, count, n = rows[0], recs[0], spread(again), len(again)
    index = Index(INDEXES / rec0["index_version"])
    run = run_of(results / experiment, rec0["system"], split)
    qs = benchmark.queries(split, root)
    top = {q["query_id"]: [s for s, _ in run.get(q["query_id"], [])[:rec0["k"]]] for q in qs}

    def request(rec: dict, q: dict) -> tuple[str, str]:
        """The context and the cache key of one call, as generate and LLM.chat build them."""
        block = build(index, top[q["query_id"]], q["text"], rec["context"], rec["order"])[1]
        body = claude_body(rec["model"], messages(rec["prompt"], q["text"], block), rec["effort"],
                           {"max_tokens": rec["max_tokens"]}, None if rec["thinking"] == "adaptive" else rec["thinking"])
        key = sha(json.dumps(body, sort_keys=True, ensure_ascii=False))
        if not (llm_cache / key[:2] / f"{key}.json").exists():
            raise SystemExit(f"no cached call for {q['query_id']} of {rec['context']}/{rec['order']}: the key drifted")
        return block, key

    sent = [{q["query_id"]: request(rec, q) for q in qs} for rec in recs]
    tokens0 = sum(r["prompt_tokens"] for r in base.values())
    lines = [f"# {experiment}: context variants against the baseline ({split})", "",
             (f"{len(base)} queries, `{rec0['system']}`, {rec0['model']}, prompt `{rec0['prompt']}`, k {rec0['k']}, "
             f"effort {rec0['effort']}, thinking {rec0['thinking']}. One run per setting, through the cache: a "
             f"query whose context equals the baseline's replays the baseline's answer. The baseline answers equal "
             f"those of `{reruns[0]}` for {sum(base[q]['answer'] == again[0][q]['answer'] for q in base)} of "
             f"{len(base)} queries."), "",
             ("| Context | Order | Prompt tokens mean | p95 | Input vs baseline | Abstains on | Contexts that differ | "
             "Answers that differ | Same queries | Jaccard of those, mean (min) | Answer chars mean | "
             "Grade-2 sections that lost chunks |"), "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for rec, r, s in zip(recs, rows, sent):
        tokens = [x["prompt_tokens"] for x in r.values()]
        other = {q for q in r if s[q][0] != sent[0][q][0]}
        changed = {q for q in r if r[q]["answer"] != base[q]["answer"]}
        overlap = [jaccard(r[q]["answer"], base[q]["answer"]) for q in changed]
        cut = sum(g == 2 and bool(kept) and len(kept[0]) < kept[1]
                  for x in r.values() for g, kept in zip(x["grades"], x["kept"]))
        lines.append(
            f"| {rec['context']} | {rec['order']} | {sum(tokens) / len(tokens):,.0f} | {percentile(tokens, 95):,} | "
            f"{(sum(tokens) / tokens0 - 1) * 100:+.1f}% | {ids(q for q in r if r[q]['abstained'])} | {len(other)} | "
            f"{len(changed)} | {'yes' if other == changed else 'no'} | "
            + (f"{sum(overlap) / len(overlap):.2f} ({min(overlap):.2f})" if overlap else "–")
            + f" | {sum(len(x['answer']) for x in r.values()) / len(r):,.0f} | {cut} |")

    lines += ["", "Queries whose context differs from the baseline's (the rows of a sheet that are not a replay):", ""]
    lines += [f"- {rec['context']}, {rec['order']}: {ids(q for q in s if s[q][0] != sent[0][q][0])}"
              for rec, s in zip(recs[1:], sent[1:])]
    lines += ["", (f"Abstentions against the {n} runs of the baseline setting ({', '.join(f'`{s}`' for s in reruns)}): "
              f"they abstain on {ids(q for q in count if count[q])}, in all {n} runs on "
              f"{ids(q for q in count if count[q] == n)}."), "",
              (f"| Context | Order | Abstains on (runs of the baseline that abstain, of {n}) | In no baseline run | "
              f"Answers although all {n} baseline runs abstain |"), "|---|---|---|---|---|"]
    for rec, r in zip(recs[1:], rows[1:]):
        a = sorted(q for q in r if r[q]["abstained"])
        lines.append(f"| {rec['context']} | {rec['order']} | "
                     f"{', '.join(f'{ids([q])} ({count[q]})' for q in a) or 'none'} | "
                     f"{ids(q for q in a if count[q] == 0)} | {ids(q for q in r if count[q] == n and q not in a)} |")

    slots = []
    for q in qs:
        sids = top[q["query_id"]]
        slots += [(q, sid, grade, kept, text) for sid, grade, (kept, text)
                  in zip(sids, base[q["query_id"]]["grades"], matched(index, sids, q["text"]))]
    long = [s for s in slots if len(index.sections[s[1]]["text"]) > LIMIT]
    lines += ["", (f"{sum(kept[1] > 1 for _, _, _, kept, _ in slots)} of the {len(slots)} context slots are sections "
              f"with more than one chunk. {len(long)} are longer than {LIMIT:,} characters, which is where the "
              f"baseline cuts a section; the chunk modes do not cut. In those {len(long)}, where the matched chunk "
              f"(best BM25 chunk of the section) starts:"), "",
              "| Query | Section | Grade | Matched chunk | Starts at character | Baseline shows of it |",
              "|---|---|---|---|---|---|"]
    for q, sid, grade, kept, text in long:
        start = index.sections[sid]["text"].find(text[:80])  # -1: the chunk is not a verbatim part of the section
        lines.append(f"| {ids([q['query_id']])} | `{sid}` | {grade} | {kept[0][0] + 1} of {kept[1]} | {start:,} | "
                     f"{min(len(text), max(0, LIMIT - start)):,} of {len(text):,} characters |")

    new = {key for s in sent[1:] for _, key in s.values()} - {key for _, key in sent[0].values()}
    used = [u for u in read_jsonl(llm_cache / "usage.jsonl") if u["key"] in new]
    tin, tout = (sum(u["usage"][key] for u in used) for key in ("prompt_tokens", "completion_tokens"))
    lines += ["", (f"Cost of the variants, from `usage.jsonl` by the cache keys of their {len(new)} requests that the "
              f"baseline did not make: {len(used)} calls, {tin:,} tokens in, {tout:,} out, "
              f"{usd(rec0['model'], tin, tout):.3f} USD.")]
    path = results / experiment / f"contexts-{split}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(path.read_text(encoding="utf-8"))
    return path
