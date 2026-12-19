# q5-ablation (Q5 component ablation of current-best, AMA-137)

Status: **draft, no run made for this card.** Every number below is reused from the source named in its row. The rows were scored on different versions of the dev qrels (the pool grew between rounds), so a delta is given only between rows on the same qrels; the table is not yet an ablation.

- Question: how much does each component of `current-best` (`k6-haiku-n20`) add to nDCG@10 on dev (50 queries) and on `nodiac` (29)?
- Index `kb-2026-12-10-53593f` in every source.

| Row | System | dev nDCG@10 (50) | nodiac nDCG@10 (29) | qrels | Δ to previous row (dev / nodiac) | Source (reused run records) |
|---|---|---|---|---|---|---|
| BM25 alone | `bm25-syllable-fold` | 0.3626 | no run | `dbf5f25a` | | `eval/results/e0-noise/` |
| Dense alone | `dense-e5-small` | 0.4193 | no run | `dbf5f25a` | | `eval/results/e0-noise/` |
| Hybrid RRF | `hybrid-e5-small` | 0.4451 | no run | `dbf5f25a` | +0.0825 on BM25, +0.0258 on dense | `eval/results/e0-noise/` |
| Hybrid RRF, later qrels | `hybrid-e5-small` | 0.4379 | 0.3646 | `c193d09b` | | `eval/results/q2-diacritics/` |
| + accent restoration | `q2-bigram-fuse` | 0.4705 | 0.4424 | `c193d09b` | +0.0326 / +0.0778 | `eval/results/q2-diacritics/` |
| + slot filters, no reranker | no run exists | needs a run | needs a run | | | |
| + mMiniLM top 50 (with restoration and filters) | `g5-minilm-stage` | 0.5991 | 0.5774 | `d92a3874` | not comparable (other qrels above) | `eval/results/g5-score-signal/`, reproduced in `eval/results/q1-llm-slots/` |
| + Haiku rerank top 20 (current-best) | `k6-haiku-n20` | 0.7737 | 0.7401 | `d92a3874` | +0.1746 / +0.1627 | `eval/results/k6-llm-rerank/` |

Every Δ is a difference of the means read from the run records of one qrels version; no paired CI was computed for this card (`pipeline compare` on the existing runs gives it). `eval/EXPERIMENTS.md` row Q2 reports that restoration alone does not pass the decision rule at the first stage.

Related rows that are not on the chain of current-best: `k3-minilm-n50-bigram` (restoration + mMiniLM, no filters) 0.551 on qrels `c193d09b` (history, K3); `q1-rules` with bge on the top 20, 0.6805 on dev and 0.6624 on `nodiac` on `d92a3874` (`eval/results/k6-llm-rerank/`), which Haiku replaced (+0.093, Holm 0.0004, row K6).

## Rows that still need a run

No API call (local models, caches of the main checkout), all on qrels `d92a3874`, dev and `nodiac`:

1. `bm25-syllable-fold`, `dense-e5-small`, `hybrid-e5-small`, `q2-bigram-fuse`: re-score in one experiment folder.
2. Hybrid + restoration + `filters: detected` without a reranker: new system file.
3. Leave one out at the mMiniLM stage: `g5-minilm-stage` without `query.restore`, and without `filters`.
4. `pipeline compare` of `g5-minilm-stage` and `k6-haiku-n20` in one folder for the paired CI of the Haiku row (the runs exist).

With Haiku rerank calls (budget of this task: 100 in total): `k6-haiku-n20` without restoration and without filters on dev is up to 50 calls each; `nodiac` would exceed the budget, so it stays at the mMiniLM stage (item 3).
