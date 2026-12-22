# ruff: noqa: E501, E731  (prompts and report rows, small lambdas)
"""A4: what the search and the model see after the first message (eval/results/a4-multi-turn-context).

cd backend && uv run --extra rag python scripts/multi_turn.py build       # writes the conversations, once
uv run --extra rag python scripts/multi_turn.py run tune                  # or held: every query and prompt
uv run --extra rag python scripts/multi_turn.py app tune                  # the whole agent before and after
uv run --extra rag python scripts/multi_turn.py latency tune              # live, nothing cached
"""

import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, ".")

from app.core.pipeline import analyze, context, detect, steps  # noqa: E402
from app.core.settings import REPO_ROOT, Settings  # noqa: E402
from app.core.types import HistoryItem, Slots  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.agent.interface import SessionState, TurnRequest  # noqa: E402
from app.modules.agent.messages import TEXT  # noqa: E402
from app.modules.agent.service import FOLLOW_UP_K, LEFT_K, _blank, _Turn  # noqa: E402
from app.modules.llm.interface import ChatResponse  # noqa: E402

# isort: split
from pipeline import benchmark  # noqa: E402
from pipeline.evaluate import RESULTS, holm, query_metrics, randomization, read_qrels  # noqa: E402
from pipeline.llm import LLM  # noqa: E402
from pipeline.models import CACHE  # noqa: E402

CONVERSATIONS = REPO_ROOT / "data/benchmark/conversations/dev.jsonl"  # the user's side only
REPLIES = (
    CACHE / "answers/a4-multi-turn-context/first-replies.jsonl"
)  # AMA's side repeats KB text: git-ignored
FOLDER = RESULTS / "a4-multi-turn-context"
PASSAGES = re.compile(r"\b(passages?|tài liệu|đoạn (?:trích|văn|hướng dẫn|tài liệu))\b", re.IGNORECASE)
A1 = REPO_ROOT / "eval/results/a1-clarifying-agent/conversations.dev.jsonl"
SLOTS = ("category_id", "brand_id", "model_id", "error_code_id")
WORKERS = 24

WRITER = """You play a home user in Vietnam who is chatting with an appliance-repair assistant. Write the user's next chat message.

Situation: {intent}

Write in {language}, in the way this user writes. One or two short, natural chat sentences. Do not repeat the first message. Reply with the message only."""
INTENTS = {
    "brand": "The user forgot to say the brand of the appliance and now tells it: {brand}. Nothing else is new.",
    "correct": "The user notices that they named the wrong brand. The appliance is {brand}, not {wrong}. They correct this. "
    "Nothing else is new.",
    "aside": "The user has not done the step yet. They tell something that does not matter for the repair (for example when "
    "or where they bought it, who is at home, what they are busy with, how the day went) and ask what to do now. No new "
    "symptom, no brand, no error code.",
    "step": "The user wants to know one practical thing about the assistant's last step, for example where the part is, how "
    "to do it, how long it takes or what to use. They ask only about that step and do not name the appliance or the problem.",
    "stuck": "The user has done every step the assistant gave, and the problem is exactly the same. They say so in at least "
    "ten words of their own and ask what else they can try. No new symptom, no brand, no error code.",
}


class Bench:
    """The app's own retriever and prompt, with the experiment's disk caches switched on."""

    def __init__(self):
        state = create_app(
            Settings(agent_provider="rag", llm_provider="anthropic", database_url="sqlite://")
        ).state
        self.agent, self.retriever = state.agent, state.retriever
        self.retriever.warm()
        self.system = self.retriever._system
        self.index, self.vocab = self.system.index, self.retriever.vocab
        self.reranker = dict(self.system.stages)["rerank2"]
        self.reranker.llm = LLM(self.reranker.model, effort="low")
        self.reranker.fallback = False
        self.llm = LLM("claude-haiku-5-5", effort="low", thinking="disabled")
        self.found: dict[str, list[str]] = {}

    def slots(self, text: str, known: Slots | None = None) -> Slots:
        return self.retriever.understand(text, known or Slots()).slots

    def search(self, wanted: list[tuple[str, dict]]) -> None:
        """Rank every (query, slots). The LLM stage is one call per query, so its calls run side by side first."""
        jobs, rank = {}, self.reranker.rank
        todo = {json.dumps(w, sort_keys=True, ensure_ascii=False): w for w in wanted}
        todo = {k: w for k, w in todo.items() if k not in self.found}
        run = lambda w: self.system.run({"query_id": "a4", "text": w[0], **w[1]})
        self.reranker.rank = lambda q, passages: jobs.setdefault(
            (q, tuple(passages)), list(range(len(passages)))
        )
        for w in todo.values():
            run(w)
        self.reranker.rank = rank
        with ThreadPoolExecutor(WORKERS) as pool:
            order = dict(zip(jobs, pool.map(lambda j: rank(j[0], list(j[1])), jobs), strict=True))
        self.reranker.rank = lambda q, passages: order[(q, tuple(passages))]
        for key, w in todo.items():
            self.found[key] = [sid for sid, _ in run(w)[:10]]
        self.reranker.rank = rank

    def ranked(self, query: str, slots: dict) -> list[str]:
        return self.found[json.dumps((query, slots), sort_keys=True, ensure_ascii=False)]

    def passages(self, sids: list[str]) -> str:
        found = [self.retriever._section(sid, n, 0.0) for n, sid in enumerate(sids, 1)]
        return steps.block([(s.heading_path or [s.title], s.publisher or s.title, s.text) for s in found])

    def chat(self, prompts: list[list[dict]], max_tokens: int = 2048) -> list[dict]:
        with ThreadPoolExecutor(WORKERS) as pool:
            return list(pool.map(lambda m: self.llm.chat(m, max_tokens=max_tokens), prompts))


