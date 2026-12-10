"""AMA-30: LLM calls for experiments (translation, rewriting, contextual chunk headers, answers, judging).

One OpenAI-compatible chat endpoint (Groq by default), temperature 0, and a disk cache keyed by the full request, so
a rerun costs nothing and returns the same text. Rate limits (HTTP 429) are retried with the server's Retry-After or
exponential backoff. Every live call is logged with its token usage and the rate-limit headers, which is how the team
learns the real free-tier limits. The API key comes from the environment or the repository's .env file and is
never written anywhere.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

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


class LLM:
    def __init__(self, model: str, base_url: str = GROQ, key_name: str = "GROQ_API_KEY",
                 cache: Path | None = CACHE / "llm", transport=http, sleep=time.sleep, max_retries: int = 6):
        self.model, self.url, self.key_name = model, base_url.rstrip("/") + "/chat/completions", key_name
        self.cache, self.transport, self.sleep, self.max_retries = cache, transport, sleep, max_retries

    def chat(self, messages: list[dict], **params) -> dict:
        """{"content", "model", "usage", "cached"}; params go to the API as they are (max_tokens, seed, ...)."""
        body = {"model": self.model, "messages": messages, "temperature": 0, **params}
        key = sha(json.dumps(body, sort_keys=True, ensure_ascii=False))
        path = self.cache / key[:2] / f"{key}.json" if self.cache else None
        if path and path.exists():
            return {**json.loads(path.read_text(encoding="utf-8")), "cached": True}
        secret = api_key(self.key_name)
        if not secret:
            raise SystemExit(f"{self.key_name} is not set; put it in the environment or in .env (see .env.example)")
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
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({**out, "request": body}, ensure_ascii=False), encoding="utf-8")
            with (self.cache / "usage.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps({"at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "key": key,
                                    "model": out["model"], "usage": out["usage"], "attempts": attempt + 1,
                                    "limits": {k: v for k, v in headers.items() if k.startswith("x-ratelimit")}})
                        + "\n")
        return {**out, "cached": False}
