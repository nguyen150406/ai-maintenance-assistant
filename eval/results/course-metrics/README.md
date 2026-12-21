# course-metrics (AMA-170): MAP, P, R and F1 on our corpus for the systems of the course report

**Why:** the course requires MAP, P, R and F1 on our corpus as well as on Cranfield. The harness had MAP@100, P@5 and recall; this folder rescores the main systems with the added P@10, F1@10, P@100 and F1@100. It is a rescoring of known systems, not a new experiment. Decisions stay in their own cards (R1, R2, R3, R5, G5, K6).

- **Fixed:** index `kb-2026-12-10-53593f`, dev split (50 queries), qrels `d92a3874` (**Claude's labels**, not yet checked by a member), top 100 sections per query.
- **Definitions:** relevant = grade ≥ 1. MAP@100 is AP over the retrieved list. P/F1@100 are set precision and F1 of the whole list (100 sections, fewer when a filter removes more). P/F1@10 are over the first 10.
- **Systems:** the term choices of R1 under BM25; TF-IDF against BM25 with the same terms (`syllable+fold`, and `word+fold`, new here); e5; the hybrid; current-best without and with its Haiku stage.
- **LLM:** Haiku's reranks come from the cache; no paid call.
- **Commit:** 602261e, clean tree; the `nodiac` runs at abe59fe, clean tree.
- **Commands:** `pipeline eval --experiment course-metrics …`, then `pipeline compare` with `--metric map@100`, `f1@10` or `ndcg@10`.

## Results

| System | MAP@100 | P@10 | R@10 | F1@10 | P@100 | R@100 | F1@100 | P@5 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|---|---|---|---|---|
| `bm25-v1` | 0.273 | 0.304 | 0.204 | 0.203 | 0.104 | 0.548 | 0.163 | 0.360 | 0.330 | 0.590 |
| `bm25-syllable` | 0.266 | 0.302 | 0.197 | 0.200 | 0.104 | 0.548 | 0.163 | 0.356 | 0.324 | 0.590 |
| **`bm25-syllable-fold`** | **0.286** | **0.348** | **0.220** | **0.228** | **0.122** | **0.655** | **0.192** | **0.384** | **0.352** | **0.628** |
| `bm25-word` | 0.258 | 0.304 | 0.200 | 0.202 | 0.104 | 0.553 | 0.163 | 0.352 | 0.318 | 0.540 |
| `bm25-word-fold` | 0.256 | 0.328 | 0.202 | 0.211 | 0.118 | 0.633 | 0.185 | 0.356 | 0.326 | 0.574 |
| `tfidf-syllable-fold` | 0.246 | 0.306 | 0.193 | 0.200 | 0.118 | 0.632 | 0.186 | 0.328 | 0.295 | 0.579 |
| `tfidf-word-fold` | 0.226 | 0.316 | 0.200 | 0.208 | 0.115 | 0.616 | 0.180 | 0.348 | 0.297 | 0.543 |
| `dense-e5-small` | 0.304 | 0.364 | 0.252 | 0.255 | 0.118 | 0.673 | 0.187 | 0.420 | 0.406 | 0.666 |
| `hybrid-e5-small` | 0.334 | 0.396 | 0.266 | 0.271 | 0.132 | 0.731 | 0.210 | 0.432 | 0.431 | 0.723 |
| `g5-minilm-stage` | 0.478 | 0.524 | 0.368 | 0.369 | 0.140 | 0.774 | 0.221 | 0.608 | 0.599 | 0.833 |
| `k6-haiku-n20` | **0.586** | **0.634** | **0.451** | **0.450** | 0.140 | 0.774 | 0.221 | **0.800** | **0.774** | **0.945** |

judged@10 is 1.00 for every system except `tfidf-word-fold` (0.958). Its unjudged sections count as not relevant, so its scores are lower bounds.

Paired tests (randomization, Holm within each block):

| Comparison | Δ MAP@100 (p Holm) | Δ F1@10 (p Holm) | Δ nDCG@10 (p Holm) |
|---|---|---|---|
| BM25 vs TF-IDF, `syllable+fold` | **+0.041** (0.0004) | **+0.028** (0.009) | **+0.057** (0.0008) |
| e5 vs TF-IDF, `syllable+fold` | +0.059 (0.067) | **+0.055** (0.009) | **+0.111** (0.003) |
| hybrid vs TF-IDF, `syllable+fold` | **+0.089** (0.0003) | **+0.071** (0.0006) | **+0.135** (0.0003) |
| BM25 vs TF-IDF, `word+fold` (one test) | **+0.030** (0.008) | +0.003 (0.67) | – |
| `bm25-v1` vs `bm25-syllable-fold` | −0.014 (0.85) | −0.025 (0.57) | −0.022 (0.75) |
| `bm25-syllable` vs `bm25-syllable-fold` | −0.020 (0.85) | −0.028 (0.57) | −0.028 (0.75) |
| `bm25-word` vs `bm25-syllable-fold` | −0.028 (0.68) | −0.026 (0.57) | −0.034 (0.75) |
| `bm25-word-fold` vs `bm25-syllable-fold` | **−0.031** (0.008) | −0.017 (0.57) | −0.026 (0.31) |

BM25 minus TF-IDF by query language, nDCG@10: +0.061 on the 29 accented Vietnamese queries, +0.082 on the 13 unaccented, +0.001 on the 8 English. Cranfield, all English, shows the same level result.

### Term choices on unaccented queries (`nodiac`)

The 29 accented Vietnamese dev queries with their accents removed, same qrels, BM25:

| Terms | MAP@100 | P@10 | R@10 | F1@10 | R@100 | nDCG@10 |
|---|---|---|---|---|---|---|
| `syllable` | 0.154 | 0.152 | 0.151 | 0.133 | 0.323 | 0.180 |
| **`syllable+fold`** | **0.316** | **0.424** | **0.243** | **0.265** | **0.677** | **0.401** |
| `word` | 0.149 | 0.152 | 0.151 | 0.132 | 0.327 | 0.175 |
| `word+fold` | 0.289 | 0.383 | 0.217 | 0.236 | 0.626 | 0.374 |

Against `syllable`: `syllable+fold` +0.162 MAP (Holm 0.002) and +0.132 F1@10 (0.004); `word+fold` +0.135 MAP (0.004); `word` level.

### nDCG@10 by query language (dev, descriptive)

| System | Accented (29) | Unaccented (13) | English (8) |
|---|---|---|---|
| `bm25-syllable` | 0.460 | 0.127 | 0.150 |
| `bm25-syllable-fold` | 0.421 | 0.326 | 0.144 |
| `dense-e5-small` | 0.520 | 0.263 | 0.227 |
| `hybrid-e5-small` | 0.511 | 0.388 | 0.210 |
| `k6-haiku-n20` | 0.783 | 0.838 | 0.636 |

**Reading**
- **Terms:** with accent folding, syllables beat pyvi words on MAP (p 0.008). On nDCG and F1 the difference is in the same direction but not significant. The folding gain itself shows on the unaccented queries (`nodiac` above, and the 13 dev queries typed that way: nDCG 0.127 to 0.326), not on the mean of the 50, because it costs a little on accented queries (0.460 to 0.421).
- **Model:** BM25 beats TF-IDF with the same terms on every measure; on `word+fold`, significant on MAP only.
- **Precision and recall trade as the list grows.** At 10 results P is 0.35 and R 0.22 for BM25; at 100 results P falls to 0.12 and R rises to 0.66. The stages after fusion (restoration, filters, rerankers) add recall at 100 as well; the two rerankers reorder the list, so they move MAP, P and F1 at 10 but not R@100.