def filters(slots: Slots) -> dict:
    return {k: v for k in SLOTS if (v := getattr(slots, k))}


def first_query(bench: Bench, text: str) -> tuple[str, dict]:
    """What the app searches for after a first message that names the appliance."""
    return " ".join(text.split()), filters(bench.slots(text))


def writes(text: str) -> str:
    if steps.reply_language(text) == "en":
        return "English"
    return (
        "Vietnamese"
        if analyze.fold(text.lower()) != text.lower()
        else "Vietnamese typed without any diacritics"
    )


def build() -> None:
    bench, rng = Bench(), random.Random(0)
    qrels = read_qrels(benchmark.BENCH / "qrels/dev.qrels")
    dev = [q for q in benchmark.queries("dev") if any(g >= 2 for g in qrels[q["query_id"]].values())]
    by_id = {q["query_id"]: q for q in dev}
    brands = bench.vocab.brands
    seen = sorted({(b, c) for x in bench.index.chunks for b in x["brand_ids"] for c in x["category_ids"]})
    rows = []

    def add(q, kind, first, tag="", **more):
        n = int(q["query_id"][-3:])
        gold = {k: q[k] for k in SLOTS if q.get(k)}
        rows.append({"conversation_id": f"{q['query_id'].replace('q-dev', 'mt-dev')}-{kind}{tag}", "query_id": q["query_id"],
                     "kind": kind, "half": "tune" if n % 2 else "held", "language": q["language"], "first": first,
                     "gold": gold | more.pop("gold", {}), **more})  # fmt: skip

    for r in map(json.loads, A1.read_text(encoding="utf-8").splitlines()):
        q = by_id.get(r["query_id"])
        if not q or r["variant"] not in ("minus-brand", "minus-category"):
            continue
        said = r["arms"]["ask-always/haiku"]
        if r["variant"] == "minus-category" and said["asked"][0] == "category_id":
            add(q, "device", r["first_turn"], message=said["replies"][0])  # AMA asked, the user answers
        elif r["variant"] == "minus-brand":
            add(q, "brand", r["first_turn"], intent={"brand": brands[q["brand_id"]].title()})
    for q in dev:
        for kind in ("aside", "step", "stuck"):
            add(q, kind, q["text"], intent={})
        if q.get("brand_id") and brands[q["brand_id"]] in q["text"].lower():
            others = [b for b, c in seen if c == q["category_id"] and b != q["brand_id"] and b in brands]
            for n, wrong in enumerate(rng.sample(others, min(2, len(others))), 1):
                first = re.sub(
                    re.escape(brands[q["brand_id"]]), brands[wrong], q["text"], flags=re.IGNORECASE
                )
                add(q, "correct", first, f"-{n}", wrong=wrong,
                    intent={"brand": brands[q["brand_id"]].title(), "wrong": brands[wrong].title()})  # fmt: skip
        # a new problem: every other query of this half that a user could have had before this one
        same = int(q["query_id"][-3:]) % 4 < 2
        before = [p for p in dev if p is not q and int(p["query_id"][-3:]) % 2 == int(q["query_id"][-3:]) % 2
                  and p["language"] == q["language"] and p.get("category_id") and q.get("category_id")
                  and (p["category_id"] == q["category_id"]) == same
                  and (not same or not p.get("brand_id") or p["brand_id"] == q.get("brand_id"))
                  and (not same or not p.get("model_id"))]  # fmt: skip
        if before:
            p = rng.choice(before)
            add(q, "new", p["text"], message=q["text"], before=p["query_id"], same_device=same)

    bench.search([first_query(bench, r["first"]) for r in rows if r["kind"] != "device"])
    firsts = list(dict.fromkeys(r["first"] for r in rows if r["kind"] != "device"))
    context = {f: bench.ranked(*first_query(bench, f))[:5] for f in firsts}
    made = bench.chat(
        [steps.messages(f, bench.passages(context[f]), steps.reply_language(f)) for f in firsts]
    )
    replies = {}
    for f, out in zip(firsts, made, strict=True):
        got = steps.parse(out["content"], len(context[f]))
        plan = [
            s | {"sources": [context[f][i - 1] for i in s["sources"]]}
            for s in got["steps"]
            if not s["technician"]
        ]
        replies[f] = {"first": f, "answer": got["answer"], "sources": [context[f][i - 1] for i in got["answer_sources"]],
                      "plan": plan, "context": context[f]}  # fmt: skip
    REPLIES.parent.mkdir(parents=True, exist_ok=True)
    REPLIES.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in replies.values()), encoding="utf-8"
    )

    rows = [r for r in rows if r["kind"] not in ("step", "stuck", "aside") or replies[r["first"]]["plan"]]
    ask = []
    for r in rows:
        if "message" in r:
            continue
        old = replies[r["first"]]
        # half of the step questions are about the second step
        r["shown"] = len(old["plan"]) if r["kind"] == "stuck" else min(1 + (len(ask) % 2), len(old["plan"]))
        said = "\n".join(f"Step {n}: {s['text']}" for n, s in enumerate(old["plan"][: r["shown"]], 1))
        ask.append((r, [{"role": "system", "content": WRITER.format(
            language=writes(r["first"]), intent=INTENTS[r["kind"]].format(**r["intent"]))},
                        {"role": "user", "content": f"The user's first message: {r['first']}\n\nThe assistant answered: "
                                                    f"{old['answer']}\n{said}\n\nThe user's next message:"}]))  # fmt: skip
    for (r, _), out in zip(ask, bench.chat([m for _, m in ask], 200), strict=True):
        r["message"] = " ".join(out["content"].split()).strip('"')
        r.pop("intent")

    def fits(r):  # the message says what the situation asks for and nothing that would change the gold
        found = detect.detect(r["message"], bench.vocab)
        if r["kind"] in ("brand", "correct"):
            return r["gold"]["brand_id"] in found["brand_ids"]
        return r["kind"] in ("device", "new") or not (found["brand_ids"] or found["error_code_ids"])

    kept = [r for r in rows if r["message"] and fits(r)]
    CONVERSATIONS.parent.mkdir(parents=True, exist_ok=True)
    CONVERSATIONS.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8"
    )
    count = {(k, h): sum(r["kind"] == k and r["half"] == h for r in kept) for k in dict.fromkeys(r["kind"] for r in kept)
             for h in ("tune", "held")}  # fmt: skip
    print(len(kept), "conversations;", len(rows) - len(kept), "dropped;", count)


