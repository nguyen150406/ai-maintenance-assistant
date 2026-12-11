# e0-noise (E0, noise floor; RQ1 baselines)

- Question: how large a difference in nDCG@10 can the 50 dev queries detect, and which of the four pooled baselines is the starting point (`eval/systems/current-best.yaml`) for the later experiments?
- Baseline: `bm25-v1`. Candidates: `bm25-syllable-fold`, `dense-e5-small`, `hybrid-e5-small`, the systems that built the first dev pool.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries, no variant), depth 100, harness defaults. Qrels: `data/benchmark/retrieval/qrels/dev.qrels`, built from Claude's labels (evaluation plan 4.4); the blind check of `q-dev-001` to `q-dev-010` is pending, so these numbers are provisional until its kappa is in.
- Primary metric: nDCG@10. Secondary: recall@10, strict recall@10, MRR@10, judged@10; deltas per `language` stratum (descriptive).
- Reported for the noise floor: SD of the per-query difference, MDE = 2.8 · SD(Δ) / √n, width of the 95% bootstrap CI, judged@10.
- Expected effect and why: dense and hybrid above BM25, because 8 queries are English and 13 Vietnamese queries have no diacritics, which exact-match BM25 with `v1` cannot bridge; MDE around 0.04–0.08 (eval README). Disclosure: a sanity check of the same pooled runs against the new qrels was printed when the qrels were built (PR #28), so the order of the four systems was seen before this card.
- Decision rule: Holm p < 0.05 and the CI excludes 0, within the latency budget; else keep the simpler option. `current-best.yaml` takes the best baseline that passes the rule against `bm25-v1`; if none passes, `bm25-v1`.
- Cost: no download (e5-small passage vectors are in the cache; queries are encoded live), no LLM call.
- Result (after the run): see below.
