import json

import pytest

from pipeline.llm import LLM

OK = {"choices": [{"message": {"content": "xin chào"}}], "model": "m-1", "usage": {"total_tokens": 7}}


def test_retries_rate_limits_then_caches(tmp_path, monkeypatch):
    monkeypatch.setenv("AMA_TEST_KEY", "secret")
    calls, waits = [], []

    def transport(url, body, key):
        calls.append(body)
        return (429, {"retry-after": "2"}, "slow down") if len(calls) == 1 else \
            (200, {"x-ratelimit-remaining-requests": "29"}, OK)

    llm = LLM("m", key_name="AMA_TEST_KEY", cache=tmp_path, transport=transport, sleep=waits.append)
    msgs = [{"role": "user", "content": "chào"}]
    first = llm.chat(msgs)
    assert (first["content"], first["cached"], waits, calls[0]["temperature"]) == ("xin chào", False, [2.0], 0)
    assert llm.chat(msgs)["cached"] and len(calls) == 2  # the second call never reaches the API
    log = json.loads((tmp_path / "usage.jsonl").read_text())
    assert log["attempts"] == 2 and log["limits"] == {"x-ratelimit-remaining-requests": "29"}
    assert "secret" not in "".join(p.read_text() for p in tmp_path.rglob("*.json*"))


def test_fails_clearly(tmp_path, monkeypatch):
    monkeypatch.delenv("AMA_TEST_NO_KEY", raising=False)
    with pytest.raises(SystemExit, match="AMA_TEST_NO_KEY"):
        LLM("m", key_name="AMA_TEST_NO_KEY", cache=tmp_path).chat([{"role": "user", "content": "x"}])
    monkeypatch.setenv("AMA_TEST_KEY", "secret")
    bad = LLM("m", key_name="AMA_TEST_KEY", cache=tmp_path, transport=lambda u, b, k: (400, {}, "bad model"))
    with pytest.raises(RuntimeError, match="HTTP 400"):
        bad.chat([{"role": "user", "content": "x"}])


class FakeClaude:
    """Stands in for anthropic.Anthropic: records the request, returns one response object."""

    def __init__(self, stop_reason="end_turn", category=None):
        self.requests, self.stop_reason, self.category = [], stop_reason, category
        self.messages = self
        self.with_raw_response = self

    def create(self, **body):
        self.requests.append(body)
        return self

    def parse(self):
        block = lambda kind, **kw: type("Block", (), {"type": kind, **kw})()
        usage = type("Usage", (), {"input_tokens": 120, "output_tokens": 30})()
        details = type("Details", (), {"category": self.category})() if self.category else None
        return type("Message", (), {"model": "claude-haiku-5-5", "stop_reason": self.stop_reason,
                                    "stop_details": details, "usage": usage,
                                    "content": [block("thinking", thinking=""), block("text", text="Rút điện [1]")]})()

    @property
    def headers(self):
        return {"anthropic-ratelimit-requests-remaining": "49", "request-id": "req_1"}


def test_claude_request_and_usage(tmp_path):
    fake = FakeClaude()
    llm = LLM("claude-haiku-5-5", cache=tmp_path, client=fake)
    out = llm.chat([{"role": "system", "content": "Bạn là trợ lý."}, {"role": "user", "content": "lỗi 5C"}],
                   max_tokens=700)
    body = fake.requests[0]
    assert body == {"model": "claude-haiku-5-5", "max_tokens": 700, "system": "Bạn là trợ lý.",
                    "messages": [{"role": "user", "content": "lỗi 5C"}], "output_config": {"effort": "low"}}
    assert "temperature" not in body  # Haiku 5.5 returns 400 on sampling parameters
    assert (out["content"], out["usage"], out["stop_reason"]) == (
        "Rút điện [1]", {"prompt_tokens": 120, "completion_tokens": 30}, "end_turn")
    assert llm.chat([{"role": "system", "content": "Bạn là trợ lý."}, {"role": "user", "content": "lỗi 5C"}],
                    max_tokens=700)["cached"] and len(fake.requests) == 1
    log = json.loads((tmp_path / "usage.jsonl").read_text())
    assert log["limits"] == {"anthropic-ratelimit-requests-remaining": "49"} and "latency_ms" in log


def test_claude_refusal_is_recorded():
    out = LLM("claude-haiku-5-5", cache=None, client=FakeClaude("refusal", "cyber")).chat(
        [{"role": "user", "content": "x"}])
    assert (out["content"], out["stop_reason"], out["refusal_category"]) == ("", "refusal", "cyber")


def test_claude_thinking_disabled():
    fake = FakeClaude()
    LLM("claude-haiku-5-5", cache=None, client=fake, thinking="disabled").chat([{"role": "user", "content": "x"}])
    assert fake.requests[0]["thinking"] == {"type": "disabled"}
    assert LLM("llama-x", cache=None, thinking="disabled").thinking is None  # Groq: no such field


def test_judge_prompt_reads_as_abstention():
    from pipeline.generate import messages, read

    m = messages("judge", "lỗi 5C", "[1] Máy giặt > 5C\nVệ sinh lưới lọc")
    assert "[SUFFICIENT]" in m[0]["content"] and m[0]["content"].count("\n") == 2  # no empty "always" line
    assert read("[NO_ANSWER]", 1)["abstained"] and not read("[SUFFICIENT]", 1)["abstained"]


def test_llm_reranker_order():
    from pipeline.llm import LLMReranker

    class Fake:
        def __init__(self, reply):
            self.reply, self.prompts = reply, []

        def chat(self, messages, **_):
            self.prompts.append(messages[0]["content"])
            return {"content": self.reply}

    fake = Fake("3, 1, 3, 9")  # a repeat and an unknown number are dropped; 2 and 4 keep their order after
    rr = LLMReranker("claude-haiku-5-5", llm=fake, passage_chars=5)
    assert rr.rank("lỗi 5C", ["aaaaaaaa", "b", "c", "d"]) == [2, 0, 1, 3]
    assert "[1] aaaaa\n" in fake.prompts[0] and "lỗi 5C" in fake.prompts[0]


def test_llm_reranker_fallback():
    import pytest

    from pipeline.llm import LLMReranker

    class Down:
        def chat(self, messages, **_):
            raise RuntimeError("timeout")

    with pytest.raises(RuntimeError):  # experiments: a failed call stops the run
        LLMReranker("claude-haiku-5-5", llm=Down()).rank("q", ["a", "b"])
    rr = LLMReranker("claude-haiku-5-5", llm=Down(), fallback=True)  # app: keep the previous stage's order
    assert rr.rank("q", ["a", "b", "c"]) == [0, 1, 2] and rr.fallbacks == 1
