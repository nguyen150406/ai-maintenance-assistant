"""Offline tests for the llm module: no network, no API key (AMA-29 acceptance criteria)."""

import json

import httpx
import pytest

from app.modules.llm.interface import (
    ChatRequest,
    LlmCacheMiss,
    LlmError,
    LlmUnavailable,
    Message,
    ToolCall,
    ToolSpec,
)
from app.modules.llm.mock import MockLlmClient
from app.modules.llm.providers.openai_compat import OpenAICompatClient, _backoff
from app.modules.llm.service import CachedLlmClient, LlmConfig, build_llm_client, cache_key

REQ = ChatRequest(messages=[Message(role="user", content="Máy giặt không vắt")], purpose="rag.generate")

OK_BODY = {
    "model": "pinned-model",
    "choices": [{"message": {"role": "assistant", "content": "Trải đều đồ [c1]"}}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 5},
}


def provider(handler, max_retries=2):
    """OpenAICompatClient on a fake transport; records sleeps instead of sleeping."""
    sleeps: list[float] = []
    http = httpx.Client(base_url="https://llm.test/v1", transport=httpx.MockTransport(handler))
    client = OpenAICompatClient(
        base_url="unused",
        api_key="k",
        model="pinned-model",
        max_retries=max_retries,
        http=http,
        sleep=sleeps.append,
    )
    return client, sleeps


def test_success_maps_wire_format():
    seen = {}

    def handler(r: httpx.Request):
        seen["body"] = json.loads(r.content)
        seen["auth"] = r.headers["authorization"]
        return httpx.Response(200, json=OK_BODY)

    client, _ = provider(handler)
    res = client.chat(REQ.model_copy(update={"response_format": "json"}))
    assert res.content == "Trải đều đồ [c1]" and res.model == "pinned-model"
    assert res.usage.prompt_tokens == 12 and not res.cache_hit
    assert seen["auth"] == "Bearer k"
    assert seen["body"]["model"] == "pinned-model" and seen["body"]["temperature"] == 0.0
    assert seen["body"]["response_format"] == {"type": "json_object"}


def test_tool_calls_round_trip():
    tool_body = {
        "choices": [
            {
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {"name": "search", "arguments": '{"query": "5C"}'},
                        }
                    ],
                }
            }
        ]
    }
    seen = {}

    def handler(r):
        seen["body"] = json.loads(r.content)
        return httpx.Response(200, json=tool_body)

    client, _ = provider(handler)
    req = ChatRequest(
        purpose="agent.tools",
        tools=[ToolSpec(name="search", description="KB search", parameters={"type": "object"})],
        messages=[
            Message(role="user", content="mã 5C"),
            Message(
                role="assistant", content="", tool_calls=[ToolCall(id="c0", name="search", arguments={})]
            ),
            Message(role="tool", content="[]", tool_call_id="c0"),
        ],
    )
    res = client.chat(req)
    assert res.tool_calls == [ToolCall(id="call_1", name="search", arguments={"query": "5C"})]
    assert res.content == ""
    sent = seen["body"]
    assert sent["tools"][0] == {
        "type": "function",
        "function": {"name": "search", "description": "KB search", "parameters": {"type": "object"}},
    }
    assert sent["messages"][1]["tool_calls"][0]["function"] == {"name": "search", "arguments": "{}"}
    assert sent["messages"][2]["tool_call_id"] == "c0"


def test_rate_limit_retries_with_retry_after():
    responses = iter([httpx.Response(429, headers={"retry-after": "3"}), httpx.Response(200, json=OK_BODY)])
    client, sleeps = provider(lambda r: next(responses))
    assert client.chat(REQ).content == "Trải đều đồ [c1]"
    assert sleeps == [3.0]


def test_server_errors_exhaust_retries():
    calls = []

    def handler(r):
        calls.append(1)
        return httpx.Response(503)

    client, sleeps = provider(handler, max_retries=2)
    with pytest.raises(LlmUnavailable):
        client.chat(REQ)
    assert len(calls) == 3 and sleeps == [1.0, 2.0]


def test_timeout_is_retried_then_unavailable():
    def handler(r):
        raise httpx.ReadTimeout("slow", request=r)

    client, sleeps = provider(handler, max_retries=1)
    with pytest.raises(LlmUnavailable):
        client.chat(REQ)
    assert sleeps == [1.0]


def test_client_error_is_not_retried():
    client, sleeps = provider(lambda r: httpx.Response(401, json={"error": "bad key"}))
    with pytest.raises(LlmError) as e:
        client.chat(REQ)
    assert not isinstance(e.value, LlmUnavailable) and sleeps == []


def test_unparsable_response():
    client, _ = provider(lambda r: httpx.Response(200, json={"choices": []}))
    with pytest.raises(LlmError):
        client.chat(REQ)


def test_backoff():
    assert _backoff(0, None) == 1.0 and _backoff(3, None) == 8.0 and _backoff(10, None) == 30.0
    assert _backoff(0, "120") == 30.0
    assert _backoff(0, "Wed, 01 Jan 2020 00:00:00 GMT") == 0.0  # date in the past


def test_cache_makes_reruns_deterministic_and_offline(tmp_path):
    calls = []

    def handler(r):
        calls.append(1)
        return httpx.Response(200, json=OK_BODY)

    inner, _ = provider(handler)
    rw = CachedLlmClient(inner, provider="groq", model="pinned-model", mode="read_write", cache_dir=tmp_path)
    first = rw.chat(REQ)
    second = rw.chat(REQ)
    assert len(calls) == 1 and not first.cache_hit and second.cache_hit
    assert second.content == first.content and second.usage == first.usage

    offline = MockLlmClient()  # would answer differently if it were ever called
    ro = CachedLlmClient(offline, provider="groq", model="pinned-model", mode="read_only", cache_dir=tmp_path)
    assert ro.chat(REQ).content == first.content and offline.calls == []
    with pytest.raises(LlmCacheMiss):
        ro.chat(REQ.model_copy(update={"temperature": 0.7}))


def test_cache_key():
    other_purpose = REQ.model_copy(update={"purpose": "eval"})
    assert cache_key("groq", "m", REQ) == cache_key("groq", "m", other_purpose)
    assert cache_key("groq", "m", REQ) != cache_key("groq", "m2", REQ)
    assert cache_key("groq", "m", REQ) != cache_key("openai_compat", "m", REQ)


def test_mock_client():
    mock = MockLlmClient({"agent.question": "Lồng giặt có bị lệch đồ không?"})
    assert mock.chat(REQ.model_copy(update={"purpose": "agent.question"})).content.startswith("Lồng")
    assert mock.chat(REQ).content == "[mock llm: rag.generate]"
    assert len(mock.calls) == 2


def test_build_llm_client():
    assert isinstance(build_llm_client(LlmConfig()), MockLlmClient)
    groq = build_llm_client(LlmConfig(provider="groq", model="pinned-model", api_key="k"))
    assert isinstance(groq, CachedLlmClient) and groq.provider == "groq"
    with pytest.raises(LlmError):
        build_llm_client(LlmConfig(provider="groq", model="pinned-model"))  # no key
    with pytest.raises(LlmError):
        build_llm_client(LlmConfig(provider="groq", api_key="k"))  # model not pinned
    with pytest.raises(LlmError):
        build_llm_client(LlmConfig(provider="openai_compat", model="m"))  # no base URL
    with pytest.raises(LlmError):
        build_llm_client(LlmConfig(provider="nope", model="m", api_key="k"))
