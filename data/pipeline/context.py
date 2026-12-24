"""A4: the context of every turn after the first one, for the search and for the answer (docs/04-ai/agent-design.md).

The app used to join all the messages of a problem into one text and to search and answer with that. Small talk, a
question about a step, a brand that the user took back and the previous problem all stayed in it. Here one short LLM
call reads the new message against the case notes and returns what the user wants (`kind`) and a clean statement of
the problem. A first message, a new fact and a new problem are answered with the single-turn prompt of steps.py over
that statement; only a question about a step and "I did it all, what else?" need the notes in the answer prompt.

Standard library only: the backend imports this.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from . import steps
from .detect import detect

KINDS = ("new", "fact", "question", "done", "later")
NOTES_SYSTEM = """You keep the case notes of a chat between a home user and an appliance-repair assistant. You never answer the user. From the notes so far, the assistant's last message and the user's new message, reply with one JSON object and nothing else:
{"kind": "new" or "fact" or "question" or "done" or "later", "problem": "...", "question": "..." or null}

"kind" is what the new message does. When several fit, take the first in this order:
- "new": it is a complaint or a request of its own, about another appliance, another fault or another task than the one in the notes, so the old steps do not apply to it.
- "fact": it tells or corrects something about the problem in the notes: the appliance, brand, model, error code, or one more symptom of that same fault.
- "question": it asks about something the assistant said, for example where a part is, how to do a step, how long it takes, or whether it is safe or needed.
- "done": the user did the last step or all steps, says that they did not help, or asks what comes next or what else to try.
- "later": the user has not done the step yet or will do it later, and tells nothing new about the fault.
Small talk around the point does not count: when and where the appliance was bought, the warranty, who is at home and plans for the day are not facts about the fault.

"problem": one line that states the user's current problem and is understood without the chat: the appliance, brand, model and error code if known, then the symptoms or the task. Copy the user's own words and language and change as little as possible. When the user corrects a fact, write only the corrected one. Leave out small talk, what was already done and what the assistant said. Never add a cause, a part or a fact that the user did not state. For "new", state only the new problem and nothing of the old one.

"question": only for the kind "question": what the user asks, as one question that is understood without the chat, naming the part or step and the appliance, in the user's language. Otherwise null."""


@dataclass
class Case:
    """What is known when a new message comes in. Texts are in the user's language."""

    problem: str  # the problem so far, in the user's words
    machine: str = ""  # known appliance, brand and model, by name
    code: str = ""  # known error code, as shown on the display
    answer: str = ""  # the assistant's last direct answer, or its question
    step: str = ""  # the step the user was last shown
    done: list[str] = field(default_factory=list)  # steps done without success
    message: str = ""  # the new message

    def lines(self) -> str:
        fields = [("Appliance", self.machine), ("Error code", self.code), ("Problem", self.problem),
                  ("Steps done without success", "".join(f"\n- {t}" for t in self.done)),
                  ("The assistant's last answer", self.answer), ("The step the user is on", self.step)]
        return "\n".join(f"{name}: {value}" for name, value in fields if value)


def notes_messages(case: Case) -> list[dict]:
    return [{"role": "system", "content": NOTES_SYSTEM},
            {"role": "user", "content": f"Notes so far\n{case.lines()}\n\nThe user's new message: {case.message}"}]


def names_in(text: str, vocab) -> set[str]:
    """Brands, models and codes of a text. A code counts without its brand: the brand may be the fact being corrected."""
    found = detect(text, vocab)
    bare = re.sub("|".join(rf"\b{re.escape(n)}\b" for n in vocab.brands.values()), " ", text, flags=re.IGNORECASE)
    return found["brand_ids"] | found["model_ids"] | {c.rsplit(":", 1)[-1] for c in detect(bare, vocab)["error_code_ids"]}


def parse_notes(raw: str, case: Case, said: str, vocab) -> dict | None:
    """{"kind", "problem", "question"}, or None when the reply cannot be used. `said` is all that the user wrote or
    picked: a brand, model or code that is not in it was made up, and a made-up brand would filter the search. The
    problem stays word for word as it was unless the message brings a fact."""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        data = json.loads(match.group()) if match else None
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or data.get("kind") not in KINDS:
        return None
    text = lambda key: " ".join(data[key].split()) if isinstance(data.get(key), str) else ""
    kind, problem, question = data["kind"], text("problem"), text("question") or None
    known = names_in(said, vocab)
    if kind in ("new", "fact") and (not problem or names_in(problem, vocab) - known):
        return None
    if kind == "question" and (not question or names_in(question, vocab) - known):
        return None
    return {"kind": kind, "problem": problem if kind in ("new", "fact") else case.problem,
            "question": question if kind == "question" else None}


ASK = {
    "question": "The user asks about what you said. Answer exactly that in \"answer\" and leave \"steps\" empty. When it is work "
                "that is not for a home user, say that a technician has to do it and do not explain how. When you do not "
                "find it, begin with \"{unknown}\" and add what is known about this step if it helps. Speak as the assistant "
                "that gave the step: never write \"the passages\", \"passage 1\", \"tài liệu\" or \"các hướng dẫn hiện có\".",
    "done": "The user did the steps listed as done and the problem is still there. Give the causes and steps that are left, "
            "the most likely first. Never give a done step again, not even in other words. When only a technician can go "
            "on, give that as the one step. When nothing at all is left, set \"answerable\" to false.",
}
UNKNOWN = {"vi": "Mình chưa có hướng dẫn cho chi tiết này.", "en": "I have no instructions for that detail."}


def answer_messages(case: Case, kind: str, passages: str, lang: str, question: str | None = None) -> list[dict]:
    """The prompt of steps.py; for the kinds of ASK with the notes as labelled fields. `case` is up to date."""
    if kind not in ASK:
        return steps.messages(case.problem, passages, lang)
    system, user = steps.messages("", passages, lang)
    head, tail = user["content"].split("Question: ", 1)
    shown = case if kind == "question" else Case(case.problem, case.machine, case.code, done=case.done)
    ask = question or case.message if kind == "question" else case.problem
    return [system, {"role": "user", "content": f"{head}Case notes\n{shown.lines()}\n\nQuestion: {ask}\n"
                                                f"{ASK[kind].replace('{unknown}', UNKNOWN[lang])}{tail}"}]
