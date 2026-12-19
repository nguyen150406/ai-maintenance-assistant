"""A1 (AMA-157): a small finite-state agent that asks clarifying questions before its final retrieval.

It follows Part A of docs/04-ai/agent-design.md (branch docs/AMA-14-diagnostic-fsm): IDENTIFY asks for a missing
device (row 1) and RETRIEVE with weak evidence asks for a missing brand or error code (row 8). A1 allows 2 questions
(the design allows 3) and stops at the ranked list: no safety gate, no cause questions, no answer generation.
"""
from __future__ import annotations

from .simulator import UNKNOWN

MAX_QUESTIONS = 2
QUESTIONS = {  # asked in this order; one template per slot and language
    "category_id": {"vi": "Thiết bị của bạn là loại gì (máy giặt, điều hòa, tủ lạnh hay tivi)?",
                    "en": "Which appliance is it (washer, air conditioner, fridge or TV)?"},
    "brand_id": {"vi": "Thiết bị của hãng nào?", "en": "Which brand is it?"},
    "error_code_id": {"vi": "Máy có hiện mã lỗi nào không? Nếu có, mã đó là gì?",
                      "en": "Does it show an error code? If so, which one?"},
}


def run(text: str, language: str, retrieve, slots_of, user, threshold: float) -> dict:
    """One conversation. `retrieve(text)` gives (ranked section ids, top score), `slots_of(text)` the detected slots
    and `user.answer(slot)` the reply. The device is always asked for when missing; the brand and the error code only
    while the top score is under `threshold`. Stops when nothing is left to ask or after MAX_QUESTIONS."""
    ranked, top = retrieve(text)
    asked, retrievals = [], 1
    while len(asked) < MAX_QUESTIONS:
        slots = slots_of(text) or {}
        slot = next((s for s in QUESTIONS if s not in slots and s not in asked
                     and (s == "category_id" or top < threshold)), None)
        if slot is None:
            break
        asked.append(slot)
        reply = user.answer(slot)
        if reply not in UNKNOWN.values():  # merge the reply into the query, then detect and retrieve again
            text = f"{text} {reply}"
            ranked, top = retrieve(text)
            retrievals += 1
    return {"text": text, "ranked": ranked, "top_score": top, "asked": asked, "retrievals": retrievals,
            "questions": [QUESTIONS[s][language] for s in asked]}


def a1(quantiles=(0.25, 0.5, 0.75), experiment: str = "a1-clarifying-agent") -> dict:
    """A1 on dev: single shot on the derived first turn, the agent, and the original full query (upper bound), all
    with g5-minilm-stage. The agent runs with "always ask the missing slot" and with a sweep of thresholds at
    quantiles of the single-shot top scores: a sweep, not an adopted threshold (G5 chose none)."""
    import json

    import numpy as np

    from . import benchmark
    from .common import DATA, read_jsonl
    from .detect import slot_filters
    from .evaluate import (
        RESULTS,
        System,
        bootstrap,
        load_system,
        query_metrics,
        randomization,
        read_qrels,
    )
    from .search import Index, latest
    from .simulator import SLOTS, SimUser

    system = System(load_system(DATA.parent / "eval" / "systems" / "g5-minilm-stage.yaml"), Index(latest()))
    qrels = read_qrels(benchmark.BENCH / "qrels" / "dev.qrels")
    full = {q["query_id"]: q["text"] for q in benchmark.queries("dev")}
    convs = []
    for name in SLOTS.values():
        hidden = {v["query_id"]: v["hidden_facts"] for v in read_jsonl(benchmark.BENCH / "variants" / f"dev.{name}.jsonl")}
        convs += [(q, hidden[q["query_id"]]) for q in benchmark.queries("dev", variant=name)
                  if any(g >= 1 for g in qrels.get(q["query_id"], {}).values())]
    memo: dict[str, tuple] = {}

    def retrieve(q, text):
        if text not in memo:
            ranked = system.run({**q, "text": text})
            memo[text] = ([s for s, _ in ranked], float(ranked[0][1]) if ranked else float("-inf"))
        return memo[text]

    def score(q, ranked):
        rels = qrels[q["query_id"]]
        m = query_metrics(ranked, rels)
        return {"ndcg@10": m["ndcg@10"], "mrr@10": m["mrr@10"],
                "hit2@5": float(any(rels.get(s, 0) >= 2 for s in ranked[:5]))}

    single = [retrieve(q, q["text"]) for q, _ in convs]
    solved = [bool(r) and qrels[q["query_id"]].get(r[0], 0) >= 2 for (q, _), (r, _) in zip(convs, single)]
    arms = {"single-shot": [{**score(q, r), "asked": [], "retrievals": 1} for (q, _), (r, _) in zip(convs, single)],
            "full-query": [{**score(q, retrieve(q, full[q["query_id"]])[0]), "asked": [], "retrievals": 1}
                           for q, _ in convs]}
    thresholds = {"ask-always": float("inf"),
                  **{f"ask-below-q{int(p * 100)}": float(np.quantile([t for _, t in single], p)) for p in quantiles}}
    for arm, threshold in thresholds.items():
        outs = [run(q["text"], q["language"], lambda t, q=q: retrieve(q, t), lambda t: slot_filters(t, system.vocab),
                    SimUser(h, q["language"]), threshold) for q, h in convs]
        arms[arm] = [{**score(q, o["ranked"]), "asked": o["asked"], "retrievals": o["retrievals"], "text": o["text"]}
                     for (q, _), o in zip(convs, outs)]
    ids = np.array([q["query_id"] for q, _ in convs])
    groups = [ids == u for u in sorted(set(ids))]

    def paired(rows, base, m):
        """Mean delta; CI that resamples queries (a query has up to 3 conversations, so they are not independent);
        the plan's randomization test with the signs flipped per query, on the same mean."""
        d = np.array([r[m] - b[m] for r, b in zip(rows, base)])
        sums, counts = np.array([d[g].sum() for g in groups]), np.array([g.sum() for g in groups])
        pick = np.random.default_rng(0).integers(0, len(groups), size=(10000, len(groups)))
        lo, hi = np.quantile(sums[pick].sum(axis=1) / counts[pick].sum(axis=1), [0.025, 0.975])
        return {"delta": float(d.mean()), "ci_by_query": [float(lo), float(hi)],
                "ci_by_conversation": list(bootstrap(d)), "p_randomization_by_query": randomization(sums)}  # signs flipped per query

    summary = {}
    for arm, rows in arms.items():
        s = {"n": len(rows), "questions_per_conversation": float(np.mean([len(r["asked"]) for r in rows])),
             "retrievals_per_conversation": float(np.mean([r["retrievals"] for r in rows])),
             "unnecessary_question_share": float(np.mean([bool(r["asked"]) and ok for r, ok in zip(rows, solved)]))}
        for m in ("ndcg@10", "mrr@10", "hit2@5"):
            s[m] = float(np.mean([r[m] for r in rows]))
            s[f"{m} vs single-shot"] = paired(rows, arms["single-shot"], m)
            s[f"{m} vs full-query"] = paired(rows, arms["full-query"], m)
        summary[arm] = s
        print(arm, json.dumps(s))
    out = {"system": "g5-minilm-stage", "index": latest().name, "split": "dev", "llm_calls": 0,
           "thresholds": thresholds, "summary": summary,
           "conversations": [{"query_id": q["query_id"], "variant": q["variant"], "first_turn": q["text"],
                              **{arm: rows[i] for arm, rows in arms.items()}} for i, (q, _) in enumerate(convs)]}
    path = RESULTS / experiment / "a1.dev.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    a1()
