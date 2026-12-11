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

## Result (dev 50 queries and `nodiac` 29 queries, harness commit e64b267, not dirty)

All R1 runs, dev and `nodiac`, had their top 10 pooled and labelled before this scoring (552 new pairs together with the R2 grid runs, same rules), instead of only the runs below judged@10 0.9: one labelling pass was cheaper. judged@10 is 1.00 for every run except `syllable-stop` and `word-stop` on `nodiac` (0.97): there `q-dev-029` ("tu lanh keu to") returns a single section, and it is judged.

nDCG@10 against `bm25-v1`, Holm across the 10 candidates in each column. Baseline: 0.338 on dev, 0.199 on `nodiac`, recall@100 0.602.

| System | dev nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | Δ `nodiac` (Holm) | Δ recall@100 (Holm) |
|---|---|---|---|---|---|---|---|
| `bm25-syllable` | 0.330 | −0.008 | [−0.023, +0.000] | 1.000 | 0/49/1 | −0.013 (1.000) | +0.000 (1.000) |
| `bm25-syllable-stop` | 0.324 | −0.013 | [−0.034, +0.003] | 1.000 | 11/27/12 | −0.016 (0.769) | +0.023 (0.107) |
| `bm25-syllable-fold` | 0.363 | +0.025 | [−0.037, +0.082] | 1.000 | 23/9/18 | **+0.211 (0.015)** | **+0.127 (0.030)** |
| `bm25-syllable-fold-stop` | 0.367 | +0.029 | [−0.034, +0.088] | 1.000 | 26/9/15 | **+0.214 (0.015)** | **+0.132 (0.014)** |
| `bm25-word` | 0.324 | −0.014 | [−0.039, +0.008] | 1.000 | 14/19/17 | −0.020 (1.000) | −0.005 (1.000) |
| `bm25-word-stop` | 0.318 | −0.020 | [−0.044, +0.002] | 1.000 | 13/16/21 | −0.025 (0.876) | +0.001 (1.000) |
| `bm25-word-fold` | 0.336 | −0.002 | [−0.067, +0.060] | 1.000 | 21/8/21 | **+0.184 (0.040)** | +0.096 (0.107) |
| `bm25-word-fold-stop` | 0.352 | +0.014 | [−0.049, +0.076] | 1.000 | 21/8/21 | **+0.194 (0.028)** | +0.106 (0.079) |
| `bm25-dual-syllable` | 0.339 | +0.002 | [−0.048, +0.044] | 1.000 | 22/14/14 | **+0.098 (0.015)** | **+0.113 (0.002)** |
| `bm25-dual-word` | 0.317 | −0.021 | [−0.076, +0.026] | 1.000 | 20/9/21 | **+0.105 (0.015)** | +0.090 (0.107) |

Δ dev nDCG@10 by language (descriptive; n = 8 `en`, 29 `vi+`, 13 `vi-`):

| language | syllable-fold | syllable-fold-stop | word-fold | word-fold-stop | dual-syllable | dual-word |
|---|---|---|---|---|---|---|
| `en` | −0.006 | −0.006 | −0.002 | −0.000 | −0.011 | +0.014 |
| `vi+` | −0.053 | −0.050 | −0.100 | −0.076 | −0.051 | −0.084 |
| `vi-` | +0.216 | +0.226 | +0.218 | +0.225 | +0.126 | +0.099 |

Full tables: `compare-bm25-v1-ndcg@10-dev-by-language.md`, `compare-bm25-v1.nodiac-ndcg@10-dev.md`, `compare-bm25-v1-recall@100-dev.md`, `summary.csv`. Latency p50 0.1–0.4 ms (cached mode).

**Findings.**
- Primary metric: no analyzer passes the rule on dev. The largest gain, +0.029 for `syllable-fold-stop`, is a third of its MDE (0.090).
- Accent folding is the only change with a clear effect. On `nodiac` the four folded analyzers gain +0.18 to +0.21 (Holm ≤ 0.04); on the 13 dev queries typed without diacritics they gain +0.22; folded syllables also raise recall@100 by +0.13 (Holm 0.014 and 0.030), the depth fusion and reranking draw from. The cost is on accented queries: −0.05 with syllables, −0.08 to −0.10 with words (descriptive).
- Stopwords make no detectable difference: `syllable-fold-stop` − `syllable-fold` = +0.004 on dev and +0.003 on `nodiac`.
- pyvi words do not beat syllables where it counts: with folding they are lower on the dev mean (0.336–0.352 against 0.363–0.367), on `vi+` and on `nodiac`; only the dual-field form edges its syllable twin on `nodiac` (+0.007) and on `en`. Dropped.
- Dual-field does not keep both forms: on `nodiac` it gets half of the folding gain (+0.10 against +0.21), because the accented field adds noise to the fusion for unaccented queries, and on `vi+` it costs as much as folding (−0.05). Dropped.

**Decision.**
- R1 does not change `current-best.yaml`: as registered, an analyzer enters it only through R5.
- For a BM25-only system the primary rule keeps the simpler `v1`: no dev nDCG@10 difference is detectable. The secondary results registered in this card favour folding (significant on `nodiac` and on recall@100, no detectable cost on dev), so R5 compares `v1` and `syllable+fold` as the lexical branch inside the fusion and decides there. Until then `current-best` keeps `syllable+fold`, as set in E0.
- R2 tunes k1 and b for `syllable+fold` and `syllable+fold+stop`, the two best on dev nDCG@10, `nodiac` and recall@100. Without an R2 difference, `syllable+fold` (simpler) stays.
