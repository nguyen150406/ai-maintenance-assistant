# k6-llm-rerank (K6, Claude Haiku 5.5 as a listwise reranker; RQ5, AMA-169)

- Question: K5 showed that the order inside the top 20 is still the main loss. Does an LLM that reads the whole list rank it better than bge-reranker-v2-m3, and at what latency?
- Baseline: `q1-rules` (`current-best`).
- Candidates (Holm across the four):
  - `k6-haiku-n20`: `q1-rules` with Haiku in place of bge on mMiniLM's top 20 (`rerank2: {model: claude-haiku-5-5, top_n: 20, effort: low}`, thinking adaptive).
  - `k6-haiku-n20-nothink`: the same with thinking disabled.
  - `k6-bge-haiku-n10`: `q1-rules` (bge on the top 20), then Haiku on bge's top 10 (`rerank3`).
  - `k6-bge-haiku-n10-nothink`: the same with thinking disabled.
- Reranker (`LLMReranker` in `pipeline/llm.py`): one call per query. The prompt gives the query and the numbered sections (each section's winning chunks, at most 1,200 characters) and asks for the numbers from most to least useful. Repeated or out-of-range numbers are dropped; sections the reply leaves out keep their earlier order after the ranked ones. Replies are cached in `eval/cache/llm` (git-ignored), so reruns are identical.
- Fixed: index `kb-2026-12-10-53593f`, dev; `xl` and `nodiac` variants descriptive.
- Pooling: the top 10 of every run here and in `k6-llm-rerank-latency` (dev, `xl`, `nodiac`); 113 new pairs labelled by Claude with the dev rules and without seeing the runs (6 grade 2, 13 grade 1, 94 grade 0). judged@10 = 1.000 for every run. Qrels `d92a3874` (5,001 pairs); `q1-rules` is 0.6805 on them (0.6811 before).
- Latency: `eval/results/k6-llm-rerank-latency/`. `--latency --device mps`, rerank caches off, live API calls, Apple M4, run alone, one system after the other.
- Decision rule: Holm p < 0.05, CI excludes 0, p95 ≤ 2 s on the M4 GPU.

## Result (dev, 50 queries, qrels d92a3874)

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | p50 | p95 |
|---|---|---|---|---|---|---|---|---|
| `q1-rules` | 0.681 | | | | | | 1.54 s | 1.84 s |
| `k6-haiku-n20` | 0.774 | +0.093 | [+0.057, +0.134] | 0.0004 | 37/8/5 | 0.054 | 3.65 s | 4.66 s |
| `k6-haiku-n20-nothink` | 0.725 | +0.044 | [+0.007, +0.084] | 0.027 | 29/8/13 | 0.056 | 1.72 s | 3.14 s |
| `k6-bge-haiku-n10` | 0.728 | +0.048 | [+0.031, +0.067] | 0.0004 | 33/14/3 | 0.025 | 4.46 s | 5.61 s |
| `k6-bge-haiku-n10-nothink` | 0.710 | +0.030 | [+0.012, +0.049] | 0.003 | 29/11/10 | 0.026 | 2.81 s | 4.27 s |

By language (descriptive): `en` (8) +0.054 for `k6-haiku-n20` (−0.002 without thinking); `vi+` (29) +0.085; `vi-` (13) +0.136.

Variants (Holm across the four, descriptive):
- `xl`: `k6-haiku-n20` +0.054 (Holm p 0.0006), `k6-bge-haiku-n10` +0.028 (0.0004); the two without thinking are not significant.
- `nodiac` (29 queries): `k6-haiku-n20` +0.078 (0.001), `k6-bge-haiku-n10` +0.048 (0.0004), `k6-bge-haiku-n10-nothink` +0.033 (0.008); `k6-haiku-n20-nothink` is not significant.

- All four candidates pass on quality; none meets the 2 s budget at p95 (the fastest, `k6-haiku-n20-nothink`, is 1.72 s at p50 and 3.14 s at p95).
- **Decision (team, 2026-12-18): `current-best` becomes `k6-haiku-n20`**, the largest single gain since K5 (+0.093). The team chose quality over the 2 s retrieval budget; retrieval is now about 4.7 s at p95. With answers generated with thinking off (p95 4.9 s, `g1-latency`), a turn is about 9.6 s at p95, at the edge of the 10 s turn budget.
- Fallback for the app (added after the decision): `rerank2: {..., timeout: 5, retries: 0, fallback: true}` keeps mMiniLM's order when the call fails or times out, and counts it (`LLMReranker.fallbacks`). Experiments leave it off, so a failed call stops the run. From the client's log of this card's live calls, a Haiku ranking call with thinking takes 2.7 s at p50, 4.0 s at p95, 4.7 s at p99 and 5.3 s at most (407 calls); without thinking 1.0 / 1.7 / 1.9 / 2.1 s (199 calls). A 5 s timeout falls back on fewer than 1% of the queries; a 3 s timeout would fall back on 36%.
- Thinking matters for ranking: turning it off halves the median latency but loses half of the gain, and nothing on English queries.
- Haiku after bge (`rerank3`) gains less than Haiku in place of bge and is slower, because bge's top 10 already fixes the order that Haiku would fix.
- Cost, from the client's usage log (`eval/cache/llm/usage.jsonl`) at Haiku 5.5 prices: median 4,400 prompt tokens per query; about 0.0007 USD per query with thinking (median 450 output tokens) and 0.0005 USD without; 0.39 USD for the 606 calls of this card.
- **Caveats.**
  - Circularity: the dev labels are Claude's and the reranker is Claude. The labels were given without seeing the runs, but the two may share preferences, so the gain may be inflated. Only the test set (members' labels) can confirm it.
  - Repeated calls differ: the live latency run and the cached run of `k6-haiku-n20` scored 0.776 and 0.772 on the earlier qrels.
  - Verification (AMA-71, `pipeline check --verify`): the cached runs here and `k6-llm-rerank-latency/q1-rules` rerun identically from the commit (`../verified.tsv`). The rankings of the four Haiku latency runs come from uncached live calls and are not reproducible (a rerun reorders the same top N; the ranks below N match, which is what is verified for them); what this card cites from them is their latency.
  - The latency includes the API round trip, measured on one connection on one evening (2026-12-18); it depends on the network and the API load.

```bash
cd data
set -a && source ../.env && set +a
S="../eval/systems/q1-rules.yaml ../eval/systems/k6-haiku-n20.yaml ../eval/systems/k6-haiku-n20-nothink.yaml ../eval/systems/k6-bge-haiku-n10.yaml ../eval/systems/k6-bge-haiku-n10-nothink.yaml"
uv run --extra llm python -m pipeline eval --experiment k6-llm-rerank-latency --latency --device mps --version kb-2026-12-10-53593f --system ${=S}
uv run --extra llm python -m pipeline eval --experiment k6-llm-rerank --version kb-2026-12-10-53593f --system ${=S}   # also --variant xl / nodiac
uv run python -m pipeline compare --experiment k6-llm-rerank --baseline q1-rules --by language   # also --variant xl / nodiac
```
