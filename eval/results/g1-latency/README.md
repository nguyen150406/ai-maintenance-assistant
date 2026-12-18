# g1-latency (AMA-167, answer latency of Claude Haiku 5.5: thinking on and off)

- Question: G1's answers take 8–9 s p95, measured with six settings running at once. What is the latency of one setting run alone, and how much does turning thinking off save, at what cost to the counts?
- Fixed: context = the top 5 sections of the `k3-minilm-n50-bigram` run (as in G1; copied to `runs/dev/`), prompt `vi`, effort `low`, `max_tokens` 4,096, dev 50 questions.
- Settings: thinking adaptive (the model default, G1's setting) and `thinking: {type: disabled}` (new `--thinking disabled`; Haiku 5.5 accepts it at effort high or below).
- How: `--live` skips the LLM cache, so every call is made and timed (whole call, network included, from this laptop, 2026-12-18). The two settings ran one after the other; an index build was calling the same API at the same time, but no call needed a retry.
- These answers are not judged; the counts are G1's (no quality metric).

| Thinking | Latency p50 / p95 | Output tokens | Abstained | … with a grade-2 section in context | Answered, no section ≥ 1 in context | Citations | Cited grade 2 / 1 / 0 |
|---|---|---|---|---|---|---|---|
| adaptive (G1 setting, rerun) | 5.5 / 7.7 s | 55.5 k | 13 | 4 | 0 | 163 | 94 / 35 / 34 |
| disabled | 3.4 / 4.9 s | 32.6 k | 8 | 4 | 4 | 164 | 93 / 36 / 35 |

- **Reading: thinking off saves about 2 s at the median and 3 s at p95, and the model abstains less, including where it should not answer.** The 5 fewer abstentions include 4 answers given although no section in the context is relevant (0 with thinking). The citation counts barely change.
- The rerun of G1's own setting abstains on 13 questions instead of 15: Haiku 5.5 takes no temperature, so a live rerun is not identical; differences of a few abstentions between settings are within that noise.
- Neither setting meets a 2 s answer budget for the whole reply. The app should stream the answer (time to first token is what the user waits for), which this run does not measure.
- Next: the members judge the `disabled` sheet with G1's (groundedness of the 4 answers without relevant context in particular); time to first token with streaming.

```bash
cd data   # ANTHROPIC_API_KEY in .env
uv run --extra llm python -m pipeline generate --experiment g1-latency --system k3-minilm-n50-bigram \
    --version kb-2026-12-10-53593f --model claude-haiku-5-5 --prompt vi -k 5 --live   # and --thinking disabled
```