# ---- the arms ------------------------------------------------------------------------------------------------------
QUERIES = (
    "concat",
    "last",
    "rules",
    "notes",
    "gold",
)  # concat = the app before A4; gold = the whole query, right slots
ANSWERS = {  # arm: (which query, which prompt)
    "concat+question": ("concat", "question"),
    "last+question": ("last", "question"),
    "concat+transcript": ("concat", "transcript"),
    "notes+question": ("notes", "question"),
    "notes+fields": ("notes", "fields"),
}
NOT_BRAND = (
    r"\b(?:chứ |chu )?(?:không phải|khong phai|not|isn't)(?: là| la| an?| the| cái| hãng)?\s+(?:{names})\b"
)


class CachedLlm:
    """The experiment's cached client behind the app's interface; the request is the same one."""

    def __init__(self, llm: LLM):
        self.llm = llm

    def chat(self, request):
        out = self.llm.chat(
            [{"role": m.role, "content": m.content} for m in request.messages], max_tokens=request.max_tokens
        )
        return ChatResponse(
            content=out["content"],
            model=out["model"],
            usage=out["usage"],
            latency_ms=out.get("latency_ms", 0),
        )


def session(bench: Bench, r: dict, old: dict | None) -> SessionState:
    """The session as the app stores it when the new message comes in."""
    lang = steps.reply_language(r["first"])
    memory = {
        "language": lang,
        "problem": [r["first"]],
        "asked": [],
        "plan": [],
        "shown": 0,
        "tried": [],
        "answer": "",
    }
    said = [HistoryItem(role="user", text=r["first"])]
    if not old:  # AMA asked for the appliance
        memory["asked"], state, text = ["category_id"], "IDENTIFY", TEXT[lang]["ask_category_id"]
    else:
        plan = [{"step_id": f"s{n}", "text": s["text"], "citation_section_ids": s["sources"], "hazards": [], "card_id": None,
                 "safety_level": "caution" if s["power_off"] else "safe", "requires_power_off": s["power_off"]}
                for n, s in enumerate(old["plan"], 1)]  # fmt: skip
        shown = r.get("shown", min(1, len(plan)))
        ids = {i for s in plan for i in s["citation_section_ids"]} | set(old["sources"])
        cite = lambda s: bench.agent._citation(_Turn(Slots(), memory), s).model_dump(
            mode="json", exclude_none=True
        )
        memory |= {"plan": plan, "shown": shown, "answer": old["answer"], "tried": [s["text"] for s in plan[: max(shown - 1, 0)]],
                   "sources": {s.section_id: cite(s) for s in bench.retriever.sections(sorted(ids))}}  # fmt: skip
        state, text = "VERIFY", old["answer"]
    return SessionState(session_id=r["conversation_id"], fsm_state=state, slots=bench.slots(r["first"]),
                        history=[*said, HistoryItem(role="assistant", text=text)], agent_memory=memory)  # fmt: skip


