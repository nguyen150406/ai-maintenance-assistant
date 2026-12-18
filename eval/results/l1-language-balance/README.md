# l1-language-balance (L1, language balance of the dense retriever; RQ1)

- Question: 28 of the 50 dev queries have a relevant section in the other language (English iFixit guides for Vietnamese queries, Vietnamese pages for English ones). Does a dense retriever with less language bias bring those sections into the candidate list, and does that raise nDCG@10 once a reranker reads the list?
- Baseline: `hybrid-e5-small` (`current-best`). Through the reranker: `hybrid-e5-small-k2-n50-l256` (K2's best quality setting).
- Candidates, first stage (4, one table, Holm across them). BM25 `syllable+fold` and RRF k=60 stay; only the dense side changes:
  - `l1-e5-split`: e5-small, one dense ranking per chunk language (`vi`, `en`), fused with BM25. Every query gets candidates from both languages.
  - `l1-e5-center`: e5-small with each language's centroid offset removed from the chunk vectors (`center: language`, alpha 1); the query vector is not changed.
  - `l1-bge-m3`: bge-m3 instead of e5-small (the same configuration as R3's `hybrid-bge-m3`, under an L1 name).
  - `l1-qwen3`: Qwen3-Embedding-0.6B instead of e5-small.
- Candidates, through the reference reranker (4, a second table): the same four with `-rr50` (bge-reranker-v2-m3, top 50, length 256), against `hybrid-e5-small-k2-n50-l256`.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), no filter. Also run on the `xl` variant (every query translated into the other language by an LLM, not reviewed): descriptive only.
- Primary metric: nDCG@10, in both tables. Secondary: `xl_recall@50` and `xl_recall@10` (recall over the relevant sections in another language than the query, 28 queries), recall@50, judged@10.
- Pooling: the top 10 of every run is pooled and labelled before the numbers are read (dev labels are Claude's, evaluation plan 4.4). Pools are depth 10, so recall@50 counts judged sections only. The `-rr50` runs are there for that reason: the reranker lifts what a first stage found between ranks 11 and 50 into a top 10 that gets judged.
- Expected effect and why:
  - `split` raises `xl_recall@50` by construction (a quota per language). Without a reranker it can lower nDCG@10: for most queries the other-language list is weaker, and RRF lets it push same-language sections down.
  - `center` has a small effect: the centroid offset is one direction, and R3 found e5-small's bias in the ranking, not only in the mean.
  - bge-m3 and Qwen3 did not beat e5-small in the hybrid on nDCG@10 (R3). The open point is whether they find more cross-language sections at depth 50, which only a reranker can use.
- Decision rule: unchanged for `current-best` (first-stage table: Holm p < 0.05, CI excludes 0, within the 2 s budget). The `-rr50` table does not change `current-best`: it says which first stage to put under a reranker once one fits the budget (K3).
- Cost: no download (bge-m3 and Qwen3 chunk vectors are in the cache from R3); about 53 reranker pairs per query and run on MPS; no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit 9ab20cd, not dirty, qrels c193d09b)

judged@10 = 1.000 for every run, on dev and on `xl`. With the qrels of this round, 32 queries have a relevant section in another language (28 when the card was written); `xl_recall` is over those. Latency was not measured in this card (cached reranker scores); K4 times bge-m3 under the small reranker.

First stage, against `hybrid-e5-small` (Holm across the four):

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | `xl_recall@10` | `xl_recall@50` | recall@50 |
|---|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.438 | | | | | | 0.013 | 0.071 | 0.636 |
| `l1-e5-split` | 0.442 | +0.004 | [-0.001, +0.013] | 1.000 | 3/45/2 | 0.011 | 0.034 | 0.139 | 0.626 |
| `l1-e5-center` | 0.412 | -0.026 | [-0.068, +0.014] | 0.907 | 18/7/25 | 0.058 | 0.033 | 0.108 | 0.628 |
| `l1-bge-m3` | 0.435 | -0.003 | [-0.048, +0.043] | 1.000 | 23/6/21 | 0.065 | 0.027 | 0.236 | 0.681 |
| `l1-qwen3` | 0.419 | -0.019 | [-0.071, +0.032] | 1.000 | 18/4/28 | 0.074 | 0.031 | 0.255 | 0.692 |

Secondary metrics against the baseline (Holm across the four):

| Metric | `l1-e5-split` | `l1-e5-center` | `l1-bge-m3` | `l1-qwen3` |
|---|---|---|---|---|
| `xl_recall@50` Δ | +0.068, CI [+0.017, +0.143], p **0.034** | +0.037, CI [+0.003, +0.084], p 0.125 | +0.164, CI [+0.087, +0.253], p **0.0012** | +0.183, CI [+0.092, +0.284], p **0.0004** |
| `xl_recall@10` Δ | +0.021, p 1.000 | +0.019, p 1.000 | +0.013, p 1.000 | +0.018, p 0.996 |
| recall@50 Δ | -0.010, p 0.510 | -0.008, p 0.658 | +0.045, CI [-0.001, +0.093], p 0.250 | +0.056, CI [-0.009, +0.122], p 0.312 |

Through the reference reranker, against `hybrid-e5-small-k2-n50-l256` (Holm across the four):

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | `xl_recall@10` | Δ, CI, p (Holm) |
|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small-k2-n50-l256` | 0.590 | | | | | | 0.041 | |
| `l1-e5-split-rr50` | 0.587 | -0.003 | [-0.012, +0.006] | 1.000 | 4/40/6 | 0.013 | 0.047 | +0.006, [+0.000, +0.015], 0.497 |
| `l1-e5-center-rr50` | 0.609 | +0.019 | [-0.011, +0.061] | 1.000 | 7/31/12 | 0.054 | 0.078 | +0.037, [+0.003, +0.084], 0.251 |
| `l1-bge-m3-rr50` | 0.621 | +0.032 | [-0.005, +0.076] | 0.584 | 12/27/11 | 0.060 | 0.115 | +0.074, [+0.028, +0.127], **0.030** |
| `l1-qwen3-rr50` | 0.608 | +0.018 | [-0.036, +0.075] | 1.000 | 13/27/10 | 0.080 | 0.130 | +0.089, [+0.029, +0.163], **0.030** |

Δ nDCG@10 by language (descriptive):

| Language | n | `split` | `center` | `bge-m3` | `qwen3` | `split-rr50` | `center-rr50` | `bge-m3-rr50` | `qwen3-rr50` |
|---|---|---|---|---|---|---|---|---|---|
| en | 8 | +0.019 | +0.087 | +0.046 | +0.110 | +0.004 | +0.167 | +0.221 | +0.260 |
| vi+ | 29 | +0.000 | -0.018 | +0.025 | -0.017 | +0.000 | -0.010 | -0.003 | -0.036 |
| vi- | 13 | +0.005 | -0.115 | -0.094 | -0.103 | -0.015 | -0.006 | -0.007 | -0.009 |

Language mix of the first stage's top 50, counted on the run files (relevant = grade ≥ 1; the KB has 782 Vietnamese-labelled and 288 English sections):

| System | Vietnamese queries (42): English sections, of 2,100 places | relevant among them | English queries (8): Vietnamese sections, of 400 places | relevant among them |
|---|---|---|---|---|
| `hybrid-e5-small` | 9 | 5 | 34 | 10 |
| `l1-e5-split` | 202 | 16 | 63 | 11 |
| `l1-e5-center` | 31 | 5 | 129 | 18 |
| `l1-bge-m3` | 83 | 21 | 89 | 23 |
| `l1-qwen3` | 15 | 11 | 144 | 34 |

`xl` variant (every query translated into the other language by an LLM, not reviewed; descriptive):

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L |
|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.332 | | | | |
| `l1-e5-split` | 0.354 | +0.022 | [-0.000, +0.052] | 0.100 | 13/33/4 |
| `l1-e5-center` | 0.412 | +0.080 | [+0.035, +0.131] | **0.0024** | 31/9/10 |
| `l1-bge-m3` | 0.424 | +0.092 | [+0.050, +0.137] | **0.0006** | 32/9/9 |
| `l1-qwen3` | 0.494 | +0.162 | [+0.110, +0.218] | **0.0004** | 37/5/8 |
| `hybrid-e5-small-k2-n50-l256` | 0.566 | | | | |
| `l1-e5-split-rr50` | 0.612 | +0.046 | [+0.015, +0.082] | **0.0047** | 18/27/5 |
| `l1-e5-center-rr50` | 0.675 | +0.109 | [+0.051, +0.170] | **0.0006** | 28/14/8 |
| `l1-bge-m3-rr50` | 0.690 | +0.123 | [+0.068, +0.186] | **0.0004** | 26/17/7 |
| `l1-qwen3-rr50` | 0.707 | +0.141 | [+0.075, +0.210] | **0.0004** | 30/14/6 |

Comparison tables: `compare-*.md`.

**Decision.**
- **`current-best` stays.** No first stage changes nDCG@10 significantly (−0.026 to +0.004, Holm p ≥ 0.9).
- **Do they bring cross-language sections into the candidate list? Yes.** `xl_recall@50` rises from 0.071 to 0.139 with the split (Holm p 0.034), to 0.236 with bge-m3 (0.0012) and to 0.255 with Qwen3 (0.0004). Centering does not pass (0.108, p 0.125).
- **Does a reranker turn that into nDCG@10? Not significantly on dev.** The best is bge-m3 (+0.032, Holm p 0.58). The gain sits in the 8 English queries (+0.167 to +0.260 for centering, bge-m3 and Qwen3); the 42 Vietnamese queries do not move (−0.036 to 0.000).
- **Which first stage to put under a reranker:** on dev, none is shown better than e5-small. bge-m3 has the best mean and the cheaper query encoder of the two larger models; K4 tried it under the small reranker (+0.020, not significant).
- On the `xl` variant every candidate gains significantly through the reranker. If users often ask in the other language than the section that answers them, the dense retriever matters much more than dev shows. The `xl` queries are unreviewed LLM translations, so this is a direction and not a result.

**What the per-query differences show.**
- **e5-small almost never returns an English section for a Vietnamese query:** 9 of 2,100 places in the top 50, although English sections are a quarter of the KB. This is the language bias R3 described, counted.
- **The split fills a quota, with little relevance.** It puts 202 English sections in front of Vietnamese queries, 16 of them relevant, and does nothing for English queries (11 relevant Vietnamese sections against 10). Its nDCG@10 hardly moves in either table: 45 ties of 50.
- **bge-m3 and Qwen3 find relevant sections across the language**, in both directions (21 and 11 relevant English sections for Vietnamese queries; 23 and 34 relevant Vietnamese sections for English queries). Through the reranker:
  - `q-dev-008` ("Samsung fridge display shows OF OF and nothing gets cold") 0.00 → 0.78 with centering and bge-m3, 0.90 with Qwen3;
  - `q-dev-013` ("how do I get the latest firmware on my Samsung TV") 0.12 → 0.66, 0.61, 0.74;
  - `q-dev-041` 0.64 → 0.89 with bge-m3 and Qwen3.
  `q-dev-031` ("my fridge door gives me a small electric shock when I touch it") stays at 0 with every system. Its one grade-2 section, a Vietnamese section on electric leakage, reaches the top 50 only with Qwen3 (rank 42), and the reranker leaves it at rank 20. Asked in Vietnamese (the `xl` variant), the same query finds it at rank 1 with every system.
- **Without a reranker, centering, bge-m3 and Qwen3 lose on `vi-`** (−0.094 to −0.115): `q-dev-011` 0.72 → 0.00, 0.15, 0.00; `q-dev-049` 0.56 → 0.35, 0.24, 0.35. Why centering hurts unaccented queries was not examined. Under a reranker the loss disappears (−0.006 to −0.009), and Q2's restorer is the fix for these queries in any case.

**If this is taken further:**
- dev has 8 English queries; a claim about them needs the test set or more English dev queries;
- the `xl` variant needs a member's review before it can carry a decision.
