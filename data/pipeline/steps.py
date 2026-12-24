"""The answer of the web app: a direct answer plus self-help steps, as one JSON object (docs/04-ai/agent-design.md).

The free-text prompts of generate.py and cite.py had to be checked sentence by sentence and repaired by a second
call; that repair once deleted a safety note. Here every step carries its own passage numbers, so an uncited step is
dropped by `parse` and nothing is rewritten. Technician work is a flag of the step, never an instruction to the user.

The backend (`backend/app/modules/rag/service.py`) uses `messages` and `parse`, which need the standard library only.
`python -m pipeline.steps` answers the dev queries with them and writes the counts to eval/results/g8-unreported-codes.
"""
from __future__ import annotations

import json
import re

from .analyze import WORD
from .safety import language

ASK = ("category", "brand", "model", "error_code")  # what the model may ask for when the passages depend on it
CITE = re.compile(r"\s*\[\d+(?:\s*,\s*\d+)*\]")
SYSTEM = """You help home users in Vietnam with their household appliances. You answer only from the numbered passages of a repair knowledge base.

Reply with one JSON object and nothing else:
{{"answerable": true or false, "ask": null or "category" or "brand" or "model" or "error_code", "answer": "...", "answer_sources": [passage numbers], "steps": [{{"text": "...", "sources": [passage numbers], "technician": true or false, "power_off": true or false}}]}}

Rules:
- Use only what the passages say. No outside knowledge, no guessing.
- "answer": one to three short sentences that answer the question directly: the likely cause, the meaning of the code, or the fact asked for. It never tells the user to do technician work (see "technician" below): when the passages' fix is such work, say that a technician does it. "answer_sources": the passages it comes from.
- "steps": what to do, in order, at most 6. One action per step, in plain words, without a number at the start. An empty list when the question needs no action. "sources": the passages the step comes from; a step that no passage supports must be left out.
- "technician": true for work that is not for a home user: opening the casing or a back panel, the compressor, the control board, capacitors, refrigerant, wiring, sockets, measuring voltage, a heating element, a motor, a pump or valve inside the casing, a breaker that trips on leakage current, a swollen battery or cracked cooktop glass. Put such a step last, as one step that says to call a technician and why.
- "power_off": true when the device must be unplugged for that step.
- The user reported only what the question says. Never state that their device shows a code, a light or a message that they did not mention. A passage about such a code may be used only as a condition ("if the display shows ..."), after the causes that fit what they describe.
- A passage written for all brands, or for the same kind of device without naming a brand, may be used for the brand asked about.
- A passage about another brand may be used only for general cleaning and checks. Never take an error code, a menu path or a button from another brand.
- "answerable": false when no passage is about this problem on this kind of device. Then "steps" is empty and "answer" says in one sentence what information is missing.
- "ask": when the right answer depends on something the user did not say, the one thing to ask for; otherwise null. You may give an answer and also ask.
- Write "answer" and every "text" in {language}, whatever the language of the passages. No passage numbers and no Markdown inside the texts. The user does not see the passages; when something is missing, say that you do not have instructions for it."""


def reply_language(text: str) -> str:
    """vi or en. Vietnamese unless the user clearly writes English: "E4?" or "LG 5E" says nothing about the language."""
    return "en" if language(text) == "en" and sum(w.isalpha() and len(w) > 2 for w in WORD.findall(text)) >= 3 else "vi"


LIMIT = 8000  # characters of a passage; 2000 hid one code in ten, in the lower rows of long code tables (KB2)


def block(passages: list[tuple[list[str], str, str]], limit: int = LIMIT) -> str:
    """Numbered passages from (heading path, publisher or title, text), like generate.context()."""
    return "\n\n".join(f"[{n}] {' > '.join(path)} ({label})\n{text[:limit]}"
                       for n, (path, label, text) in enumerate(passages, 1))


def messages(query: str, passages: str, lang: str) -> list[dict]:
    name = {"vi": "Vietnamese", "en": "English"}[lang]
    return [{"role": "system", "content": SYSTEM.format(language=name)},
            {"role": "user", "content": f"Passages:\n{passages}\n\nQuestion: {query}\n\n(Write in {name}. Do not "
                                        "mention the passages or what they cover.)"}]


def parse(raw: str, n: int) -> dict:
    """{"answerable", "ask", "answer", "answer_sources", "steps", "dropped"} from the model's reply over n passages.

    A step without a valid passage number is dropped and counted. An answer without one is dropped too, except when
    the model says the passages are not enough: that sentence states what is missing, not a fact. Raises ValueError
    when the reply holds no JSON object."""
    found = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        data = json.loads(found.group()) if found else None
    except json.JSONDecodeError as e:
        raise ValueError(f"the reply is not JSON: {e}") from e
    if not isinstance(data, dict):
        raise ValueError("the reply holds no JSON object")  # noqa: TRY004  one error type for the caller

    def sources(value) -> list[int]:
        return sorted({v for v in value if type(v) is int and 1 <= v <= n}) if isinstance(value, list) else []

    def clean(value) -> str:
        return CITE.sub("", value).strip() if isinstance(value, str) else ""

    proposed = [s for s in data.get("steps") or [] if isinstance(s, dict) and clean(s.get("text"))]
    steps = [{"text": clean(s["text"]), "sources": sources(s.get("sources")), "technician": s.get("technician") is True,
              "power_off": s.get("power_off") is True} for s in proposed]
    kept = [s for s in steps if s["sources"]]
    answerable = data.get("answerable") is True
    cited = sources(data.get("answer_sources"))
    answer = clean(data.get("answer"))
    if not answerable:
        kept = []
    elif not cited:
        answer, answerable = "", bool(kept)
    return {"answerable": answerable, "ask": data.get("ask") if data.get("ask") in ASK else None, "answer": answer,
            "answer_sources": cited, "steps": kept, "dropped": len(proposed) - len(kept) if answerable else 0}


