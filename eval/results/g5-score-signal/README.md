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

## Result (dev, 50 queries, and dev + `nodiac`, 79 instances; harness commit 9ab20cd, not dirty, qrels c193d09b)

judged@5 = 1.00 for every run. Reports: `gate-*.md` (one per system and query set, with the coverage table).

| System | Signal | Sufficient on dev | AUROC, dev | AUROC, dev + `nodiac` | CI lower bound above 0.6 |
|---|---|---|---|---|---|
| `hybrid-e5-small` | RRF score | 36 of 50 | 0.533 [0.356, 0.716] | 0.542 [0.376, 0.716] | no |
| `hybrid-e5-small-k2-n50-l256` | bge-reranker score | 38 of 50 | 0.814 [0.655, 0.937] | 0.803 [0.689, 0.905] | yes, on both |
| `k3-minilm-n50` | mMiniLM score | 35 of 50 | 0.733 [0.570, 0.866] | 0.759 [0.648, 0.855] | only with `nodiac` added |
| `k3-minilm-n50-bigram` | mMiniLM score, restorer in front | 39 of 50 | 0.664 [0.493, 0.827] | 0.710 [0.537, 0.860] | no |

`k3-minilm-n50-bigram` was added after K3's numbers were read, because it is the setting K3 proposes. It is not in the card's list.

**Reading, by the card's rule.**
- **The RRF score carries no signal**, as expected (AUROC 0.53; the CI includes 0.5). A threshold on the current first stage's score cannot work.
- **The bge-reranker score is worth a threshold experiment.** For scale, at 80 % coverage on dev, 88 % of the answered queries have a grade-2 section in the top 5 (76 % without a gate): 7 of the 12 insufficient queries are refused, and 3 of the 38 sufficient ones.
- **The mMiniLM score is weaker, and weaker still with the restorer in front.** For `k3-minilm-n50-bigram` the lower bound is 0.49 on dev and 0.54 with `nodiac`: by the rule, not worth a threshold experiment on this signal alone.
- A possible reason, not checked: without the restorer, part of the signal was "the query is unaccented" (low scores and wrong rankings together). The restorer repairs those rankings. What remains insufficient is KB gaps and cross-language queries, where the top section is on topic and scores well.

**Limits.**
- The label is retrieval sufficiency from Claude's dev labels (a grade-2 section in the top 5). It is not answer correctness.
- Each system has 11 to 15 insufficient queries on dev, so the CIs are wide.
- No threshold was chosen, and none should be chosen on dev alone.

**Options for the gate experiment (not candidates of this card):**
- other signals from the same run: the gap between the first and second score, the number of sections above a score, agreement between BM25 and the dense ranking;
- an LLM check that the context answers the question, which needs LLM calls and human labels.

## Addendum 2026-12-19: the signal for current-best (`k6-haiku-n20`)

- Why: K6 made `k6-haiku-n20` current-best. Its last stage is Claude Haiku, whose run scores are only ranks (n − position), so its own top score cannot be a signal.
- What was run: `g5-minilm-stage` (`eval/systems/g5-minilm-stage.yaml`) is current-best without the Haiku stage, so its top score is the mMiniLM score Haiku receives the list with. `pipeline gate --signal` (new) takes the score from that run and the label from `k6-haiku-n20`'s top 5. For comparison, the bge-reranker score of `q1-rules` (the previous current-best) as the signal for the same label.
- Harness commit (after `--signal`), not dirty; qrels `d92a3874`. Reports: `../k6-llm-rerank/gate-k6-haiku-n20-top5-*-signal-*.md`.

| Label from | Signal | Sufficient on dev | AUROC, dev | AUROC, dev + `nodiac` |
|---|---|---|---|---|
| `k6-haiku-n20` | mMiniLM top score (`g5-minilm-stage`) | 45 of 50 | 0.889 [0.775, 0.977] | 0.870 [0.758, 0.963] |
| `k6-haiku-n20` | bge-reranker top score (`q1-rules`) | 45 of 50 | 0.818 [0.651, 0.955] | 0.836 [0.701, 0.942] |

**Reading.**
- By the card's rule (lower bound above 0.6) both signals are worth a threshold experiment, and the mMiniLM one needs no extra model: it is already computed in the pipeline.
- **Only 5 of 50 dev queries are insufficient** under current-best: q-dev-031 (mMiniLM top score the lowest of the 50), q-dev-047 and q-dev-022 (no grade-2 section in the KB), q-dev-020 and q-dev-018 (ranks 11 and 13 of 50). The AUROC rests on 5 negatives; its CI is wide and the point value should not be quoted without it.
- At the 10 % quantile the gate refuses 2 of the 5 insufficient queries and 3 of the 45 sufficient ones. At 30 % it refuses all 5 and 10 sufficient ones. Dev cannot choose between these; the test set or new queries with no answer in the KB are needed.
- The earlier mMiniLM result (0.66 for `k3-minilm-n50-bigram`) is not contradicted: the label here is the Haiku ranking, which puts an answer in the top 5 for most queries where mMiniLM's top score is high, and fails where the whole list is weak.

**Not done here.** No threshold is chosen (G5 threshold, AMA-144). The Haiku sufficiency judge (`g1-answers`) is still the other candidate and needs human labels first.
