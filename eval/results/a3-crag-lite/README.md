# A3: CRAG-lite corrective retrieval (AMA-159 one round, AMA-160 two rounds)

**Status: work in progress, paused 2026-12-19 23:50.** Done: the module, the eval hook, the `always` one-round run on
dev and `xl`, an offline threshold sweep. Not done: `nodiac`, two rounds, the cross-validated threshold, the Haiku
reranker on top, the per-query list of rewrites in this card, token counts.

## Question

Does a corrective round (an LLM rewrites the query when the first retrieval looks weak, the rewrites are searched and
fused, the same reranker scores the merged candidates) improve retrieval over the same system without it?

## Setup

- Baseline `g5-minilm-stage` (current-best without the Haiku rerank stage). System `a3-crag-always-r1`: the same
  plus `crag: {threshold: .inf, rounds: 1}` (`data/pipeline/crag.py`).
- Trigger: top score of the mMiniLM stage under the threshold (the G5 signal). `.inf` = every query.
- Rewrite: Claude Haiku 5.5, effort low, thinking off, one call per corrected query: the query and the heading paths
  of the top 5 sections in, up to 3 alternative queries out (other language, manual vocabulary, more general).
- Merge: the alternatives are searched like the restored query; all rankings join one RRF (k 60, depth 100); mMiniLM
  rescores the top 50 against the query as typed.
- Dev 50 queries and its `xl` variant (50), index `kb-2026-12-10-53593f`. Unjudged sections
  count as not relevant, so a run with a lower judged@10 is scored from below.

## Results (`always`, one round, against `g5-minilm-stage`, paired, n 50 each)

| Split | Metric | Baseline | CRAG always | Δ | 95% CI | p | W/T/L |
|---|---|---|---|---|---|---|---|
| dev | nDCG@10 | 0.5991 | 0.6101 | +0.0111 | [−0.0098, +0.0339] | 0.337 | 14/24/12 |
| dev | MRR@10 | 0.8333 | 0.8200 | −0.0133 | [−0.0367, +0.0000] | 0.513 | 0/48/2 |
| dev | recall@10 | 0.3677 | 0.3716 | +0.0039 | [−0.0188, +0.0261] | 0.753 | 9/33/8 |
| xl | nDCG@10 | 0.5503 | 0.5975 | +0.0472 | [+0.0079, +0.0908] | 0.031 | 19/14/17 |
| xl | MRR@10 | 0.7925 | 0.8367 | +0.0442 | [+0.0050, +0.0958] | 0.077 | 5/43/2 |
| xl | recall@10 | 0.3386 | 0.3608 | +0.0222 | [−0.0047, +0.0525] | 0.160 | 14/25/11 |

judged@10: baseline 1.000 on dev; CRAG always 0.982 on dev (9 unjudged pairs) and 0.966 on `xl` (17). The 26
unjudged (query, section) pairs are in `unjudged.tsv` for a later labelling round; none was labelled here.

Files: `compare-g5-minilm-stage*-{ndcg,mrr,recall}@10-dev.md`, `sweep-ndcg@10-dev.md`, `*.dev.json` (the `crag` key
holds, per query, the score that triggered the round and the alternative queries), `runs/dev/`.

Threshold sweep (`sweep-ndcg@10-dev.md`): composed offline from the two runs (a query takes the `always` result when
the baseline top score is under the threshold). The thresholds are quantiles of the scores of the same queries, so the
table is descriptive: it is not a tuned choice and no threshold is selected from it.

Corrective retrieval also hurts: on dev 12 queries lose nDCG@10 (largest: q-dev-010 −0.142, q-dev-018 −0.140,
q-dev-038 −0.115, q-dev-015 −0.114, q-dev-041 −0.103) and 14 gain (largest: q-dev-034 +0.295, q-dev-025 +0.245,
q-dev-009 +0.191); on `xl` 17 lose and 19 gain. Both dev MRR changes are losses.

Cost: one Haiku call per corrected query, 100 live calls in total (50 dev, 50 `xl`); tokens not yet read from the
usage log. Latency (unofficial, shared laptop, includes the live API call): p50 1262 ms on dev and 1277 ms on `xl` for
the corrected run, against 13 ms and 8 ms for the baseline with cached reranker scores.

## Conclusion so far

- Dev: no significant difference on any of the three metrics. Keep current-best.
- `xl`: nDCG@10 is higher with a CI that excludes zero (p 0.031, one test, not corrected for the six comparisons in
  the table; the difference is under the minimum detectable effect 0.060 of this sample). MRR@10 and recall@10: no
  significant difference. This is not enough to change current-best: the threshold is not cross-validated, the Haiku
  reranker was not on top, and `nodiac` and two rounds were not run.

## Limits

