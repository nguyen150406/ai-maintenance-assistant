"""First turn of the real agent on the 50 dev queries: kind of reply and time (eval/results/g7-steps).

cd backend && uv run --extra rag python scripts/agent_dev.py  # needs ANTHROPIC_API_KEY and data/indexes
"""

import collections
import json
import platform
import sys
import time

sys.path.insert(0, ".")
from app.core.settings import REPO_ROOT, Settings  # noqa: E402
from app.core.types import Slots  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.agent.interface import SessionState, TurnRequest  # noqa: E402

app = create_app(Settings(agent_provider="rag", llm_provider="anthropic", database_url="sqlite://"))
start = time.perf_counter()
app.state.retriever.warm()
warm = time.perf_counter() - start
rows, seconds = [], []
for line in (REPO_ROOT / "data/benchmark/retrieval/dev.jsonl").read_text(encoding="utf-8").splitlines():
    q = json.loads(line)
    state = SessionState(session_id="s", fsm_state="IDENTIFY", slots=Slots(), history=[], agent_memory={})
    start = time.perf_counter()
    result = app.state.agent.handle_turn(state, TurnRequest(message=q["text"]))
    took = time.perf_counter() - start
    reply = result.reply
    reason = reply.escalation.reason if reply.escalation else None
    rows.append({"query_id": q["query_id"], "kind": reply.kind, "reason": reason, "degraded": reply.degraded})
    if result.llm_calls:
        seconds.append(took)
    print(q["query_id"], reply.kind, reason or "", f"{took:.1f}s", flush=True)
seconds.sort()
record = {
    "split": "dev",
    "machine": platform.platform(),
    "warm_start_s": round(warm, 1),
    "kinds": dict(collections.Counter(r["kind"] for r in rows)),
    "degraded_replies": sum(bool(r["degraded"]) for r in rows),
    "turns_with_llm": len(seconds),
    "turn_s": {
        "p50": round(seconds[len(seconds) // 2], 1),
        "p95": round(seconds[int(len(seconds) * 0.95)], 1),
        "max": round(seconds[-1], 1),
    },
    "queries": rows,
}
out = REPO_ROOT / "eval/results/g7-steps/agent.dev.json"
out.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in record.items() if k != "queries"}, indent=1))
