import json

from pipeline.llm import LLM
from pipeline.llm_calls import Recorder, cache_key, usage

from .test_llm import FakeClaude


def test_recorder_reads_the_cache_and_usage_sums_only_its_keys(tmp_path):
    fake = FakeClaude()
    llm = LLM("claude-haiku-5-5", cache=tmp_path, client=fake, thinking="disabled")
    old, new = [{"role": "user", "content": "lỗi 5C"}], [{"role": "user", "content": "lỗi 0E"}]
    llm.chat(old, max_tokens=200)
    key = cache_key(llm, old, max_tokens=200)
    assert (tmp_path / key[:2] / f"{key}.json").exists()  # the key LLM.chat filed the call under

    rec = Recorder(llm)
    assert rec.chat(old, max_tokens=200)["content"] == "Rút điện [1]"
    assert rec.chat(new, max_tokens=200) == {"content": "", "cached": False}
    assert (rec.keys[0], rec.new, len(fake.requests)) == (key, [rec.keys[1]], 1)  # the new call never reached the API

    log = tmp_path / "usage.jsonl"
    with log.open("a", encoding="utf-8") as f:  # another experiment's call, and a line still being written
        f.write(json.dumps({"at": "2026-12-01T00:00:00+00:00", "key": "other", "usage": {
            "prompt_tokens": 9000, "completion_tokens": 900}}) + "\n" + '{"at": "2026')
    u = usage(rec.keys, log=log)
    assert (u["calls"], u["logged"], u["prompt_tokens"], u["completion_tokens"]) == (2, 1, 120, 30)
    assert u["usd"] == round((120 * 0.10 + 30 * 0.50) / 1e6, 4) and u["latency_ms"]["max"] >= 0
    assert usage(rec.keys, since="2999", log=log)["logged"] == 0
