"""A3 (AMA-159, AMA-160): CRAG-lite corrective retrieval.

Retrieve; when the top score of the last stage (mMiniLM, the G5 signal) is under `threshold`, an LLM writes up to three
alternative queries from the query and the titles of the weak top results; the alternatives are searched like
`query.restore` and `query.translate` rewrites (their rankings join the RRF of the first ones) and the same rerank
stage scores the merged candidates against the query as typed. At most `rounds` times. No answer is generated here.

System file: `crag: {threshold: 2.5, rounds: 1, model: claude-haiku-5-5, titles: 5}`; `.inf` always corrects,
`-.inf` never does (the baseline).
"""
from __future__ import annotations

from .evaluate import System
from .llm import LLM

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
        self.model, self.calls, self.live, self.tokens = model, 0, 0, [0, 0]

    def rewrite(self, query: str, titles: list[str]) -> list[str]:
        out = self.llm.chat([{"role": "user", "content": REWRITE_PROMPT.format(
            query=query, titles="\n".join(f"- {t}" for t in titles))}], max_tokens=300)
        self.calls += 1
        if not out.get("cached"):
            self.live += 1
        self.tokens[0] += out["usage"].get("prompt_tokens", 0)
        self.tokens[1] += out["usage"].get("completion_tokens", 0)
        lines = [line.strip(" -•\t").lstrip("0123456789.) ").strip() for line in out["content"].splitlines()]
        return [line for line in lines if line][:3]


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
    def __init__(self, cfg: dict, *args, rewriter=None, **kw):
        super().__init__(cfg, *args, **kw)
        c = cfg["crag"]
        self.threshold, self.rounds, self.n_titles = float(c["threshold"]), int(c.get("rounds", 1)), c.get("titles", 5)
        self.rewriter = rewriter or Rewriter(c.get("model", "claude-haiku-5-5"))
        self.models[f"crag:{self.rewriter.model}"] = self.rewriter.model
        self.crag: dict[str, list[dict]] = {}  # query_id -> its corrective rounds

    def titles(self, ranked: list[tuple]) -> list[str]:
        return [" > ".join(self.index.sections[s]["heading_path"]) for s, _ in ranked[: self.n_titles]]

    def run(self, q: dict) -> list[tuple[str, float]]:
        ranked, log = corrective(super().run, lambda text, r: self.rewriter.rewrite(text, self.titles(r)), q,
                                 self.threshold, self.rounds)
        if log:
            self.crag[q["query_id"]] = log
        return ranked