- Power: n 50 per split, and on dev the baseline MRR@10 is 0.833 and does not move for 48 of 50 queries (48
  MRR ties), so few queries can improve at the top.
- The sweep reuses one `always` run and the script that composed it is not in the repository yet.
- `xl` queries are machine-made cross-language variants of the dev queries; a rewrite "in the other language" may
  simply restore the original wording.

## Two rounds (AMA-160), added at 23:50: supersedes "two rounds were not run" above

`a3-crag-always-r2`: a second corrective round on every query (the second rewrite sees the titles of the merged top
5; alternatives accumulate). Against `g5-minilm-stage`, paired, n 50 each (Holm across the two CRAG systems in the
compare files):

| Split | Metric | Baseline | CRAG always, 2 rounds | Δ | 95% CI | p | W/T/L |
|---|---|---|---|---|---|---|---|
| dev | nDCG@10 | 0.5991 | 0.6081 | +0.0091 | [−0.0145, +0.0344] | 0.474 | 13/26/11 |
| dev | MRR@10 | 0.8333 | 0.8200 | −0.0133 | [−0.0367, +0.0000] | 0.513 | 0/48/2 |
| dev | recall@10 | 0.3677 | 0.3693 | +0.0016 | [−0.0203, +0.0225] | 0.894 | 9/34/7 |
| xl | nDCG@10 | 0.5503 | 0.6091 | +0.0588 | [+0.0180, +0.1033] | 0.009 (Holm 0.018) | 22/14/14 |
| xl | MRR@10 | 0.7925 | 0.8139 | +0.0214 | [−0.0306, +0.0797] | 0.510 | 5/40/5 |
| xl | recall@10 | 0.3386 | 0.3711 | +0.0324 | [+0.0041, +0.0639] | 0.040 (Holm 0.079) | 16/27/7 |

Dev: no significant difference, keep current-best. `xl`: nDCG@10 is significantly higher than the baseline; whether
two rounds differ from one round was not tested (no paired comparison of r2 against r1 yet). Not yet done for the
two-round runs: judged@10 and their unjudged pairs (`unjudged.tsv` covers the one-round runs only), the list of
queries that lose, call counts (up to 2 calls per query). Unofficial latency p50 on `xl`: 1141 ms with the first
round's rewrites already cached, so one live call per query.

## Round of 23:52–23:56: `nodiac`, two rounds against one, unjudged pairs, spend (supersedes the open items above)

`nodiac` (n 29), against `g5-minilm-stage.nodiac` (nDCG@10 0.5774), paired:

| System | nDCG@10 | Δ | 95% CI | p | W/T/L | MRR@10 Δ [CI] | recall@10 Δ [CI] | judged@10 |
|---|---|---|---|---|---|---|---|---|
| always, 1 round | 0.6052 | +0.0278 | [−0.0101, +0.0698] | 0.204 | 8/15/6 | +0.0101 [−0.0577, +0.0756] | +0.0139 [−0.0153, +0.0419] | 0.979 |
| always, 2 rounds | 0.5567 | −0.0207 | [−0.0925, +0.0382] | 0.605 | 5/15/9 | −0.0533 [−0.1483, +0.0268] | −0.0111 [−0.0532, +0.0273] | 0.948 |

No significant difference from the baseline on `nodiac` for either: keep current-best.

Two rounds against one round (`compare-a3-crag-always-r1*-dev.md`), nDCG@10, paired:

| Split | Δ (r2 − r1) | 95% CI | p | W/T/L | n |
|---|---|---|---|---|---|
| dev | −0.0020 | [−0.0123, +0.0082] | 0.735 | 2/41/7 | 50 |
| xl | +0.0116 | [−0.0048, +0.0292] | 0.195 | 13/30/7 | 50 |
| nodiac | −0.0485 | [−0.1107, −0.0075] | 0.015 | 0/22/7 | 29 |

The second round is not better than the first on any split and is significantly lower on `nodiac` (largest loss
q-dev-030 −0.746 against the baseline). When the top 5 titles do not change after the first merge, the second prompt
is identical to the first, returns the same alternatives and the round ends: only 24 of 50 (dev), 35 of 50 (`xl`)
and 14 of 29 (`nodiac`) second rounds searched anything new.

`changed-queries.md`: better / same / worse counts and every losing query with its nDCG@10 change, for the six runs.
`unjudged.tsv`: regenerated for the six runs, 73 rows, 51 distinct (query, section) pairs, none labelled.

Calls and spend, read from the usage log: 202 live Haiku 5.5 rewrite calls (one round: 50 dev, 50 `xl`, 29 `nodiac`;
second rounds with a new prompt: 24, 35, 14), 108,262 prompt and 19,704 completion tokens, 0.021 USD at 0.10 / 0.50
USD per million tokens: about 536 prompt and 98 completion tokens, 0.0001 USD, per call.
