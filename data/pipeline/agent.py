"""A1 (AMA-157): a small finite-state agent that asks clarifying questions before its final retrieval.

It follows Part A of docs/04-ai/agent-design.md (branch docs/AMA-14-diagnostic-fsm): IDENTIFY asks for a missing
device (row 1) and RETRIEVE with weak evidence asks for a missing brand or error code (row 8). A1 allows 2 questions
(the design allows 3) and stops at the ranked list: no safety gate, no cause questions, no answer generation.

`a1()` (`pipeline a1`) runs the experiment on dev with the simulated user of simulator.py.
"""
from __future__ import annotations

from .simulator import knows

MAX_QUESTIONS = 2
QUESTIONS = {  # asked in this order; one template per slot and language
    "category_id": {"vi": "Thiết bị của bạn là loại gì (máy giặt, điều hòa, tủ lạnh hay tivi)?",
                    "en": "Which appliance is it (washer, air conditioner, fridge or TV)?"},
    "brand_id": {"vi": "Thiết bị của hãng nào?", "en": "Which brand is it?"},
    "error_code_id": {"vi": "Máy có hiện mã lỗi nào không? Nếu có, mã đó là gì?",
                      "en": "Does it show an error code? If so, which one?"},
}
POOLED = ("minus-brand", "minus-category")  # tested together; minus-code and the native queries are only described
MEASURES = ("ndcg@10", "mrr@10", "hit2@5")
USD = {"prompt_tokens": 0.10 / 1e6, "completion_tokens": 0.50 / 1e6}  # Claude Haiku 5.5, per token


def run(text: str, language: str, retrieve, slots_of, user, threshold: float) -> dict:
    """One conversation. `retrieve(text)` gives [(section id, score)] best first, `slots_of(text)` the detected slots
    and `user.answer(slot, question)` the reply. The device is always asked for when missing; the brand and the error
    code only while the top score is under `threshold`. Stops when nothing is left to ask or after MAX_QUESTIONS."""
    ranked = retrieve(text)
    asked, replies, retrievals = [], [], 1
    while len(asked) < MAX_QUESTIONS:
        slots = slots_of(text) or {}
        top = ranked[0][1] if ranked else float("-inf")
        slot = next((s for s in QUESTIONS if s not in slots and s not in asked
                     and (s == "category_id" or top < threshold)), None)
        if slot is None:
            break
        asked.append(slot)
        replies.append(user.answer(slot, QUESTIONS[slot][language]))
        if knows(replies[-1]):  # merge the reply into the query, then detect and retrieve again
            text = f"{text} {replies[-1]}"
            ranked = retrieve(text)
            retrievals += 1
    return {"text": text, "ranked": ranked, "asked": asked, "replies": replies, "retrievals": retrievals}


def conversations(qrels: dict, vocab_dir) -> list[dict]:
    """The dev conversations that have a relevant section: the derived first turns (variants/dev.minus-*.jsonl) and,
    as `native`, the queries that carry hidden_facts themselves. `facts` are the user's facts in words: the lookup
    user says the removed words back, the LLM user gets the vocabulary's names; `full` is the original query."""
    from . import benchmark
    from .common import read_jsonl
    from .simulator import SLOTS, in_words, names

    say = names(vocab_dir)
    full = {q["query_id"]: q for q in benchmark.queries("dev")}
    rows = [{**full[v["query_id"]], **v} for name in SLOTS.values()
            for v in read_jsonl(benchmark.BENCH / "variants" / f"dev.{name}.jsonl")]
    rows += [{**q, "variant": "native"} for q in full.values() if q.get("hidden_facts")]
    out = []
    for q in rows:
        if any(g >= 1 for g in qrels.get(q["query_id"], {}).values()):
            facts = in_words(q["hidden_facts"], q["language"], say)
            out.append({"q": q, "facts": {"lookup": {**facts, **q.get("removed", {})}, "haiku": facts},
                        "full": None if q["variant"] == "native" else full[q["query_id"]]["text"]})
    return out


