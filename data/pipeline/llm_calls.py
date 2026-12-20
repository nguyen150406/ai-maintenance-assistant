"""AMA-131, AMA-137: what the Claude calls of an experiment cost, and which calls of a system are already cached.

The client (llm.py) files a call under the hash of its request and logs every live call in eval/cache/llm/usage.jsonl,
a log shared by every experiment. `usage` sums the log lines of a list of cache keys, so a card reports the tokens,
spend and latency of its own calls only.

    python -m pipeline.llm_calls --system ../eval/systems/k6-haiku-n20.yaml [--variant nodiac] [--since 2026-12-19T17]

runs a system on dev with its LLM reranker replaced by a recorder that never calls the API: how many of its calls a
run would read from the cache, how many would be new, and the logged usage of the cached ones (`--since`: also of
those logged from that UTC time on, the calls a card added).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .llm import LLM, claude_body
from .models import CACHE, sha

USD_PER_MTOK = {"claude-haiku-5-5": (0.10, 0.50)}  # input, output
VERSION = "kb-2026-12-10-53593f"


def cache_key(llm: LLM, messages: list[dict], **params) -> str:
    """The key LLM.chat files a Claude call under (tests/test_llm_calls.py checks that the two agree)."""
    body = claude_body(llm.model, messages, llm.effort, dict(params), llm.thinking)
    return sha(json.dumps(body, sort_keys=True, ensure_ascii=False))


def usage(keys: list[str], since: str = "", model: str = "claude-haiku-5-5", log: Path | None = None) -> dict:
    """Tokens, spend and latency of the live calls the log holds for `keys` (the first line of each key), from the
    UTC time `since` on when given. `logged` is below `calls` when some keys were never called or left no line."""
    want, rows = set(keys), {}
    for line in (log or CACHE / "llm" / "usage.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:  # a line another process is still writing
            continue
        if r["key"] in want and r["at"] >= since:
            rows.setdefault(r["key"], r)
    tin = sum(r["usage"]["prompt_tokens"] for r in rows.values())
    tout = sum(r["usage"]["completion_tokens"] for r in rows.values())
    lat = [r["latency_ms"] for r in rows.values() if "latency_ms" in r]
    pin, pout = USD_PER_MTOK[model]
    return {"calls": len(want), "logged": len(rows), "prompt_tokens": tin, "completion_tokens": tout,
            "usd": round((tin * pin + tout * pout) / 1e6, 4),
            "latency_ms": {"p50": round(float(np.percentile(lat, 50))), "p95": round(float(np.percentile(lat, 95))),
                           "max": max(lat)} if lat else None}


class Recorder:
    """Stands in for an LLM: notes the cache key of every call, answers from the cache and never calls the API. A call
    that is not cached gets an empty answer (the listwise reranker then keeps the order it was given)."""

    def __init__(self, llm: LLM):
        self.llm, self.keys, self.new = llm, [], []

    def chat(self, messages: list[dict], **params) -> dict:
        key = cache_key(self.llm, messages, **params)
        self.keys.append(key)
        path = self.llm.cache / key[:2] / f"{key}.json"
        if path.exists():
            return {**json.loads(path.read_text(encoding="utf-8")), "cached": True}
        self.new.append(key)
        return {"content": "", "cached": False}


def dry(system: Path, variant: str | None = None, since: str = "", version: str = VERSION) -> dict:
    from . import benchmark
    from .common import INDEXES
    from .evaluate import System, load_system
    from .llm import LLMReranker
    from .search import Index

    s = System(load_system(system), Index(INDEXES / version))
    recorders = []
    for _, model in s.stages:
        if isinstance(model, LLMReranker):
            model.llm = Recorder(model.llm)
            recorders.append(model.llm)
    for q in benchmark.queries("dev", variant=variant):
        s.run(q)
    keys = [k for r in recorders for k in r.keys]
    new = {k for r in recorders for k in r.new}
    out = {"system": s.cfg["name"], "split": "dev", "variant": variant, "index": version, "calls": len(keys),
           "new": len(new), "usage": usage([k for k in keys if k not in new])}
    if since:
        out["since"] = {"from": since, **usage(keys, since)}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--system", required=True, type=Path)
    ap.add_argument("--variant", choices=["nodiac", "xl"])
    ap.add_argument("--since", default="", help="UTC time, e.g. 2026-12-19T17: also the usage of calls logged from then on")
    ap.add_argument("--out", type=Path, help="also write the report to this file")
    args = ap.parse_args()
    report = json.dumps(dry(args.system, args.variant, args.since), ensure_ascii=False, indent=1)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report + "\n", encoding="utf-8")
    print(report)
