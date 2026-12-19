"""A1 (AMA-87, AMA-157): the simulated user and its derived, underspecified first turns.

Derived data, not written scenarios: a first turn is a dev query with one slot removed by rules on the surface form
that detect.py matches (no LLM rewriting). The removed surface form is the hidden fact the simulated user holds.
Write the variant files with `python -m pipeline.simulator` (it reads the vocabulary of the latest index).
"""
from __future__ import annotations

import re

from .analyze import fold
from .common import DATA, read_jsonl, write_jsonl
from .detect import CATEGORY_WORDS, Vocab, slot_filters

WORD = re.compile(r"\w+")
UNKNOWN = {"vi": "tôi không biết", "en": "I don't know"}
SLOTS = {"brand_id": "minus-brand", "category_id": "minus-category", "error_code_id": "minus-code"}


def _key(s: str) -> str:
    return fold(s.lower().replace("đ", "d"))


def cut(text: str, phrases, put: str = "") -> tuple[str, str] | None:
    """(new text, removed surface form) when exactly one whole-word occurrence of one of `phrases` is in `text`
    (case and diacritics ignored), else None."""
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
    new = re.sub(r"\s+", " ", text[:a] + put + text[b:]).strip(" ,.;:-")
    return new, text[a:b]


def remove_slot(q: dict, slot: str, vocab: Vocab, symptoms: dict[str, dict]) -> dict | None:
    """The variant row of `q` without `slot`, or None when the removal is not clean: the rules must find the gold
    value in the original text, must not find the slot afterwards, and no other slot may appear or change. An error
    code is replaced by the label of its first symptom, and only when the vocabulary gives one."""
    before = slot_filters(q["text"], vocab) or {}
    if not q.get(slot) or before.get(slot) != q[slot]:
        return None
    put = ""
    if slot == "brand_id":
        phrases = [vocab.brands[q[slot]]]
    elif slot == "category_id":
        phrases = CATEGORY_WORDS[q[slot]]
    else:
        entry = next((e for e in vocab.codes.get(q["error_code"].upper(), []) if e["error_code_id"] == q[slot]), {})
        label = symptoms.get(next(iter(entry.get("symptom_ids") or []), ""), {}).get("label", {}).get(q["language"])
        if not label:
            return None
        phrases, put = [q["error_code"]], label.lower()
    done = cut(q["text"], phrases, put)
    if not done or not done[0]:
        return None
    after = slot_filters(done[0], vocab) or {}
    if slot in after or any(before.get(k) != v for k, v in after.items()):
        return None
    return {"query_id": q["query_id"], "variant": SLOTS[slot], "text": done[0], "language": q["language"],
            "hidden_facts": {slot: done[1]}, "status": q.get("status", "approved"), "origin": "derived"}


class SimUser:
    """Holds the hidden facts ({slot: surface form}) and answers a question about a slot with that fact only."""

    def __init__(self, hidden: dict[str, str], language: str = "vi"):
        self.hidden, self.language = hidden, language

    def answer(self, slot: str | None) -> str:
        return self.hidden.get(slot) or UNKNOWN[self.language]


if __name__ == "__main__":
    from .search import latest

    source = latest() / "vocab"  # the vocabulary of the index the systems search, so the rules agree with theirs
    vocab = Vocab(source)
    symptoms = {s["symptom_id"]: s for s in read_jsonl(source / "symptoms.jsonl")}
    queries = read_jsonl(DATA / "benchmark" / "retrieval" / "dev.jsonl")
    for slot, name in SLOTS.items():
        rows = [r for q in queries if (r := remove_slot(q, slot, vocab, symptoms))]
        write_jsonl(DATA / "benchmark" / "retrieval" / "variants" / f"dev.{name}.jsonl", rows)
        print(f"{name}: {len(rows)} of {sum(1 for q in queries if q.get(slot))} queries with a gold {slot}")
