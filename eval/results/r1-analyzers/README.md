# r1-analyzers (R1, Vietnamese analyzer; RQ1)

- Question: which text analyzer should BM25 use on Vietnamese and English repair queries: syllables or pyvi words, with or without accent folding and stopword removal, or both accent forms fused (dual-field)?
- Baseline: `bm25-v1` (NFC, lower-case, `\w+` syllables).
- Candidates (10, one table so Holm covers all):
  - syllables: `bm25-syllable`, `bm25-syllable-fold`, `bm25-syllable-stop`, `bm25-syllable-fold-stop`
  - pyvi words: `bm25-word`, `bm25-word-fold`, `bm25-word-stop`, `bm25-word-fold-stop`
  - dual-field (RRF k = 60 of the accented and the folded analyzer): `bm25-dual-syllable`, `bm25-dual-word`. The Jira task makes `bm25-dual-word` conditional on word winning; it is registered here up front instead, so no candidate is added after seeing numbers.
- Fixed: index `kb-2026-12-10-53593f`, dev split, k1 = 1.5 and b = 0.75 (the index default; R2 tunes them), depth 100, no filter.
- Primary metric: nDCG@10. Secondary: recall@10, recall@100 (the first stage for fusion and reranking), judged@10. Deltas per `language` stratum (`vi+`, `vi-`, `en`), descriptive.
- Also scored: the `nodiac` variant (the 29 accented dev queries with their diacritics removed, same qrels), the case folding is meant for; compared with the same baseline.
- Expected effect and why: folding helps the 13 unaccented queries and the `nodiac` variant a lot and costs a little on accented queries (seen for `bm25-syllable-fold` in E0: +0.22 on `vi-`, −0.05 on `vi+`); dual-field should keep most of both. Word segmentation may help multi-syllable terms ("máy giặt") but pyvi was trained on news text. Stopwords: small effect. E0 measured MDE ≈ 0.09, so most single differences will not be significant.
- Pooling: `v1`, `syllable+fold` and `word+fold` are pooled. Every other candidate is checked for judged@10 ≥ 0.9; below that, its top 10 is added to the dev pool and the new pairs are labelled by the same rules (Claude, dev only) before its score is trusted.
- Decision rule: Holm p < 0.05 and the CI excludes 0, within the latency budget; else keep the simpler option (order of simplicity: `v1` < `syllable` < `+fold`/`+stop` < `word` < dual-field). The winner goes into the lexical branch of `current-best.yaml` only through R5 (fusion); R2 tunes k1 and b on the 1–2 best analyzers from here.
- Cost: no download, no LLM call; BM25 runs in about a second per system.
- Result (after the run): below.
