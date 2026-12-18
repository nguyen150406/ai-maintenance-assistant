"""AMA-30: LLM calls for experiments (translation, rewriting, contextual chunk headers, answers, judging).

Two providers behind one `chat`: Claude models (`claude-*`) through the Anthropic SDK (optional extra `llm`), and any
OpenAI-compatible chat endpoint (Groq by default) at temperature 0. Claude Haiku 5.5 rejects sampling parameters, so
Claude requests send none and set the effort instead. A disk cache keyed by the full request means a rerun costs
nothing and returns the same text. Rate limits (HTTP 429) are retried with the server's Retry-After or
exponential backoff. Every live call is logged with its token usage and the rate-limit headers, which is how the team
learns the real free-tier limits. The API key comes from the environment or the repository's .env file and is
never written anywhere.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .common import DATA
from .models import CACHE, sha

GROQ = "https://api.groq.com/openai/v1"
RETRY = {429, 500, 502, 503, 504}


def api_key(name: str, env_file: Path = DATA.parent / ".env") -> str | None:
    if os.environ.get(name):
        return os.environ[name]
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip("'\"")
    return None


def http(url: str, body: dict, key: str) -> tuple[int, dict, dict | str]:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read().decode(errors="replace")


def claude_body(model: str, messages: list[dict], effort: str | None, params: dict, thinking: str | None = None) -> dict:
    """Messages API request: system turns go to the top-level `system`; no temperature (Haiku 5.5 returns 400)."""
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    body: dict[str, Any] = {"model": model, "max_tokens": params.pop("max_tokens", 4096),
                            "messages": [{"role": m["role"], "content": m["content"]}
                                         for m in messages if m["role"] != "system"], **params}
    if system:
        body["system"] = system
    if effort:
        body["output_config"] = {"effort": effort}
    if thinking:  # "disabled": Haiku 5.5 accepts it at effort high or below
        body["thinking"] = {"type": thinking}
    return body


class LLM:
    def __init__(self, model: str, base_url: str = GROQ, key_name: str | None = None,
                 cache: Path | None = CACHE / "llm", transport=http, sleep=time.sleep, max_retries: int = 6,
                 effort: str | None = "low", client=None, thinking: str | None = None, timeout: float = 120):
        self.claude = model.startswith("claude-")
        self.model, self.url = model, base_url.rstrip("/") + "/chat/completions"
        self.key_name = key_name or ("ANTHROPIC_API_KEY" if self.claude else "GROQ_API_KEY")
        self.cache, self.transport, self.sleep, self.max_retries = cache, transport, sleep, max_retries
        self.effort, self.client = (effort if self.claude else None), client  # client: tests pass a fake SDK client
        self.thinking = thinking if self.claude else None
        self.timeout = timeout

    def chat(self, messages: list[dict], **params) -> dict:
        """{"content", "model", "usage", "cached", ...}; params go to the API as they are (max_tokens, seed, ...).

        usage is {"prompt_tokens", "completion_tokens"} for both providers; a live call also reports latency_ms."""
        body = (claude_body(self.model, messages, self.effort, dict(params), self.thinking) if self.claude
                else {"model": self.model, "messages": messages, "temperature": 0, **params})
        key = sha(json.dumps(body, sort_keys=True, ensure_ascii=False))
        path = self.cache / key[:2] / f"{key}.json" if self.cache else None
        if path and path.exists():
            return {**json.loads(path.read_text(encoding="utf-8")), "cached": True}
        secret = None if self.client else api_key(self.key_name)
        if not (secret or self.client):
            raise SystemExit(f"{self.key_name} is not set; put it in the environment or in .env (see .env.example)")
        start = time.perf_counter()
        out, headers, attempt = self._claude(body, secret) if self.claude else self._openai(body, secret)
        out["latency_ms"] = round((time.perf_counter() - start) * 1000)
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({**out, "request": body}, ensure_ascii=False), encoding="utf-8")
            with (self.cache / "usage.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps({"at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "key": key,
                                    "model": out["model"], "usage": out["usage"], "attempts": attempt,
                                    "latency_ms": out["latency_ms"],
                                    "limits": {k: v for k, v in headers.items()
                                               if k.startswith(("x-ratelimit", "anthropic-ratelimit"))}})
                        + "\n")
        return {**out, "cached": False}

    def _claude(self, body: dict, secret: str | None) -> tuple[dict, dict, int]:
        if self.client is None:
            import anthropic  # optional extra `llm`

            self.client = anthropic.Anthropic(api_key=secret, max_retries=self.max_retries, timeout=self.timeout)
        try:
            raw = self.client.messages.with_raw_response.create(**body)
        except Exception as e:  # the SDK has already retried 429, 5xx and timeouts
            raise RuntimeError(f"{self.model}: {type(e).__name__}: {str(e)[:300]}") from e
        response = raw.parse()
        refused = response.stop_reason == "refusal"  # recorded, not raised: a refusal is a result of the setting
        text = "" if refused else "".join(b.text for b in response.content if b.type == "text")
        out = {"content": text, "model": response.model, "stop_reason": response.stop_reason,
               "refusal_category": getattr(response.stop_details, "category", None) if refused else None,
               "usage": {"prompt_tokens": response.usage.input_tokens,
                         "completion_tokens": response.usage.output_tokens}}
        return out, {k.lower(): v for k, v in raw.headers.items()}, 1

    def _openai(self, body: dict, secret: str) -> tuple[dict, dict, int]:
        for attempt in range(self.max_retries + 1):
            status, headers, payload = self.transport(self.url, body, secret)
            if status == 200:
                break
            if status in RETRY and attempt < self.max_retries:
                self.sleep(min(float(headers.get("retry-after") or 2 ** attempt), 60))
                continue
            raise RuntimeError(f"{self.model}: HTTP {status}: {str(payload)[:300]}")
        out = {"content": payload["choices"][0]["message"]["content"], "model": payload.get("model", self.model),
               "usage": payload.get("usage", {}), "system_fingerprint": payload.get("system_fingerprint")}
        return out, headers, attempt + 1


RANK_PROMPT = """Question from a home user about a household appliance:
{query}

