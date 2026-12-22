"""Short brand messages without a code, through the real retrieval and prompt: how many answers state a code
that the user never reported (eval/results/g8-unreported-codes)?

cd backend && uv run --extra rag python scripts/unreported_codes.py  # ANTHROPIC_API_KEY and data/indexes
"""

import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, ".")
from app.core.pipeline import detect, steps  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.core.types import Slots  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.retrieval.interface import Filters  # noqa: E402

SAMPLES = 4
MESSAGES = [
    "tủ lạnh lg không lạnh",
    "tủ lạnh máy làm đá của tủ lạnh bị hư nhưng tủ lạnh tôi lại là tủ lạnh LG",
    "tủ lạnh samsung không mát",
    "máy giặt lg không xả nước",
    "máy giặt samsung không vắt",
    "máy lạnh daikin không lạnh",
    "máy lạnh panasonic chảy nước",
    "máy giặt electrolux không mở được cửa",
    "tivi samsung không lên hình",
    "tủ lạnh lg kêu to",
]
state = create_app(Settings(agent_provider="rag", llm_provider="anthropic", database_url="sqlite://")).state
state.retriever.warm()


def found(message):
    slots = state.retriever.understand(message, Slots()).slots
    device = slots.model_dump(include={"category_id", "brand_id", "model_id", "error_code_id"})
    return slots, state.retriever.search(message, Filters(**device), k=10).sections


def codes_in(text):
    return detect.detect(text, state.retriever.vocab)["error_code_ids"]


jobs = [(m, *found(m)) for m in MESSAGES]
jobs = [j for j in jobs for _ in range(SAMPLES)]
with ThreadPoolExecutor(6) as pool:
    made = list(pool.map(lambda j: state.agent.generator.generate_steps(j[0], j[2], j[1], []), jobs))
hits = [
    (m, said[0])
    for (m, *_), r in zip(jobs, made, strict=True)
    if (said := steps.unreported_codes(m, [r.answer, *(s.text for s in r.steps)], codes_in))
]
print(
    f"{len(hits)} of {len(jobs)} answers state an unreported code; steps: {sum(len(r.steps) for r in made)}"
)
for m, sentence in hits:
    print(f"- {m}: {sentence}")
