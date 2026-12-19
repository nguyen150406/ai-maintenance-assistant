"""A3 (AMA-159, AMA-160): CRAG-lite corrective retrieval.

Retrieve; when the top score of the first rerank stage (mMiniLM, the G5 signal) is under `threshold`, an LLM writes up
to three alternative queries from the query and the titles of the weak top results; the alternatives are searched like
`query.restore` and `query.translate` rewrites (their rankings join the RRF of the first ones) and the same rerank
stage scores the merged candidates against the query as typed. At most `rounds` times. Later stages (K6: the Haiku
reranker, which returns ranks, not scores) read the final candidates once. No answer is generated here.

System file: `crag: {threshold: 3.22, rounds: 1, model: claude-haiku-5-5, titles: 5}`; `.inf` always corrects,
`-.inf` never does (the baseline).

    report     per run: trigger rate, queries that gain and lose against a baseline, judged@10 and the unjudged pairs,
               LLM calls, tokens and cost; the real spend from the usage log of the LLM cache
    new_calls  how many LLM requests a run would send (those not in the cache), without sending any
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from . import benchmark
from .analysis import first_rank, read_scored_run
from .common import INDEXES
from .evaluate import RESULTS, System, load_system, read_qrels
from .llm import LLM, claude_body
from .models import CACHE, sha
from .search import Index, latest

USD_PER_MTOK = (0.10, 0.50)  # Claude Haiku 5.5, input and output, 2026-12
QUANTILES = (10, 30, 50, 70, 90)
VARIANTS = (None, "nodiac", "xl")

REWRITE_PROMPT = """A home user asked a repair assistant about a household appliance:
{query}

The search returned these sections, which look like a weak match:
{titles}