Passages from the repair knowledge base:
{passages}

Rank the passages by how well they answer the question for the device and brand it names: first the passages that give the cause and the fix or check for this exact problem, last the ones about another device, brand or problem. Reply with the passage numbers only, most relevant first, separated by commas, every number once."""


class LLMReranker:
    """K6: listwise reranking by an LLM. One call per query sees all the passages and returns their order; a number it
    leaves out keeps its place after the ranked ones, in the order it came in.

    For the app, `fallback=True` with a short `timeout` (seconds) and few `retries`: when the call fails or times out,
    the passages keep the previous stage's order and `fallbacks` counts it. Experiments leave it off, so a failed call
    stops the run instead of silently scoring the previous stage."""

    def __init__(self, model: str, effort: str | None = "low", thinking: str | None = None,
                 cache: Path | None = CACHE / "llm", passage_chars: int = 1200, llm: LLM | None = None,
                 timeout: float = 120, retries: int = 6, fallback: bool = False):
        self.llm = llm or LLM(model, effort=effort, thinking=thinking, cache=cache, timeout=timeout,
                              max_retries=retries)
        self.model, self.revision, self.device = model, model, "api"
        self.passage_chars, self.fallback, self.fallbacks = passage_chars, fallback, 0

    def rank(self, query: str, passages: list[str]) -> list[int]:
        block = "\n\n".join(f"[{n}] {' '.join(p.split())[: self.passage_chars]}" for n, p in enumerate(passages, 1))
        try:
            out = self.llm.chat([{"role": "user", "content": RANK_PROMPT.format(query=query, passages=block)}],
                                max_tokens=4096)["content"]
        except Exception:
            if not self.fallback:
                raise
            self.fallbacks += 1
            return list(range(len(passages)))
        order = []
        for n in map(int, re.findall(r"\d+", out)):
            if 1 <= n <= len(passages) and n - 1 not in order:
                order.append(n - 1)
        return order + [i for i in range(len(passages)) if i not in order]
