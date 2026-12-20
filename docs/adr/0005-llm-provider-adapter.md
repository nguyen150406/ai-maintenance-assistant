# ADR-0005: Provider-agnostic LLM adapter

- **Status:** Proposed
- **Date:** 2026-11-29
- **Jira:** AMA-16 (implemented in AMA-29)
- **Update 2026-12-18:** the LLM is **Claude Haiku 5.5** (`claude-haiku-5-5`, Anthropic API), for generation, reranking and judging; since 2026-12-20 also for OCR (vision). Groq, the baseline below, was the early candidate and is no longer the plan. The adapter design is unchanged: the Anthropic provider is one more class behind the same interface, and an OpenAI-compatible provider stays available.

## Context

RAG generation, clarifying questions and optional query rewriting need an LLM. The provider is not final (requirements §8). Groq has a free tier with low latency but enforces rate limits. Experiments must be reproducible (NFR-05) and CI must run offline.

## Options considered

1. **Call the provider SDK directly from each module:** quick, but provider code spreads everywhere, and switching providers or mocking becomes expensive.
2. **A framework abstraction (LangChain, LlamaIndex):** many providers out of the box, but a large dependency surface, fast-moving APIs, and it hides the prompts we must control and report.
3. **A thin in-house adapter:** one `LLMClient` Protocol (`chat`, `chat_with_tools`), with a Groq implementation, a mock implementation and a response cache.

## Decision

Option 3, in `backend/app/modules/llm/`:
- Interface: messages + optional tool schemas + parameters → response + usage + `cached` flag.
- Groq implementation: timeouts, bounded retries with backoff on 429/5xx, rate limiting.
- Model names are pinned in config (`LLM_MODEL`); "latest" aliases are not allowed.
- Response cache keyed by hash(provider, model, messages, parameters). `LLM_CACHE=read_only` in CI and for reported experiments.
- `MockLLM` returns deterministic fixture responses for tests.
- No provider-specific code outside this module. The API key is read only here.

## Consequences

- Switching provider means adding one adapter class and changing config (AMA-29 acceptance criterion).
- Evaluation reruns are byte-identical when served from the cache. New prompts need a cache refresh, which is recorded in the experiment config.
- Embeddings do not go through this adapter. They run locally (ADR-0006), because the baseline provider is not assumed to offer embeddings.