def a1(users=("lookup", "haiku"), quantiles=(0.25, 0.5, 0.75), seed: int = 0,
       experiment: str = "a1-clarifying-agent") -> dict:
    """A1 on dev, every arm with g5-minilm-stage: single shot on the first turn, the original full query (upper
    bound of the derived turns), and the agent with each simulated user, asking always or only under a threshold on
    the top score. The thresholds are quantiles of the single-shot top scores of the pooled conversations: a sweep,
    not an adopted threshold (G5 chose none). Writes arms.dev.jsonl, conversations.dev.jsonl, a1.dev.md and runs."""
    import json
    from types import SimpleNamespace

    import numpy as np

    from . import benchmark
    from .common import DATA, write_jsonl
    from .detect import slot_filters
    from .evaluate import (
        RESULTS,
        System,
        load_system,
        query_metrics,
        randomization,
        read_qrels,
        write_run,
    )
    from .llm import LLM
    from .search import Index, latest
    from .simulator import SimUser

    system = System(load_system(DATA.parent / "eval" / "systems" / "g5-minilm-stage.yaml"), Index(latest()))
    qrels = read_qrels(benchmark.BENCH / "qrels" / "dev.qrels")
    convs = conversations(qrels, system.index.path / "vocab")
    memo: dict[str, list] = {}
    calls: dict[str, dict] = {}  # distinct LLM requests of the simulated user

    def retrieve(q, text):
        if text not in memo:
            memo[text] = [(s, float(v)) for s, v in system.run({**q, "text": text})]
        return memo[text]

    def chat(messages, **params):
        out = llm.chat(messages, **params)
        calls.setdefault(messages[-1]["content"], out)
        return out

    def score(q, hits):
        ids, rels = [s for s, _ in hits], qrels[q["query_id"]]
        m = query_metrics(ids, rels)
        return {"ndcg@10": m["ndcg@10"], "mrr@10": m["mrr@10"], "judged@10": m["judged@10"],
                "hit2@5": float(any(rels.get(s, 0) >= 2 for s in ids[:5])),
                "ndcg@10 judged only": query_metrics([s for s in ids if s in rels], rels)["ndcg@10"]}

    def user(kind, c):
        if kind == "lookup":
            return SimUser(c["facts"]["lookup"], c["q"]["language"])
        return SimUser(c["facts"]["haiku"], c["q"]["language"], SimpleNamespace(chat=chat), c["q"]["text"], seed)

    def top(hits):
        return hits[0][1] if hits else float("-inf")

    llm = LLM("claude-haiku-5-5", effort="low", thinking="disabled") if "haiku" in users else None
    first = [retrieve(c["q"], c["q"]["text"]) for c in convs]
    lists = {"single-shot": first}  # arm -> the final list of every conversation (None where the arm does not apply)
    lists["full-query"] = [retrieve(c["q"], c["full"]) if c["full"] else None for c in convs]
    pooled = [i for i, c in enumerate(convs) if c["q"]["variant"] in POOLED]
    thresholds = {"ask-always": float("inf"), **{f"ask-below-q{int(p * 100)}": float(np.quantile(
        [top(first[i]) for i in pooled], p)) for p in quantiles}}
    talks = {}
    for kind in users:
        for policy, threshold in thresholds.items():
            talks[f"{policy}/{kind}"] = [run(c["q"]["text"], c["q"]["language"], lambda t, c=c: retrieve(c["q"], t),
                                             lambda t: slot_filters(t, system.vocab), user(kind, c), threshold)
                                         for c in convs]
            lists[f"{policy}/{kind}"] = [t["ranked"] for t in talks[f"{policy}/{kind}"]]
    solved = [bool(h) and qrels[c["q"]["query_id"]].get(h[0][0], 0) >= 2 for c, h in zip(convs, first)]  # at rank 1
    arms = {arm: [None if h is None else {
        **score(c["q"], h), **{k: talks[arm][i][k] if arm in talks else d for k, d in
                               (("asked", []), ("replies", []), ("retrievals", 1), ("text", None))}}
        for i, (c, h) in enumerate(zip(convs, hits))] for arm, hits in lists.items()}

    def paired(rows, base, m, groups):
        """Mean delta, a 95 % CI that resamples queries (a query has up to two pooled conversations) and the plan's
        randomization test with the signs flipped per query."""
        d = np.array([r[m] - b[m] for r, b in zip(rows, base)])
        sums, counts = np.array([d[g].sum() for g in groups]), np.array([g.sum() for g in groups])
        pick = np.random.default_rng(0).integers(0, len(groups), size=(10000, len(groups)))
        lo, hi = np.quantile(sums[pick].sum(axis=1) / counts[pick].sum(axis=1), [0.025, 0.975])
        return {"delta": float(d.mean()), "ci": [float(lo), float(hi)], "p": randomization(sums)}

    summary = []
    sets = {"pooled": pooled, **{v: [i for i, c in enumerate(convs) if c["q"]["variant"] == v]
                                 for v in ("minus-code", "native")}}
    for name, idx in sets.items():
        ids = np.array([convs[i]["q"]["query_id"] for i in idx])
        groups = [ids == u for u in sorted(set(ids))]
        for arm, rows in arms.items():
            rows = [rows[i] for i in idx]
            if not rows or rows[0] is None:
                continue
            replies = [r for row in rows for r in row["replies"]]
            s = {"set": name, "arm": arm, "n": len(rows), "queries": len(groups),
                 **{m: float(np.mean([r[m] for r in rows])) for m in (*MEASURES, "judged@10", "ndcg@10 judged only")},
                 "questions": float(np.mean([len(r["asked"]) for r in rows])),
                 "asked_share": float(np.mean([bool(r["asked"]) for r in rows])),
                 "unnecessary_share": float(np.mean([bool(r["asked"]) and solved[i] for r, i in zip(rows, idx)])),
                 "unanswered_questions": sum(not knows(r) for r in replies), "questions_total": len(replies),
                 "retrievals": float(np.mean([r["retrievals"] for r in rows])),
                 "llm_replies": sum(map(knows, replies)) if arm.endswith("/haiku") else 0, "vs": {}}
            for base in ("single-shot", "full-query", arm.replace("/haiku", "/lookup")) if name == "pooled" else ():
                if base != arm and base in arms and arms[base][idx[0]]:
                    s["vs"][base] = {m: paired(rows, [arms[base][i] for i in idx], m, groups)
                                     for m in (*MEASURES, "ndcg@10 judged only")}
            summary.append(s)

    index, folder = system.index.manifest["index_version"], RESULTS / experiment
    for arm in ("single-shot", *(a for a in lists if a.startswith("ask-always/"))):  # the top 10, enough to pool
        for variant in sorted({c["q"]["variant"] for c in convs}):
            tag = f"a1-{arm.replace('/', '-')}.{variant}"
            write_run(folder / "runs" / "dev" / f"{tag}-{index}.run", tag,
                      {c["q"]["query_id"]: h[:10] for c, h in zip(convs, lists[arm]) if c["q"]["variant"] == variant})
    harness = json.loads((RESULTS / "error-analysis" / "g5-minilm-stage.dev.json").read_text(encoding="utf-8"))
    same = [abs(r["ndcg@10"] - harness["per_query"][c["q"]["query_id"]]["ndcg@10"]) < 1e-9
            for c, r in zip(convs, arms["full-query"]) if r]
    tokens = {k: sum(o["usage"][k] for o in calls.values()) for k in USD}
    out = {"system": "g5-minilm-stage", "index": index, "split": "dev", "seed": seed, "thresholds": thresholds,
           "conversations": {name: len(idx) for name, idx in sets.items()},
           "full_query_equals_harness": [sum(same), len(same)],
           "unjudged_pairs_in_top10": len({(c["q"]["query_id"], s) for hits in lists.values()
                                           for c, h in zip(convs, hits) if h for s, _ in h[:10]
                                           if s not in qrels[c["q"]["query_id"]]}),
           "llm": {"model": llm.model if llm else None, "requests": len(calls), **tokens,
                   "live_this_run": sum(not o.get("cached") for o in calls.values()),
                   "refusals": sum(o.get("stop_reason") == "refusal" for o in calls.values()),
                   "usd": round(sum(tokens[k] * USD[k] for k in USD), 6)}}
    write_jsonl(folder / "arms.dev.jsonl", [out, *summary])
    write_jsonl(folder / "conversations.dev.jsonl", [
        {"query_id": c["q"]["query_id"], "variant": c["q"]["variant"], "language": c["q"]["language"],
         "first_turn": c["q"]["text"], "full_query": c["full"], "facts": c["facts"],
         "arms": {arm: rows[i] for arm, rows in arms.items() if rows[i]}} for i, c in enumerate(convs)])
    (folder / "a1.dev.md").write_text(report(out, summary, convs, arms), encoding="utf-8")
    print(f"{folder.relative_to(RESULTS.parent)}: {out['conversations']}, LLM {out['llm']}")
    return out