def turn_of(state: SessionState) -> _Turn:
    return _Turn(state.slots, json.loads(json.dumps(state.agent_memory)))


def ask(bench: Bench, strategy: str, r: dict, state: SessionState, notes: dict | None) -> dict:
    """{"query", "slots", "turn"} of the newest message under one strategy."""
    turn, known, first, message = turn_of(state), state.slots, r["first"], r["message"]
    problem = None
    if strategy == "gold":
        text = next(q["text"] for q in benchmark.queries("dev") if q["query_id"] == r["query_id"])
        turn.slots, problem = Slots(**{k: v for k, v in r["gold"].items() if k in SLOTS}), text
    elif strategy == "last":
        turn.slots, problem = bench.slots(message, known), message
    elif strategy == "rules":
        names = "|".join(re.escape(n) for n in bench.vocab.brands.values())
        said = re.sub(NOT_BRAND.format(names=names), " ", message, flags=re.IGNORECASE)
        alone = bench.slots(said, _blank(known))
        turn.slots = bench.slots(said, known)
        if alone.category_id and known.category_id and alone.category_id != known.category_id:
            turn.slots, problem = alone, message
        else:
            if alone.brand_id and alone.brand_id != known.brand_id:
                first = re.sub(rf"\b(?:{names})\b", " ", first, flags=re.IGNORECASE)
                turn.slots = bench.slots(first, turn.slots.model_copy(update={"error_code_id": None}))
            problem = f"{first} {said}" if alone.symptom_ids or alone.error_code_id else first
    elif strategy == "notes" and bench.agent._answers_question(state, turn, message):
        turn.slots = bench.slots(message, known)  # tried here only: the app joins this message, see the card
        problem = first
    elif strategy == "notes" and notes:
        if notes["kind"] in ("new", "fact"):
            bench.agent._restate(turn, notes)
        problem = notes["question"] or notes["problem"]
    if problem is None:  # concat, and the way back when the notes cannot be used
        bench.agent._remember(turn, message)
        problem = " ".join(turn.memory["problem"])
    return {"query": bench.agent._query(turn, problem), "slots": turn.slots, "turn": turn}


def words(text: str) -> set[str]:
    return {w for w in analyze.WORD.findall(analyze.fold(analyze.normalize(text))) if len(w) > 1}


def same_step(a: str, b: str) -> bool:
    """Two wordings of one step: most words of the shorter one are in the other (read on the tuning half)."""
    a, b = words(a), words(b)
    return min(len(a), len(b)) >= 3 and len(a & b) / min(len(a), len(b)) >= 0.6


def load(half: str) -> tuple:
    bench = Bench()
    bench.agent.generator.llm = CachedLlm(bench.llm)
    rows = [
        r
        for r in map(json.loads, CONVERSATIONS.read_text(encoding="utf-8").splitlines())
        if r["half"] == half
    ]
    replies = {r["first"]: r for r in map(json.loads, REPLIES.read_text(encoding="utf-8").splitlines())}
    states = [session(bench, r, None if r["kind"] == "device" else replies[r["first"]]) for r in rows]
    return bench, read_qrels(benchmark.BENCH / "qrels/dev.qrels"), rows, states


def parsed(raw: str, n: int) -> dict:
    """A reply that is no JSON is no answer, as in the app (found on the held half: 1 reply)."""
    try:
        return steps.parse(raw, n)
    except ValueError:
        return {"answerable": False, "answer": "", "answer_sources": [], "steps": [], "invalid": True}


def stale(bench: Bench, r: dict, text: str) -> bool:
    """The text still talks about the brand the user took back, or about the appliance of the old problem."""
    if r["kind"] == "correct":
        return bench.vocab.brands[r["wrong"]] in text.lower()
    if r["kind"] != "new" or r["same_device"]:
        return False
    was = bench.slots(r["first"]).category_id
    return any(re.search(rf"\b{w}\b", analyze.fold(text.lower())) for w in detect.CATEGORY_WORDS.get(was, ()))


