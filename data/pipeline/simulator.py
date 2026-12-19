"""A1 (AMA-87, AMA-157): the simulated user and its derived, underspecified first turns.

Derived data, not written scenarios: a first turn is a dev query with one slot removed by rules on the surface form
that detect.py matches (no LLM rewriting). The removed value joins the row's `hidden_facts`, the field the ambiguous
dev queries already carry. `python -m pipeline.simulator` writes variants/dev.minus-*.jsonl from the vocabulary of the
latest index and drops every row that fails the benchmark's leak check.

The user answers a clarifying question only from its facts, otherwise "không biết" (evaluation-plan.md, M07.5). A
question about a slot is a lookup. With an LLM (Claude Haiku 5.5, effort low, thinking off) the looked-up fact is
phrased as a chat reply, and a free-form question is answered from all the facts; llm.py caches the replies.
"""
from __future__ import annotations

import re
from pathlib import Path

from .analyze import fold
from .common import DATA, read_jsonl, write_jsonl
from .detect import CATEGORY_WORDS, Vocab, slot_filters

WORD = re.compile(r"\w+")
UNKNOWN = {"vi": "không biết", "en": "I don't know"}
SLOTS = {"brand_id": "minus-brand", "category_id": "minus-category", "error_code_id": "minus-code"}
FACTS = {"category_id": "device", "brand_id": "brand", "error_code_id": "error code on the display",
         "detail": "what you see"}
PROMPT = """You play a home user who is chatting with an appliance-repair assistant. Reply to the assistant's question as that user would type it in the chat: one short sentence in {language}, written like the user's first message (same register; Vietnamese without diacritics if the first message has none).

Use only what is listed under "What you know" and never add a fact that is not there. Answer only what the assistant asked. Say it in your own everyday words rather than repeating the listed wording, but keep brand names, model codes and error codes exactly as written.

If what you know does not answer the question, reply exactly: {unknown}"""


def _key(s: str) -> str:
    return fold(s.lower().replace("đ", "d"))


def cut(text: str, phrases) -> tuple[str, str] | None:
    """(text without it, removed surface form) when exactly one whole-word occurrence of one of `phrases` is in
    `text` (case and diacritics ignored), else None."""
    words = list(WORD.finditer(text))
    keys = [_key(w.group()) for w in words]
    hits = set()
    for p in phrases:
        want = [_key(w) for w in WORD.findall(p)]
        hits |= {(i, i + len(want)) for i in range(len(keys) - len(want) + 1) if keys[i:i + len(want)] == want}
    if len(hits) != 1:
        return None
    i, j = hits.pop()
    a, b = words[i].start(), words[j - 1].end()
    rest = re.sub(r" ([,.;:?!])", r"\1", re.sub(r"\s+", " ", text[:a] + text[b:]))  # no space left before a comma
    return rest.strip(" ,.;:-"), text[a:b]


def remove_slot(q: dict, slot: str, vocab: Vocab) -> dict | None:
    """The variant row of `q` without `slot`, or None when the removal is not clean: the rules must find the gold
    value in the original text, must not find the slot afterwards, and no other slot may appear or change. The user's
    hidden facts are the removed value, the query's own, and its gold device and brand when the turn does not state
    them (a user knows what the appliance is; a code the rules do not read is not handed over)."""
    before = slot_filters(q["text"], vocab) or {}
    if not q.get(slot) or before.get(slot) != q[slot]:
        return None
    phrases = {"brand_id": lambda: [vocab.brands[q[slot]]], "category_id": lambda: CATEGORY_WORDS[q[slot]],
               "error_code_id": lambda: [q["error_code"]]}[slot]()
    done = cut(q["text"], phrases)
    if not done or not done[0]:
        return None
    after = slot_filters(done[0], vocab) or {}
    if slot in after or any(before.get(k) != v for k, v in after.items()):
        return None
    unstated = {k: q[k] for k in ("category_id", "brand_id") if q.get(k) and k not in after}
    return {"query_id": q["query_id"], "variant": SLOTS[slot], "text": done[0], "language": q["language"],
            "hidden_facts": {**q.get("hidden_facts", {}), **unstated, slot: q[slot]}, "removed": {slot: done[1]},
            "status": q.get("status", "approved"), "origin": "derived"}


def names(source: Path) -> dict:
    """What the vocabulary calls each device ({language: name}) and brand."""
    return {"category_id": {c["category_id"]: c["name"] for c in read_jsonl(source / "categories.jsonl")},
            "brand_id": {b["brand_id"]: b["name"] for b in read_jsonl(source / "brands.jsonl")}}


def in_words(facts: dict, language: str, vocab_names: dict) -> dict[str, str]:
    """Hidden facts, stored as ids, as a user would say them: the vocabulary's name of the device and of the brand,
    the code of an error code id; any other fact (`detail`) as written."""
    say = {"category_id": lambda v: vocab_names["category_id"][v][language].lower(),
           "brand_id": lambda v: vocab_names["brand_id"][v], "error_code_id": lambda v: v.rsplit(":", 1)[-1]}
    return {k: say.get(k, str)(v) for k, v in facts.items()}


def knows(reply: str) -> bool:
    return reply.strip(" .!").lower() not in {u.lower() for u in UNKNOWN.values()}


class SimUser:
    """Holds its facts in words ({slot or "detail": text}) and answers only what was asked."""

    def __init__(self, facts: dict[str, str], language: str = "vi", llm=None, first_turn: str = "", seed: int = 0):
        self.facts, self.language, self.llm, self.first_turn, self.seed = facts, language, llm, first_turn, seed

    def answer(self, slot: str | None, question: str = "") -> str:
        """A question about a slot sees that fact only; a free-form one (slot None) needs the LLM and sees them all.
        The seed is sent as request metadata: it changes the cache key, not the prompt."""
        known = self.facts if slot is None else {slot: self.facts[slot]} if slot in self.facts else {}
        if not known or (slot is None and not self.llm):
            return UNKNOWN[self.language]
        if not self.llm:
            return known[slot]
        system = PROMPT.format(language={"vi": "Vietnamese", "en": "English"}[self.language],
                               unknown=UNKNOWN[self.language])
        facts = "\n".join(f"- {FACTS.get(k, k)}: {v}" for k, v in known.items())
        out = self.llm.chat([{"role": "system", "content": system},
                             {"role": "user", "content": f"Your first message: {self.first_turn}\n\n"
                                                         f"What you know:\n{facts}\n\nThe assistant asks: {question}"}],
                            max_tokens=200, metadata={"user_id": f"a1-simulated-user-seed-{self.seed}"})
        return " ".join(out["content"].split()) or UNKNOWN[self.language]  # empty (a refusal): no answer


if __name__ == "__main__":
    from . import benchmark
    from .search import Index, latest

    index = Index(latest())
    vocab = Vocab(index.path / "vocab")  # the vocabulary the systems search with, so the rules agree with theirs
    queries = benchmark.queries("dev")
    for slot, name in SLOTS.items():
        rows = [r for q in queries if (r := remove_slot(q, slot, vocab))]
        leaked = benchmark.leaks(rows, index)  # a removal can join words into a sequence the KB has
        rows = [r for r in rows if not any(line.startswith(r["query_id"] + ":") for line in leaked)]
        write_jsonl(DATA / "benchmark" / "retrieval" / "variants" / f"dev.{name}.jsonl", rows)
        print(f"{name}: {len(rows)} of {sum(1 for q in queries if q.get(slot))} queries with a gold {slot}"
              f" ({len(leaked)} dropped by the leak check)")