def wording(convs: list[dict], rows: list[dict]) -> str:
    """How the LLM user worded its replies to the device question (brands and codes are kept as written by its
    prompt): how many repeat the lookup user's words, and how many Vietnamese replies drop or add the diacritics of
    the first turn."""
    from .analyze import fold
    from .simulator import WORD, _key

    pairs = [(c, reply) for c, r in zip(convs, rows) for s, reply in zip(r["asked"], r["replies"])
             if s == "category_id" and knows(reply)]
    same = sum(f" {_key(c['facts']['lookup']['category_id'])} " in f" {' '.join(WORD.findall(_key(reply)))} "
               for c, reply in pairs)
    accented = [(fold(c["q"]["text"].lower()) != c["q"]["text"].lower(), fold(reply.lower()) != reply.lower())
                for c, reply in pairs if c["q"]["language"] == "vi"]
    return (f"LLM user, replies to the device question (ask-always, every set): {len(pairs)}; they repeat the "
            f"lookup user's words (case and diacritics ignored) in {same}. Of the {len(accented)} Vietnamese ones, "
            f"{sum(f and not r for f, r in accented)} drop the diacritics of an accented first turn and "
            f"{sum(r and not f for f, r in accented)} add diacritics to an unaccented one.\n")


def report(out: dict, summary: list[dict], convs: list[dict], arms: dict) -> str:
    """a1.dev.md: the tables of the card, written by the run so that the card copies them."""
    def table(head, rows):
        return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head),
                          *("| " + " | ".join(map(str, r)) + " |" for r in rows)]) + "\n"

    def delta(s, base, m, points=False):
        if base not in s["vs"]:
            return ""
        d, k = s["vs"][base][m], 100 if points else 1
        cell = f"{d['delta'] * k:+.1f} [{d['ci'][0] * k:.1f}, {d['ci'][1] * k:.1f}]" if points else \
            f"{d['delta']:+.3f} [{d['ci'][0]:.3f}, {d['ci'][1]:.3f}]"
        p = "< 0.001" if d["p"] < 0.001 else f"{d['p']:.3f}"
        return f"{cell}, p {p}"

    pooled = [s for s in summary if s["set"] == "pooled"]
    n = out["conversations"]
    text = [f"# A1 on dev: generated by `pipeline a1` (index {out['index']}, seed {out['seed']})\n",
            (f"Pooled = minus-brand + minus-category: {n['pooled']} conversations from {pooled[0]['queries']} queries. "
             "Δ = arm − base, 95 % CI resampling queries (10,000 resamples), p = randomization test with signs "
             "flipped per query. A section that is not in the qrels counts as not relevant.\n"),
            "## Pooled: quality against the single shot\n",
            table(["Arm", "nDCG@10", "Δ nDCG@10", "MRR@10", "Δ MRR@10", "Grade 2 in top 5", "Δ points"],
                  [[s["arm"], f"{s['ndcg@10']:.3f}", delta(s, "single-shot", "ndcg@10"), f"{s['mrr@10']:.3f}",
                    delta(s, "single-shot", "mrr@10"), f"{s['hit2@5']:.1%}", delta(s, "single-shot", "hit2@5", True)]
                   for s in pooled]),
            "## Pooled: the agent against the full query and against the lookup user (Δ nDCG@10)\n",
            table(["Arm", "vs full query", "vs the same policy with the lookup user"],
                  [[s["arm"], delta(s, "full-query", "ndcg@10"),
                    delta(s, s["arm"].replace("/haiku", "/lookup"), "ndcg@10")] for s in pooled if "/" in s["arm"]]),
            "## Pooled: questions, calls and judged coverage\n",
            table(["Arm", "Questions / conv.", "Conv. with a question", "Unnecessary question", "Questions not answered",
                   "Retrievals / conv.", "LLM replies", "judged@10", "nDCG@10, judged sections only", "Δ vs single shot"],
                  [[s["arm"], f"{s['questions']:.2f}", f"{s['asked_share']:.1%}", f"{s['unnecessary_share']:.1%}",
                    f"{s['unanswered_questions']} of {s['questions_total']}", f"{s['retrievals']:.2f}", s["llm_replies"],
                    f"{s['judged@10']:.3f}", f"{s['ndcg@10 judged only']:.3f}",
                    delta(s, "single-shot", "ndcg@10 judged only")] for s in pooled]),
            (f"Thresholds on the top mMiniLM score: {', '.join(f'{k} {v:.2f}' for k, v in out['thresholds'].items())}. "
             f"Sections in a top 10 that are not in the qrels: {out['unjudged_pairs_in_top10']} pairs. "
             f"Full-query arm equal to the harness run: {out['full_query_equals_harness'][0]} of "
             f"{out['full_query_equals_harness'][1]} conversations. LLM: {out['llm']}.\n")]
    if "ask-always/haiku" in arms:
        text.append(wording(convs, arms["ask-always/haiku"]))
    for name in ("minus-code", "native"):
        talks = [(c, i, a, arms[a][i]) for i, c in enumerate(convs) if c["q"]["variant"] == name
                 for a in arms if a.startswith("ask-always/")]
        text += [f"## {name}: described only, n = {n[name]} (nDCG@10 per conversation, agent = ask-always)\n",
                 table(["Query", "First turn", "User", "Asked and replies", "Single shot", "Agent", "Agent judged@10",
                        "Full query"],
                       [[c["q"]["query_id"], c["q"]["text"], a.split("/")[1],
                         "; ".join(f"{s}: {t}" for s, t in zip(r["asked"], r["replies"])),
                         f"{arms['single-shot'][i]['ndcg@10']:.3f}", f"{r['ndcg@10']:.3f}", f"{r['judged@10']:.1f}",
                         f"{arms['full-query'][i]['ndcg@10']:.3f}" if arms["full-query"][i] else ""]
                        for c, i, a, r in talks]),
                 table(["Arm", "n", *MEASURES, "judged@10", "Questions / conv."],
                       [[s["arm"], s["n"], *(f"{s[m]:.3f}" for m in (*MEASURES, "judged@10")), f"{s['questions']:.2f}"]
                        for s in summary if s["set"] == name])]
    return "\n".join(text)