Write up to 3 alternative search queries for a knowledge base of manuals and repair guides in Vietnamese and English, one per line, no numbering, no explanation, no answer to the question:
1. the same question in the other language (Vietnamese <-> English)
2. the question in the vocabulary of appliance manuals: the symptom as a manual words it, brand and error code spelled out
3. a more general wording of the same problem"""


class Rewriter:
    def __init__(self, model: str = "claude-haiku-5-5", llm: LLM | None = None, **kw):
        self.llm = llm or LLM(model, effort="low", thinking="disabled", **kw)
        self.model = model

    def rewrite(self, query: str, titles: list[str]) -> list[str]:
        out = self.llm.chat([{"role": "user", "content": REWRITE_PROMPT.format(
            query=query, titles="\n".join(f"- {t}" for t in titles))}], max_tokens=300)["content"]
        lines = [line.strip(" -•\t").lstrip("0123456789.) ").strip() for line in out.splitlines()]
        return [line for line in lines if line][:3]


def tap(llm: LLM, calls: list[dict], what: str, dry: bool = False) -> None:
    """Log every request `llm` gets into `calls`: its cache key (the file name in eval/cache/llm and the key in its
    usage.jsonl), the tokens and the API time measured when the call was made. dry: a request that is not in the
    cache is logged as new and not sent."""
    chat = llm.chat

    def tapped(messages: list[dict], **params) -> dict:
        # ponytail: the key is rebuilt the way LLM.chat builds it for Claude models; return it from chat if that changes
        key = sha(json.dumps(claude_body(llm.model, messages, llm.effort, dict(params), llm.thinking),
                             sort_keys=True, ensure_ascii=False))
        if dry and not (llm.cache and (llm.cache / key[:2] / f"{key}.json").exists()):
            calls.append({"what": what, "key": key, "new": True})
            return {"content": "", "usage": {}, "cached": True}
        out = chat(messages, **params)
        calls.append({"what": what, "key": key, "prompt_tokens": out["usage"].get("prompt_tokens", 0),
                      "completion_tokens": out["usage"].get("completion_tokens", 0), "ms": out.get("latency_ms")})
        return out

    llm.chat = tapped


def corrective(run, rewrite, q: dict, threshold: float, rounds: int = 1) -> tuple[list[tuple], list[dict]]:
    """`run(q)` -> [(section_id, score)], reading `q["alternatives"]`; `rewrite(query, ranked)` -> alternative
    queries. Returns the last ranking and one log entry per corrective round (the score that triggered it, what was
    added). A round that brings no new wording ends the loop."""
    ranked, log = run(q), []
    for _ in range(rounds):
        if not ranked or ranked[0][1] >= threshold:
            break
        seen = {q["text"], *q.get("alternatives", ())}
        new = list(dict.fromkeys(a for a in rewrite(q["text"], ranked) if a not in seen))
        if not new:
            break
        log.append({"top_score": round(ranked[0][1], 4), "alternatives": new})
        q = {**q, "alternatives": [*q.get("alternatives", ()), *new]}
        ranked = run(q)
    return ranked, log


class CragSystem(System):
    def __init__(self, cfg: dict, *args, rewriter=None, dry: bool = False, **kw):
        super().__init__(cfg, *args, **kw)
        c = cfg["crag"]
        self.threshold, self.rounds, self.n_titles = float(c["threshold"]), int(c.get("rounds", 1)), c.get("titles", 5)
        self.rewriter = rewriter or Rewriter(c.get("model", "claude-haiku-5-5"),  # --latency: no cache, a live call
                                             **({} if kw.get("rerank_cache", True) else {"cache": None}))
        self.models[f"crag:{self.rewriter.model}"] = self.rewriter.model
        self.crag: dict = {"rounds": {}, "calls": []}  # query_id -> its corrective rounds; every LLM request
        for what, model in (("rewrite", self.rewriter), *self.stages):
            if isinstance(getattr(model, "llm", None), LLM):
                tap(model.llm, self.crag["calls"], what, dry)

    def titles(self, ranked: list[tuple]) -> list[str]:
        return [" > ".join(self.index.sections[s]["heading_path"]) for s, _ in ranked[: self.n_titles]]

    def run(self, q: dict) -> list[tuple[str, float]]:
        stages = self.stages
        self.stages = stages[:1]  # the trigger reads the first rerank stage: its score is the signal (G5)
        try:
            ranked, log = corrective(super().run, lambda text, r: self.rewriter.rewrite(text, self.titles(r)), q,
                                     self.threshold, self.rounds)
        finally:
            self.stages = stages
        if log:
            self.crag["rounds"][q["query_id"]] = log
        if len(stages) > 1:
            # ponytail: the later stages run on a second pass over the final candidates, so the first stage is
            # searched again (the reranker scores are memoised); pass the rankings through System.run if that costs
            ranked = super().run({**q, "alternatives": [a for e in log for a in e["alternatives"]]})
        return ranked


def usd(calls: list[dict]) -> float:
    return sum(c.get("prompt_tokens", 0) * USD_PER_MTOK[0] + c.get("completion_tokens", 0) * USD_PER_MTOK[1]
               for c in calls) / 1e6


def new_calls(system_paths: list[Path], split: str = "dev", variant: str | None = None, version: str | None = None,
              root: Path = benchmark.BENCH) -> dict[str, Counter]:
    """Dry run of each system: its LLM requests by stage, cached or new, and what the new ones would cost at the
    mean price of the cached ones of the same stage. A plain system is tapped as one that never corrects."""
    index = Index(INDEXES / version if version else latest())
    qs = benchmark.queries(split, root, variant)
    out = {}
    for path in system_paths:
        cfg = load_system(path)
        cfg.setdefault("crag", {"threshold": -math.inf})
        system = CragSystem(cfg, index, dry=True)
        for q in qs:
            system.run(q)
        calls = system.crag["calls"]
        out[cfg["name"]] = Counter((c["what"], "new" if c.get("new") else "cached") for c in calls)
        for what in sorted({c["what"] for c in calls}):
            old = [c for c in calls if c["what"] == what and not c.get("new")]
            n = out[cfg["name"]][what, "new"]
            cost = f"about {n * usd(old) / len(old):.4f} USD" if old else "no cached call of this stage to price them"
            print(f"{cfg['name']} [{split}{'/' + variant if variant else ''}] {what}: {len(old)} cached, {n} new ({cost})")
        if out[cfg["name"]]["rewrite", "new"]:
            print("  note: an unsent rewrite gives no alternatives, so the later stages' new calls are undercounted")
    return out


def report(experiment: str, baseline: str, split: str = "dev", since: str | None = None, detail: str | None = None,
           results: Path = RESULTS, root: Path = benchmark.BENCH, usage: Path = CACHE / "llm" / "usage.jsonl") -> Path:
    """The corrective runs of an experiment against `baseline`: every record with a `crag` key that uses the
    baseline's models (the same pipeline plus the corrective round), per split variant. `detail`: a system whose
    corrected queries are listed one by one. `since` (UTC, ISO): count the usage-log lines from then on."""
    folder = results / experiment
    qrels = read_qrels(root / "qrels" / f"{split}.qrels")
    recs = {r["tag"]: r for r in (json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob(f"*.{split}.json")))}
    lines = [f"# {experiment}: corrective retrieval against {baseline} on {split}", "",
             ("Corrected = queries whose top score of the first rerank stage was under the threshold and whose rewrite "
              "brought a new wording. Better / same / worse: nDCG@10 against the baseline on the same queries. LLM "
              "calls are those of a run with an empty cache; the rewrite tokens and their cost at "
              f"{USD_PER_MTOK[0]:.2f} / {USD_PER_MTOK[1]:.2f} USD per million tokens in / out are what the corrective "
              "round adds, averaged over all the queries of the run. API time: as measured when each call was made, "
              "not official."), ""]
    unjudged, details = [], []
    for variant in VARIANTS:
        base = recs.get(baseline + (f".{variant}" if variant else ""))
        if not base:
            continue
        runs = {t: r for t, r in recs.items() if r.get("crag") and r["variant"] == variant and
                {k: v for k, v in r["models"].items() if not k.startswith("crag:")} == base["models"]}
        scored = [q for q, m in base["per_query"].items() if m["ndcg@10"] is not None]
        tops = [hits[0][1] for hits in read_scored_run(folder / base["run_file"]).values()]
        lines += [(f"## {split}{'/' + variant if variant else ''}: {len(base['per_query'])} queries, {len(scored)} scored, "
                   f"baseline nDCG@10 {base['metrics']['all']['ndcg@10']['mean']}"), ""]
        if len(set(tops)) > 1:  # an LLM stage returns ranks: every top score is the same
            lines += ["Top score of the baseline run, quantiles " + ", ".join(
                f"{p}%: {np.quantile(tops, p / 100):.2f}" for p in QUANTILES) + ".", ""]
        lines += [("| System | Threshold | Corrected | Rounds | Better / same / worse | judged@10 | Unjudged in top 10 | "
                   "LLM calls | Rewrite tokens in / out | Rewrite USD per query | Rewrite API ms p50 |"), "|" + "---|" * 11]
        for tag, r in sorted(runs.items(), key=lambda x: (x[1]["config"]["crag"]["threshold"], x[0])):
            rounds, calls = r["crag"]["rounds"], r["crag"]["calls"]
            rewrites = [c for c in calls if c["what"] == "rewrite"]
            d = {q: r["per_query"][q]["ndcg@10"] - base["per_query"][q]["ndcg@10"] for q in scored}
            ranked = read_scored_run(folder / r["run_file"])
            missing = [(tag, q, s, i) for q, hits in ranked.items() for i, (s, _) in enumerate(hits[:10], 1)
                       if s not in qrels.get(q, {})]
            unjudged += missing
            ms = [c["ms"] for c in rewrites if c.get("ms")]
            lines.append(
                f"| {tag} | {r['config']['crag']['threshold']} | {len(rounds)} ({len(rounds) / len(ranked):.0%}) | "
                f"{sum(map(len, rounds.values()))} | {sum(v > 1e-9 for v in d.values())} / "
                f"{sum(abs(v) <= 1e-9 for v in d.values())} / {sum(v < -1e-9 for v in d.values())} | "
                f"{r['metrics']['all']['judged@10']['mean']} | {len(missing)} | "
                + ", ".join(f"{n} {w}" for w, n in sorted(Counter(c["what"] for c in calls).items())) +
                f" | {sum(c['prompt_tokens'] for c in rewrites)} / {sum(c['completion_tokens'] for c in rewrites)}"
                f" | {usd(rewrites) / len(ranked):.5f} | {f'{np.median(ms):.0f}' if ms else '–'} |")
            worse = sorted((v, q) for q, v in d.items() if v < -1e-9)
            details += [f"- {tag}, worse: " + (", ".join(f"{q} {v:+.3f}" for v, q in worse) or "none")]
            if tag == (detail or "") + (f".{variant}" if variant else ""):
                base_ranked = read_scored_run(folder / base["run_file"])
                details += ["", f"Corrected queries of {tag} (rank of the first grade-2 section, baseline -> corrected):", "",
                            "| Query | Top score | Δ nDCG@10 | First grade 2 | Alternatives |", "|---|---|---|---|---|"]
                for q, log in sorted(rounds.items()):
                    best = {s for s, g in qrels.get(q, {}).items() if g >= 2}
                    was, now = (first_rank([s for s, _ in x[q]], best) for x in (base_ranked, ranked))
                    details.append(f"| {q} | {log[0]['top_score']} | {f'{d[q]:+.3f}' if q in d else '–'} | "
                                   f"{was or '–'} -> {now or '–'} | "
                                   + " / ".join(a.replace("|", " ") for e in log for a in e["alternatives"]) + " |")
                details.append("")
        lines.append("")
    lines += ["## Queries that lose nDCG@10, and the corrected queries of one system", "", *details, "",
              "## Unjudged sections", "",
              (f"{len(unjudged)} rows, {len({(q, s) for _, q, s, _ in unjudged})} distinct (query, section) pairs in the top "
               f"10 of the runs above have no grade: `unjudged-{baseline}-{split}.tsv`, for a later labelling round."), ""]
    if usage.exists():  # the shared log of live calls: only the lines of this folder's corrective runs
        what = {c["key"]: c["what"] for r in recs.values() if r.get("crag") for c in r["crag"]["calls"]}
        used = [{"what": what[e["key"]], **e["usage"]} for e in map(json.loads, usage.read_text(encoding="utf-8").splitlines())
                if e["key"] in what and (not since or e["at"] >= since)]
        lines += ["## Real spend", "",
                  (f"Live calls in the usage log of the LLM cache for the requests of every corrective run in this folder"
                   f"{' since ' + since + ' UTC' if since else ''}: " + "; ".join(
                       f"{w}: {len(cs)} calls, {sum(c.get('prompt_tokens', 0) for c in cs)} tokens in, "
                       f"{sum(c.get('completion_tokens', 0) for c in cs)} out, {usd(cs):.4f} USD"
                       for w in sorted(set(what.values())) for cs in [[c for c in used if c["what"] == w]])
                   + f". Total {usd(used):.4f} USD."), ""]
    path = folder / f"crag-{baseline}-{split}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    (folder / f"unjudged-{baseline}-{split}.tsv").write_text(
        "tag\tquery_id\tsection_id\trank\n" + "".join(f"{t}\t{q}\t{s}\t{i}\n" for t, q, s, i in unjudged), encoding="utf-8")
    print("\n".join(lines))
    return path