def run(half: str) -> None:
    """The parts one by one: what is searched for, and what the model is asked, over the same frozen sessions."""
    bench, qrels, rows, states = load(half)
    cases = [bench.agent._case(s, turn_of(s), r["message"]) for r, s in zip(rows, states, strict=True)]
    asked = bench.chat([context.notes_messages(c) for c in cases], 400)
    notes = [context.parse_notes(o["content"], c, f"{r['first']} {r['message']} {c.machine} {c.code}", bench.vocab)
             for r, c, o in zip(rows, cases, asked, strict=True)]  # fmt: skip
    plans = {
        q: [ask(bench, q, r, s, n) for r, s, n in zip(rows, states, notes, strict=True)] for q in QUERIES
    }
    bench.search([(p["query"], filters(p["slots"])) for ps in plans.values() for p in ps])

    def prompt(arm, i):
        source, style = ANSWERS[arm]
        r, c, p, n, memory = rows[i], cases[i], plans[source][i], notes[i], states[i].agent_memory
        found, plan, shown = bench.ranked(p["query"], filters(p["slots"])), memory["plan"], memory["shown"]
        kind = n["kind"] if n and style == "fields" and shown else None
        if kind in ("question", "done"):
            case = bench.agent._case(states[i], p["turn"], r["message"])
            if kind == "question":  # the passages of the step the user asks about come first
                found = list(dict.fromkeys([*plan[shown - 1]["citation_section_ids"], *found]))[:FOLLOW_UP_K]
            else:
                case.done, found = [s["text"] for s in plan[:shown]], found[:LEFT_K]
            return found, context.answer_messages(
                case, kind, bench.passages(found), memory["language"], n["question"]
            )
        found = found[:5]
        if style == "transcript":
            said = [f"User: {r['first']}", f"Assistant: {c.answer}"]
            said += [f"Assistant, step {n}: {s['text']}" for n, s in enumerate(plan[:shown], 1)]
            query = "\n" + "\n".join([*said, f"User: {r['message']}"]) + "\n(Answer the user's last message.)"
            return found, steps.messages(query, bench.passages(found), memory["language"])
        tried = " ".join(memory["tried"]) if source != "last" else ""
        query = p["query"] + (f"\n(Already tried, do not repeat: {tried})" if tried else "")
        return found, steps.messages(query, bench.passages(found), steps.reply_language(query))

    jobs = [(arm, i, *prompt(arm, i)) for arm in ANSWERS for i in range(len(rows))]
    made = bench.chat([m for *_, m in jobs])
    codes = lambda t: detect.detect(t, bench.vocab)["error_code_ids"]
    out, texts = [], []
    for i, r in enumerate(rows):
        rels, gold, memory = qrels[r["query_id"]], r["gold"], states[i].agent_memory
        row = {k: r[k] for k in ("conversation_id", "query_id", "kind", "language")}
        row |= {"notes": notes[i] and notes[i]["kind"], "notes_usage": asked[i]["usage"],
                "notes_ms": asked[i].get("latency_ms"), "search": {}, "answer": {}}  # fmt: skip
        source = memory["plan"][memory["shown"] - 1]["citation_section_ids"] if memory["shown"] else []
        for q, ps in plans.items():
            got, have = bench.ranked(ps[i]["query"], filters(ps[i]["slots"])), filters(ps[i]["slots"])
            m = query_metrics(got, rels)
            row["search"][q] = {"query": ps[i]["query"], "slots": have, "ndcg@10": m["ndcg@10"], "judged@10": m["judged@10"],
                                "hit2@5": float(any(rels.get(s, 0) >= 2 for s in got[:5])),
                                "slots_ok": float(all(have.get(k) == gold.get(k) for k in ("category_id", "brand_id"))
                                                  and gold.get("error_code_id") == have.get("error_code_id")),
                                "step_source@5": float(bool(set(source) & set(got[:5]))) if source else None}  # fmt: skip
        out.append(row)
    for (arm, i, top, _), o in zip(jobs, made, strict=True):
        r, memory = rows[i], states[i].agent_memory
        rels, got = qrels[r["query_id"]], parsed(o["content"], len(top))
        cited = [
            top[n - 1]
            for n in sorted({*got["answer_sources"], *(n for s in got["steps"] for n in s["sources"])})
        ]
        said, seen = (
            [got["answer"], *(s["text"] for s in got["steps"])],
            [s["text"] for s in memory["plan"][: memory["shown"]]],
        )
        out[i]["answer"][arm] = {
            "invalid": got.get("invalid", False),
            "answered": got["answerable"], "steps": len(got["steps"]), "stale": stale(bench, r, " ".join(said)),
            "cites_grade2": any(rels.get(s, 0) >= 2 for s in cited),
            "cited_relevant": float(np.mean([rels.get(s, 0) >= 1 for s in cited])) if cited else None,
            "grade2_in_context": any(rels.get(s, 0) >= 2 for s in top),
            "repeats": sum(any(same_step(s["text"], t) for t in seen) for s in got["steps"]),
            "mentions_passages": bool(PASSAGES.search(" ".join(said))),
            "unreported_code": len(steps.unreported_codes(f"{r['first']} {r['message']}", said, codes)),
            "usage": o["usage"], "ms": o.get("latency_ms")}  # fmt: skip
        texts.append({"conversation_id": r["conversation_id"], "arm": arm, "first": r["first"], "seen": seen,
                      "message": r["message"], "context": top, "answer": got["answer"], "answerable": got["answerable"],
                      "steps": [s["text"] for s in got["steps"]], "notes": notes[i]})  # fmt: skip
    save(half, "arms", out, texts)
    report(half)


