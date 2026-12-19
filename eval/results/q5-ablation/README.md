# q5-ablation (Q5 component ablation of current-best, AMA-137)

Status: **draft, no run made for this card.** Every number below is reused from the source named in its row. The rows were scored on different versions of the dev qrels (the pool grew between rounds), so a delta is given only between rows on the same qrels; the table is not yet an ablation.

- Question: how much does each component of `current-best` (`k6-haiku-n20`) add to nDCG@10 on dev (50 queries) and on `nodiac` (29)?
- Index `kb-2026-12-10-53593f` in every source.

| Row | System | dev nDCG@10 | qrels | nodiac nDCG@10 | Δ to previous row | Source (reused) |
|---|---|---|---|---|---|---|
| BM25 alone | `bm25-syllable-fold` | 0.363 | round 1, hash not read | not collected | | `eval/EXPERIMENTS.md` row E0 (`e0-noise`) |
| Dense alone | `dense-e5-small` | 0.419 | round 1 | not collected | | row E0 |
| Hybrid RRF | `hybrid-e5-small` | 0.445 | round 1 | not collected | +0.082 on BM25, +0.026 on dense (differences of the reported means) | row E0, `current-best` history |
| + accent restoration | `q2-bigram-fuse` | not collected | | not collected | | `q2-diacritics` card (row Q2 gives no first-stage number) |
| + slot filters, no reranker | no run exists | needs a run | | needs a run | | |
| + mMiniLM top 50 (with restoration and filters) | `g5-minilm-stage` | 0.5991 | `d92a3874` | 0.5774 | not comparable (other qrels above) | `eval/results/g5-score-signal/g5-minilm-stage*.json`, reproduced in `eval/results/q1-llm-slots/` |
| + Haiku rerank top 20 (current-best) | `k6-haiku-n20` | 0.774 | `d92a3874` | not collected (K6 card: +0.078 on `q1-rules`) | +0.175 (difference of the reported means; paired CI not computed) | row K6, `k6-llm-rerank` card |

Related rows that are not on the chain of current-best: `k3-minilm-n50-bigram` (restoration + mMiniLM, no filters) 0.551 on qrels `c193d09b` (history, K3); `q1-rules` with bge on the top 20, 0.681 on `259ea690` (row Q1), which Haiku replaced (+0.093, Holm 0.0004, row K6).

## Rows that still need a run

No API call (local models, caches of the main checkout), all on qrels `d92a3874`, dev and `nodiac`:

1. `bm25-syllable-fold`, `dense-e5-small`, `hybrid-e5-small`, `q2-bigram-fuse`: re-score in one experiment folder.
2. Hybrid + restoration + `filters: detected` without a reranker: new system file.
3. Leave one out at the mMiniLM stage: `g5-minilm-stage` without `query.restore`, and without `filters`.
4. `pipeline compare` of `g5-minilm-stage` and `k6-haiku-n20` in one folder for the paired CI of the Haiku row (the runs exist).

With Haiku rerank calls (budget of this task: 100 in total): `k6-haiku-n20` without restoration and without filters on dev is up to 50 calls each; `nodiac` would exceed the budget, so it stays at the mMiniLM stage (item 3).
