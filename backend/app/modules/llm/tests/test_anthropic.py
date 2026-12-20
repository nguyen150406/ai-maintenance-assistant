"""Offline tests for the Anthropic adapter: a fake SDK client, no network, no API key."""

from types import SimpleNamespace as NS

import anthropic
import httpx
import pytest

from app.modules.llm.interface import ChatRequest, LlmError, LlmUnavailable, Message, ToolCall, ToolSpec
from app.modules.llm.providers.anthropic import AnthropicClient
from app.modules.llm.service import CachedLlmClient, LlmConfig, build_llm_client


def reply(*blocks, stop_reason="end_turn", stop_details=None, usage=(12, 5)):
    return NS(
        content=list(blocks),
        model="claude-haiku-5-5",
        stop_reason=stop_reason,
        stop_details=stop_details,
        usage=NS(input_tokens=usage[0], output_tokens=usage[1]),
    )


def text(t):
    return NS(type="text", text=t)


class FakeSdk:
    """Stands in for `anthropic.Anthropic`: records kwargs, returns or raises `result`."""

    def __init__(self, result):
        self.result, self.calls = result, []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def client(result, **kw):
    sdk = FakeSdk(result)
    return AnthropicClient(api_key="k", client=sdk, **kw), sdk


def req(*messages, **kw):
    return ChatRequest(purpose="test", messages=list(messages), **kw)


USER = Message(role="user", content="Máy giặt không vắt")


def test_basic_request_and_usage():
    c, sdk = client(reply(NS(type="thinking", thinking="..."), text("Trải đều đồ [c1]")))
    res = c.chat(
        req(
            Message(role="system", content="Rule A"),
            USER,
            Message(role="system", content="Rule B"),
            temperature=0.7,
        )
    )
    assert res.content == "Trải đều đồ [c1]" and res.model == "claude-haiku-5-5"
    assert res.usage.prompt_tokens == 12 and res.usage.completion_tokens == 5
    sent = sdk.calls[0]
    assert sent["system"] == "Rule A\n\nRule B"
    assert sent["messages"] == [{"role": "user", "content": "Máy giặt không vắt"}]
    assert sent["output_config"] == {"effort": "low"} and sent["max_tokens"] == 1024
    assert not {"temperature", "top_p", "top_k", "thinking", "tools", "tool_choice"} & sent.keys()


def test_tool_mapping_round_trip():
    c, sdk = client(
        reply(
            text("Tra cứu"),
            NS(type="tool_use", id="tu_2", name="search", input={"q": "5C"}),
            stop_reason="tool_use",
        )
    )
    res = c.chat(
        req(
            USER,
            Message(
                role="assistant",
                content="Checking",
                tool_calls=[
                    ToolCall(id="tu_0", name="search", arguments={"q": "a"}),
                    ToolCall(id="tu_1", name="search", arguments={"q": "b"}),
                ],
            ),
            Message(role="tool", content="[]", tool_call_id="tu_0"),
            Message(role="tool", content="[1]", tool_call_id="tu_1"),
            tools=[ToolSpec(name="search", description="KB search", parameters={"type": "object"})],
        )
    )
    assert res.tool_calls == [ToolCall(id="tu_2", name="search", arguments={"q": "5C"})]
    assert res.content == "Tra cứu"
    sent = sdk.calls[0]
    assert sent["tools"] == [
        {"name": "search", "description": "KB search", "input_schema": {"type": "object"}}
    ]
    assert sent["tool_choice"] == {"type": "auto"}
    assert sent["messages"][1] == {
        "role": "assistant",
        "content": [
            {"type": "text", "text": "Checking"},
            {"type": "tool_use", "id": "tu_0", "name": "search", "input": {"q": "a"}},
            {"type": "tool_use", "id": "tu_1", "name": "search", "input": {"q": "b"}},
        ],
    }
    assert sent["messages"][2] == {  # both results in ONE user message
        "role": "user",
        "content": [
            {"type": "tool_result", "tool_use_id": "tu_0", "content": "[]"},
            {"type": "tool_result", "tool_use_id": "tu_1", "content": "[1]"},
        ],
    }
    assert len(sent["messages"]) == 3


def test_assistant_last_is_rejected_before_the_network():
    c, sdk = client(reply(text("x")))
    with pytest.raises(LlmError):
        c.chat(req(USER, Message(role="assistant", content="{")))
    assert sdk.calls == []


def test_json_format_strips_fences():
    c, sdk = client(reply(text('```json\n{"a": 1}\n```')))
    res = c.chat(req(USER, response_format="json"))
    assert res.content == '{"a": 1}'
    assert "JSON" in sdk.calls[0]["system"]
    bad, _ = client(reply(text("Sure! Here it is")))
    with pytest.raises(LlmError):
        bad.chat(req(USER, response_format="json"))


def test_refusal_is_llm_error():
    c, _ = client(reply(stop_reason="refusal", stop_details=NS(type="refusal", category="cyber")))
    with pytest.raises(LlmError, match="cyber") as e:
        c.chat(req(USER))
    assert not isinstance(e.value, LlmUnavailable)


REQUEST = httpx.Request("POST", "https://api.anthropic.test/v1/messages")


def _status(cls, code):
    return cls("boom", response=httpx.Response(code, request=REQUEST), body=None)


@pytest.mark.parametrize(
    "exc, unavailable",
    [
        (_status(anthropic.BadRequestError, 400), False),
        (_status(anthropic.AuthenticationError, 401), False),
        (_status(anthropic.PermissionDeniedError, 403), False),
        (_status(anthropic.NotFoundError, 404), False),
        (_status(anthropic.RateLimitError, 429), True),
        (_status(anthropic.InternalServerError, 500), True),
        (_status(anthropic.APIStatusError, 529), True),  # overloaded
        (anthropic.APITimeoutError(request=REQUEST), True),
        (anthropic.APIConnectionError(request=REQUEST), True),
    ],
)
def test_error_mapping(exc, unavailable):
    c, _ = client(exc)
    with pytest.raises(LlmError if not unavailable else LlmUnavailable) as e:
        c.chat(req(USER))
    assert isinstance(e.value, LlmUnavailable) is unavailable


def test_build_anthropic_client():
    llm = build_llm_client(LlmConfig(provider="anthropic", api_key="k", effort="medium"))
    assert isinstance(llm, CachedLlmClient) and llm.provider == "anthropic"
    assert llm.inner.model == "claude-haiku-5-5" and llm.inner.effort == "medium"
    assert llm.model == "claude-haiku-5-5:effort=medium"  # effort is part of the cache key
    with pytest.raises(LlmError):
        build_llm_client(LlmConfig(provider="anthropic"))  # no key