def app(half: str) -> None:
    """The whole agent on the same sessions, before (no notes) and after: what the user gets back."""
    bench, qrels, rows, states = load(half)
    agent, read, answers = bench.agent, bench.agent.generator.read_message, bench.agent._answers_question
    out, texts = [dict.fromkeys(("conversation_id", "query_id", "kind")) | {k: r[k] for k in ("conversation_id", "query_id", "kind")}
                  for r in rows], []  # fmt: skip
    for arm in ("before", "after"):
        agent.generator.read_message = read if arm == "after" else lambda *a: (None, [])
        agent._answers_question = answers if arm == "after" else lambda *a: False
        with ThreadPoolExecutor(8) as pool:  # as many users at once
            turns = list(pool.map(lambda x: agent.handle_turn(x[1], TurnRequest(message=x[0]["message"])),
                                  zip(rows, states, strict=True)))  # fmt: skip
        for i, (r, state, got) in enumerate(zip(rows, states, turns, strict=True)):
            old, new, reply = state.agent_memory, got.agent_memory, got.reply
            goes_on = bool(old["plan"]) and new["plan"] == old["plan"]
            planned = [] if goes_on else [s for s in new["plan"] if s["safety_level"] != "technician_only"]
            ids = [c.section_id for c in reply.citations] if goes_on else list(new.get("sources", {}))
            if reply.kind in ("question", "abstain", "blocked") or (
                not goes_on and not new["plan"] and reply.kind != "info"
            ):
                ids = [c.section_id for c in reply.citations]
            rels, seen = qrels[r["query_id"]], [s["text"] for s in old["plan"][: old["shown"]]]
            repeats = sum(any(same_step(s["text"], t) for t in seen) for s in planned)
            text = " ".join([reply.message, *(s["text"] for s in planned)])
            good, wrong = any(rels.get(s, 0) >= 2 for s in ids), stale(bench, r, text)
            # what the reply should do, by kind of message; fixed before the held half was run
            right = {"step": goes_on and reply.kind == "info", "aside": goes_on and reply.kind in ("step", "info"),
                     "stuck": not repeats and (bool(planned) or reply.kind == "escalated")}  # fmt: skip
            out[i][arm] = {
                "reply": reply.kind, "reason": reply.escalation.reason if reply.escalation else None, "goes_on": goes_on,
                "cites_grade2": good, "stale": wrong, "repeats": repeats, "new_steps": len(planned),
                "right": right.get(r["kind"], good and not wrong), "llm_calls": len(got.llm_calls),
                "searches": len(got.retrieval_traces)}  # fmt: skip
            texts.append({"conversation_id": r["conversation_id"], "arm": arm, "first": r["first"], "seen": seen,
                          "message": r["message"], "reply": reply.message, "plan": [s["text"] for s in planned]})  # fmt: skip
    save(half, "app", out, texts)
    report(half)


def latency(half: str) -> None:
    """Two sessions of each kind, one turn at a time, nothing cached: the time a user waits, before and after."""
    bench, _, rows, states = load(half)
    agent = create_app(
        Settings(agent_provider="rag", llm_provider="anthropic", database_url="sqlite://")
    ).state.agent
    agent.retriever.warm()
    read, answers = agent.generator.read_message, agent._answers_question
    picked = [
        i
        for k in dict.fromkeys(r["kind"] for r in rows)
        for i in [i for i, r in enumerate(rows) if r["kind"] == k][:2]
    ]
    agent.handle_turn(
        states[picked[0]], TurnRequest(message=rows[picked[0]]["message"])
    )  # models and connections are up
    took = {"before": [], "after": []}
    for i in picked:
        for arm in took:
            agent.generator.read_message = read if arm == "after" else lambda *a: (None, [])
            agent._answers_question = answers if arm == "after" else lambda *a: False
            start = time.perf_counter()
            agent.handle_turn(states[i], TurnRequest(message=rows[i]["message"]))
            took[arm].append(round(time.perf_counter() - start, 2))
        print(
            f"{rows[i]['kind']:8} before {took['before'][-1]:5.2f} s   after {took['after'][-1]:5.2f} s",
            flush=True,
        )
    for arm, xs in took.items():
        print(f"{arm}: p50 {np.percentile(xs, 50):.1f} s, max {max(xs):.1f} s, n {len(xs)}")
    (FOLDER / f"latency.{half}.json").write_text(
        json.dumps({"kinds": [rows[i]["kind"] for i in picked], **took}) + "\n", encoding="utf-8"
    )


