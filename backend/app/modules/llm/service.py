"""LLM client construction and the response cache (module-interfaces.md §8).

`build_llm_client(config)` is the only constructor other code uses. Swapping provider
= config (`LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`) + at most one adapter class.
`LLM_PROVIDER=anthropic` uses the Messages API adapter (not OpenAI-compatible, so not in PROVIDERS).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from app.modules.llm.interface import ChatRequest, ChatResponse, LlmCacheMiss, LlmClient, LlmError
from app.modules.llm.mock import MockLlmClient
from app.modules.llm.providers.anthropic import DEFAULT_MODEL as ANTHROPIC_DEFAULT_MODEL
from app.modules.llm.providers.anthropic import AnthropicClient, Effort
from app.modules.llm.providers.openai_compat import OpenAICompatClient

log = logging.getLogger(__name__)

# provider name -> default base URL. "openai_compat" needs LLM_BASE_URL (e.g. a local llama-server).
PROVIDERS: dict[str, str | None] = {
    "groq": "https://api.groq.com/openai/v1",
    "openai_compat": None,
}

CacheMode = Literal["off", "read_write", "read_only"]


class LlmConfig(BaseModel):
    """Built from the app Settings (core/settings.py, AMA-28); this module never reads os.environ."""

    provider: str = "mock"
    model: str = ""
    api_key: str = ""
    base_url: str | None = None
    timeout_s: float = 20.0
    max_retries: int = 2
    effort: Effort = "low"  # LLM_EFFORT; anthropic only (Claude's output_config.effort)
    thinking: bool = True  # LLM_THINKING; anthropic only
    cache: CacheMode = "off"
    cache_dir: Path = Path("eval/cache/llm")


def build_llm_client(config: LlmConfig) -> LlmClient:
    if config.provider == "mock":
        return MockLlmClient()
    if config.provider == "anthropic":
        model = config.model or ANTHROPIC_DEFAULT_MODEL
        inner = AnthropicClient(
            api_key=config.api_key,
            model=model,
            effort=config.effort,
            timeout_s=config.timeout_s,
            max_retries=config.max_retries,
            thinking=config.thinking,
        )
        # Effort and thinking change the answer, so they are part of the cache key (via the model string).
        return CachedLlmClient(
            inner,
            provider="anthropic",
            model=f"{model}:effort={config.effort}" + ("" if config.thinking else ":nothink"),
            mode=config.cache,
            cache_dir=config.cache_dir,
        )
    if config.provider not in PROVIDERS:
        raise LlmError(
            f"unknown LLM_PROVIDER {config.provider!r}; known: mock, anthropic, {', '.join(PROVIDERS)}"
        )
    base_url = config.base_url or PROVIDERS[config.provider]
    if not base_url:
        raise LlmError(f"LLM_BASE_URL is required for provider {config.provider!r}")
    inner = OpenAICompatClient(
        base_url=base_url,
        api_key=config.api_key or ("none" if config.provider == "openai_compat" else ""),
        model=config.model,
        timeout_s=config.timeout_s,
        max_retries=config.max_retries,
    )
    return CachedLlmClient(
        inner, provider=config.provider, model=config.model, mode=config.cache, cache_dir=config.cache_dir
    )


class CachedLlmClient:
    """Wraps a provider client. In `read_only` mode it never touches the network (NFR-05)."""

    def __init__(self, inner: LlmClient, *, provider: str, model: str, mode: CacheMode, cache_dir: Path):
        self.inner, self.provider, self.model, self.mode = inner, provider, model, mode
        self.cache_dir = Path(cache_dir)

    def chat(self, request: ChatRequest) -> ChatResponse:
        if self.mode == "off":
            return self._log(request, self.inner.chat(request))
        key = cache_key(self.provider, self.model, request)
        path = self.cache_dir / key[:2] / f"{key}.json"
        if path.exists():
            cached = ChatResponse.model_validate_json(path.read_text(encoding="utf-8"))
            return self._log(request, cached.model_copy(update={"cache_hit": True, "latency_ms": 0}))
        if self.mode == "read_only":
            raise LlmCacheMiss(f"no cached response for {request.purpose} (key {key[:12]})")
        response = self.inner.chat(request)
        _atomic_write(path, response.model_dump_json(exclude={"latency_ms", "cache_hit"}))
        return self._log(request, response)

    def _log(self, request: ChatRequest, response: ChatResponse) -> ChatResponse:
        # Metadata only: prompts and answers are never logged (system-design.md §7).
        log.info(
            "llm.chat",
            extra={
                "purpose": request.purpose,
                "model": response.model,
                "latency_ms": response.latency_ms,
                "cache_hit": response.cache_hit,
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
            },
        )
        return response


def cache_key(provider: str, model: str, request: ChatRequest) -> str:
    """sha256 over everything that changes the answer. `purpose` is excluded on purpose."""
    material = {
        "provider": provider,
        "model": model,
        **request.model_dump(
            mode="json", include={"messages", "tools", "response_format", "temperature", "max_tokens"}
        ),
    }
    blob = json.dumps(material, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
