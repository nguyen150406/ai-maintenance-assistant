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