def save(half: str, name: str, rows: list[dict], texts: list[dict]) -> None:
    """Counts and ids go to the repository; answers repeat KB text and stay in the cache folder."""
    write = lambda path, xs: path.write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs), encoding="utf-8"
    )
    FOLDER.mkdir(parents=True, exist_ok=True)
    write(FOLDER / f"{name}.{half}.jsonl", rows)
    write(REPLIES.parent / f"{name}-texts.{half}.jsonl", texts)


# ---- the report ----------------------------------------------------------------------------------------------------
def clustered(d: np.ndarray, groups: list[str], n: int = 10000) -> tuple[float, float, float, float]:
    """Mean difference, a 95 % CI that resamples queries, and a randomization test with signs flipped per query."""
    names = sorted(set(groups))
    at = np.array([names.index(g) for g in groups])
    sums, counts = np.bincount(at, d), np.bincount(at)
    pick = np.random.default_rng(0).integers(0, len(names), size=(n, len(names)))
    lo, hi = np.quantile(sums[pick].sum(1) / counts[pick].sum(1), [0.025, 0.975])
    return float(d.mean()), float(lo), float(hi), randomization(sums)


RIGHT = (
    "Right, by rule: `device`, `brand`, `correct`, `new`: the reply uses a grade-2 section of the right problem and does not name the "
    "old brand or appliance; `step`: a direct reply, and the user keeps their place in the plan; `aside`: the plan goes on, and a "
    "question in the message may be answered; `stuck`: no done step comes back, and there is a new step or a hand-over. LLM calls count the reranker's call in each search."
)


