# e0-noise (E0, noise floor; RQ1 baselines)

- Question: how large a difference in nDCG@10 can the 50 dev queries detect, and which of the four pooled baselines is the starting point (`eval/systems/current-best.yaml`) for the later experiments?
- Baseline: `bm25-v1`. Candidates: `bm25-syllable-fold`, `dense-e5-small`, `hybrid-e5-small`, the systems that built the first dev pool.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries, no variant), depth 100, harness defaults. Qrels: `data/benchmark/retrieval/qrels/dev.qrels`, built from Claude's labels (evaluation plan 4.4); the blind check of `q-dev-001` to `q-dev-010` is pending, so these numbers are provisional until its kappa is in.
- Primary metric: nDCG@10. Secondary: recall@10, strict recall@10, MRR@10, judged@10; deltas per `language` stratum (descriptive).
- Reported for the noise floor: SD of the per-query difference, MDE = 2.8 · SD(Δ) / √n, width of the 95% bootstrap CI, judged@10.
- Expected effect and why: dense and hybrid above BM25, because 8 queries are English and 13 Vietnamese queries have no diacritics, which exact-match BM25 with `v1` cannot bridge; MDE around 0.04–0.08 (eval README). Disclosure: a sanity check of the same pooled runs against the new qrels was printed when the qrels were built (PR #28), so the order of the four systems was seen before this card.
- Decision rule: Holm p < 0.05 and the CI excludes 0, within the latency budget; else keep the simpler option. `current-best.yaml` takes the best baseline that passes the rule against `bm25-v1`; if none passes, `bm25-v1`.
- Cost: no download (e5-small passage vectors are in the cache; queries are encoded live), no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit ac88df1, not dirty; qrels after the R1/R2 pool extension, 3,555 judgments)

| System | nDCG@10 | Δ vs `bm25-v1` | 95% CI | p (Holm) | W/T/L | SD of Δ | MDE | judged@10 |
|---|---|---|---|---|---|---|---|---|
| `bm25-v1` | 0.338 | | | | | | | 1.00 |
| `bm25-syllable-fold` | 0.363 | +0.025 | [−0.037, +0.082] | 0.441 | 23/9/18 | 0.222 | 0.088 | 1.00 |
| `dense-e5-small` | 0.419 | +0.082 | [+0.018, +0.143] | 0.020 | 34/3/13 | 0.225 | 0.089 | 1.00 |
| `hybrid-e5-small` | 0.445 | +0.107 | [+0.041, +0.176] | 0.007 | 32/6/12 | 0.245 | 0.097 | 1.00 |

Full tables: `compare-bm25-v1-ndcg@10-dev-by-language.md`, `summary.csv` (recall@10/100, strict recall@10, MRR@10, P@5, MAP@100).

**Noise floor.** The per-query difference between two systems has an SD of 0.22–0.25 nDCG@10, so with 50 queries the MDE is **0.09–0.10** and the 95% CI reaches about ±0.06–0.07 around the difference. That is above the 0.04–0.08 estimated before any data (eval README, research report). Consequences for every later card:
- A dev difference below about **0.09 nDCG@10** is not a finding on its own. Report it as "not significant" with the MDE, and keep the simpler or cheaper option.
- Compare all variants of one technique in one table so Holm covers them; more variants cost power.
- Per-stratum deltas are descriptive: the strata have 8 (`en`), 13 (`vi-`) and 29 (`vi+`) queries.

**Baselines.** Dense e5-small and the hybrid both beat `bm25-v1` under the decision rule; `bm25-syllable-fold` does not overall, but it is the BM25 that matters for unaccented queries:

| language | n | `bm25-syllable-fold` | `dense-e5-small` | `hybrid-e5-small` |
|---|---|---|---|---|
| `en` | 8 | −0.006 | +0.082 | +0.061 |
| `vi+` | 29 | −0.053 | +0.051 | +0.037 |
| `vi-` | 13 | +0.216 | +0.149 | +0.292 |

Folding gains a lot on queries typed without diacritics and loses some on accented ones: the dual-field analyzer in R1 targets exactly this.

**Decision.** `eval/systems/current-best.yaml` = `hybrid-e5-small`, the best baseline that passes the rule against `bm25-v1` (rule fixed in this card before the run). Hybrid against dense alone was not tested here; R5 (fusion) does that with the R3 embedder. Latency here is in cached mode (p50 ≈ 6.6 ms), not a measurement; K1 measured the same system uncached at 39 ms p50 and 44 ms p95 on a laptop CPU.

**Queries current-best misses** (nDCG@10 = 0 for the hybrid): `q-dev-008` (Samsung fridge OF OF, English), `q-dev-031` (fridge door gives a small shock, English), `q-dev-040` (TV sound delay, no diacritics), `q-dev-047` (air conditioner clanks at night, English). Dense alone finds a relevant section for `q-dev-008` and `q-dev-040` (rank 9 and 8); `q-dev-031` and `q-dev-047` score 0 in all four runs. They go to the KB audit (D1) with the other low scorers, to separate missing content from retrieval failures.

**Caveat.** The qrels are Claude's labels; these numbers are provisional until the blind-check kappa on `q-dev-001` to `q-dev-010` is in. If it is below 0.6, the labels are reviewed and this experiment is rescored from the cache (same runs, new qrels).
