# g5-score-signal (G5 groundwork: does the top score say when retrieval failed?)

- Question: an abstention gate needs a signal that is low when the retrieved sections do not answer the query. Is the top score of a run such a signal?
- This is not the gate experiment. It has no threshold to adopt and changes no system: it measures one candidate signal on runs that already exist, with `pipeline gate`.
- Label per query: 1 when a grade-2 section is in the top 5, else 0. Dev cannot use "the KB has no answer" as the label: only 2 of the 50 queries have no grade-2 section.
- Signal: the score of the top section.
- Systems: `hybrid-e5-small` (RRF score), `hybrid-e5-small-k2-n50-l256` (bge-reranker score), `k3-minilm-n50` (mMiniLM score). Query sets: dev, and dev with the `nodiac` variant added (79 queries).
- Metric: AUROC with a 95% bootstrap CI over queries (10,000 resamples, seed 0); a table of coverage against the share of answered queries that have a grade-2 section in the top 5, at score quantiles.
- Expected: the RRF score carries almost no signal (it depends on ranks, not on match quality); cross-encoder scores carry some. With 50 queries the CI is wide: an AUROC of 0.75 has a CI of about ±0.15.
- Reading rule, fixed before running: a signal is worth a threshold experiment when the lower bound of its CI is above 0.6. No threshold is chosen on dev here.
- Not covered: the answer-level judge (does the context support the answer), which needs an LLM and human labels.
- Cost: none (reads run files).
- Result (after the run): below.
