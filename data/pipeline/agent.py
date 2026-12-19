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
    asked = []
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
    return {"text": text, "ranked": ranked, "top_score": top, "asked": asked,
            "questions": [QUESTIONS[s][language] for s in asked]}