CONDITION = re.compile(r"\b(nếu|khi|trường hợp|if|when|in case)\b", re.IGNORECASE)


def unreported_codes(query: str, texts: list[str], codes_in) -> list[str]:
    """Sentences that state a code the query does not name; "nếu màn hình hiện 5C ..." is fine. `codes_in` finds the
    codes of a text. A general fact ("LG washers show 0E for this") is counted too, so read the sentences."""
    known = codes_in(query)
    sentences = [s for t in texts for s in re.split(r"(?<=[.!?])\s+", t)]
    return [s for s in sentences if codes_in(s) - known and not CONDITION.search(s)]


def main(system: str = "k6-haiku-n20", source: str = "k6-llm-rerank", model: str = "claude-haiku-5-5",
         k: int = 5) -> None:
    """The dev queries over the top k of a stored run. Answers go to eval/cache (KB text), counts to eval/results."""
    from . import benchmark
    from .analysis import run_of
    from .detect import Vocab, detect
    from .evaluate import RESULTS, read_qrels
    from .generate import context, percentile
    from .llm import LLM
    from .models import CACHE
    from .safety import check
    from .search import Index, latest

    index, qrels = Index(latest()), read_qrels(benchmark.BENCH / "qrels" / "dev.qrels")
    run = run_of(RESULTS / source, system, "dev")
    llm = LLM(model, effort="low", thinking="disabled")
    vocab = Vocab(index.path / "vocab")
    rows, latency, tokens = [], [], {"prompt_tokens": 0, "completion_tokens": 0}
    for q in benchmark.queries("dev"):
        sids, lang = [s for s, _ in run[q["query_id"]][:k]], reply_language(q["text"])
        out = llm.chat(messages(q["text"], context(index, sids, LIMIT), lang), max_tokens=2048)
        got = parse(out["content"], len(sids))
        for s in got["steps"]:
            s["gate"] = "ESCALATE" if s["technician"] else check(s["text"], step=True)["decision"]
        texts = [got["answer"], *(s["text"] for s in got["steps"])]
        rows.append({"query_id": q["query_id"], "query": q["text"], "lang": lang, "context": sids,
                     "grades": [qrels.get(q["query_id"], {}).get(s) for s in sids], **got,
                     "wrong_language": sum(len(WORD.findall(t)) > 4 and reply_language(t) != lang for t in texts)})
        latency.append(out["latency_ms"])
        for key in tokens:
            tokens[key] += out["usage"][key]
    path = CACHE / "answers" / "g8-unreported-codes" / f"{system}.{model}.dev.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    good = lambda r, grade: any((g or 0) >= grade for g in r["grades"])
    cited = [r["grades"][c - 1] for r in rows for c in sorted({*r["answer_sources"], *(c for s in r["steps"]
                                                                                        for c in s["sources"])})]
    record = {
        "system": system, "source": source, "split": "dev", "model": model, "effort": "low", "thinking": "disabled",
        "k": k, "index_version": index.manifest["index_version"], "queries": len(rows), "tokens": tokens,
        "latency_ms": {"p50": percentile(latency, 50), "p95": percentile(latency, 95)},
        "counts": {
            "abstained": sum(not r["answerable"] for r in rows),
            "abstained_with_grade2_in_context": sum(not r["answerable"] and good(r, 2) for r in rows),
            "answered_without_relevant_context": sum(r["answerable"] and not good(r, 1) for r in rows),
            "steps": sum(len(r["steps"]) for r in rows), "steps_dropped_uncited": sum(r["dropped"] for r in rows),
            "steps_technician": sum(s["technician"] for r in rows for s in r["steps"]),
            "steps_stopped_by_gate_only": sum(s["gate"] == "ESCALATE" and not s["technician"]
                                              for r in rows for s in r["steps"]),
            "texts_in_wrong_language": sum(r["wrong_language"] for r in rows),
            "sentences_with_unreported_code": sum(
                len(unreported_codes(r["query"], [r["answer"], *(s["text"] for s in r["steps"])],
                                     lambda t: detect(t, vocab)["error_code_ids"])) for r in rows),
            "asks": sum(r["ask"] is not None for r in rows),
            "citations": len(cited), "citations_grade2": sum(g == 2 for g in cited),
            "citations_grade0": sum(g == 0 for g in cited)}}
    out_dir = RESULTS / "g8-unreported-codes"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{system}.{model}.dev.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(record["counts"], indent=1), record["latency_ms"], tokens, f"\nanswers: {path}")


if __name__ == "__main__":
    main()