def report(half: str) -> None:
    folder = FOLDER
    rows = [json.loads(x) for x in (folder / f"arms.{half}.jsonl").read_text(encoding="utf-8").splitlines()]
    kinds = ("device", "brand", "correct", "aside", "stuck", "new", "step")
    pooled = [
        r for r in rows if r["kind"] != "step"
    ]  # a question about a step has its own gold: the step's source
    mean = lambda v: (
        float(np.mean([x for x in v if x is not None])) if any(x is not None for x in v) else float("nan")
    )
    lines = [f"# A4 on the {half} half: generated by `scripts/multi_turn.py`", "",
             f"{len(rows)} conversations, {len({r['query_id'] for r in rows})} queries. Pooled = all but `step` ({len(pooled)}). "
             "CI: queries resampled (10,000). p: randomization test, signs flipped per query, Holm over the arms of a table.", ""]  # fmt: skip

    def against(part, base, arms, value):
        tests = [
            clustered(np.array([value(r, a) - value(r, base) for r in part]), [r["query_id"] for r in part])
            for a in arms
        ]
        return {a: (*t[:3], p) for a, t, p in zip(arms, tests, holm([t[3] for t in tests]), strict=True)}

    others = [q for q in QUERIES if q != "concat"]
    score = lambda r, q: r["search"][q]["ndcg@10"]
    delta = against(pooled, "concat", others, score)
    lines += [
        "## Search: what the query is made of",
        "",
        "| Query | nDCG@10 | Δ vs concat | Grade 2 in top 5 | Slots right | judged@10 |",
        "|---|---|---|---|---|---|",
    ]
    for q in QUERIES:
        d = "" if q == "concat" else "{:+.3f} [{:+.3f}, {:+.3f}], p {:.4f}".format(*delta[q])
        cells = [
            mean([r["search"][q][m] for r in pooled]) for m in ("ndcg@10", "hit2@5", "slots_ok", "judged@10")
        ]
        lines.append(f"| {q} | {cells[0]:.3f} | {d} | {cells[1]:.1%} | {cells[2]:.1%} | {cells[3]:.2f} |")
    lines += [
        "",
        "nDCG@10 by kind (no test; `step`: the step's own source in the top 5):",
        "",
        "| Kind | n | " + " | ".join(QUERIES) + " |",
        "|---|---|" + "---|" * len(QUERIES),
    ]
    for k in kinds:
        part = [r for r in rows if r["kind"] == k]
        m = "step_source@5" if k == "step" else "ndcg@10"
        lines.append(
            f"| {k} | {len(part)} | "
            + " | ".join(f"{mean([r['search'][q][m] for r in part]):.3f}" for q in QUERIES)
            + " |"
        )
    lines += [
        "",
        "## Answers",
        "",
        "Grade-2 columns: `device`, `brand`, `correct` and `new`, the kinds that need a new answer.",
        "",
    ]
    good = lambda r, a: float(r["answer"][a]["cites_grade2"])
    pooled = [
        r for r in rows if r["kind"] in ("device", "brand", "correct", "new")
    ]  # the kinds that need a new answer
    arms = [a for a in ANSWERS if a != "concat+question"]
    delta = against(pooled, "concat+question", arms, good)
    of = lambda k, a, m: [r["answer"][a][m] for r in rows if r["kind"] in k]
    lines += ["| Query + prompt | Cites a grade-2 section | Δ vs concat+question | Refused with one in context | Cited sections relevant "
              "| Old brand or appliance in the answer | `stuck`: repeats a done step | `stuck`: nothing left | `step`: starts over "
              "| Unreported codes | Names its passages | Tokens in / out |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for a in ANSWERS:
        d = "" if a == "concat+question" else "{:+.1%} [{:+.1%}, {:+.1%}], p {:.4f}".format(*delta[a])
        part = [r["answer"][a] for r in pooled]
        lines.append(f"| {a} | {mean([x['cites_grade2'] for x in part]):.1%} | {d} "
                     f"| {sum(x['grade2_in_context'] and not x['answered'] for x in part)} of {sum(x['grade2_in_context'] for x in part)} "
                     f"| {mean([x['cited_relevant'] for x in part]):.1%} "
                     f"| {sum(of(('correct', 'new'), a, 'stale'))} of {len(of(('correct', 'new'), a, 'stale'))} "
                     f"| {sum(x > 0 for x in of(('stuck',), a, 'repeats'))} of {len(of(('stuck',), a, 'repeats'))} "
                     f"| {sum(not x for x in of(('stuck',), a, 'answered'))} of {len(of(('stuck',), a, 'answered'))} "
                     f"| {sum(x > 0 for x in of(('step',), a, 'repeats'))} of {len(of(('step',), a, 'steps'))} "
                     f"| {sum(r['answer'][a]['unreported_code'] for r in rows)} "
                     f"| {sum(r['answer'][a]['mentions_passages'] for r in rows)} of {len(rows)} "
                     f"| {mean([r['answer'][a]['usage']['prompt_tokens'] for r in rows]):.0f} / "
                     f"{mean([r['answer'][a]['usage']['completion_tokens'] for r in rows]):.0f} |")  # fmt: skip
    wanted = {
        "device": "fact",
        "brand": "fact",
        "correct": "fact",
        "aside": "done or later",
        "stuck": "done",
        "step": "question",
        "new": "new",
    }
    names = [*context.KINDS, None]
    lines += ["", "## Notes call: what the message was taken for", "", "| Kind | Wanted | " + " | ".join(str(n or "unusable") for n in names) + " |",
              "|---|---|" + "---|" * len(names)]  # fmt: skip
    for k in kinds:
        part = [r["notes"] for r in rows if r["kind"] == k]
        lines.append(f"| {k} | {wanted[k]} | " + " | ".join(str(part.count(n)) for n in names) + " |")
    ms = [r["notes_ms"] for r in rows if r["notes_ms"]]
    use = [r["notes_usage"] for r in rows]
    lines += ["", f"Time of the notes call: p50 {np.percentile(ms, 50):.0f} ms, p95 {np.percentile(ms, 95):.0f} ms; tokens "
              f"{mean([u['prompt_tokens'] for u in use]):.0f} in, {mean([u['completion_tokens'] for u in use]):.0f} out."]  # fmt: skip
    if (path := folder / f"app.{half}.jsonl").exists():
        got = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
        lines += ["", "## The app before and after", "", RIGHT, "",
                  "| Kind | n | Right before | Right after | Starts the plan over, before / after | Old brand or appliance, before / after "
                  "| Handed over, before / after | LLM calls per turn, before / after |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for k in (*kinds, None):
            part = [r for r in got if k in (None, r["kind"])]
            both = lambda f, part=part: " / ".join(
                str(sum(f(r[a]) for r in part)) for a in ("before", "after")
            )
            calls = [mean([r[a]["llm_calls"] + r[a]["searches"] for r in part]) for a in ("before", "after")]
            right = [sum(r[a]["right"] for r in part) for a in ("before", "after")]
            lines.append(f"| {k or 'all'} | {len(part)} | {right[0]} ({right[0] / len(part):.0%}) | {right[1]} ({right[1] / len(part):.0%}) | "
                         f"{both(lambda x: x['repeats'] > 0)} | {both(lambda x: x['stale'])} | "
                         f"{both(lambda x: x['reply'] in ('escalated', 'abstain'))} | {calls[0]:.1f} / {calls[1]:.1f} |")  # fmt: skip
        for name, part in (
            ("all kinds", got),
            (
                "the kinds that need a new answer",
                [r for r in got if r["kind"] in ("device", "brand", "correct", "new")],
            ),
        ):
            d = clustered(
                np.array([float(r["after"]["right"]) - float(r["before"]["right"]) for r in part]),
                [r["query_id"] for r in part],
            )
            lines += ["", "Δ right, {}: {:+.1%} [{:+.1%}, {:+.1%}], p {:.4f}.".format(name, *d)]
    text = "\n".join(lines) + "\n"
    (folder / f"report.{half}.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    {"build": build, "run": run, "app": app, "latency": latency, "report": report}[sys.argv[1]](*sys.argv[2:])
