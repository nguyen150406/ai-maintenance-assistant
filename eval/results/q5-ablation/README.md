# q5-ablation (Q5 component ablation of current-best, AMA-137)

Status: done. Every row below was run in this folder on one qrels version, so every Δ is a paired comparison.

- Question: how much does each component of `current-best` (`k6-haiku-n20`) add to nDCG@10, and how much does it lose when one component is taken out?
- Sets: dev (50 queries) and its `nodiac` variant (29, the Vietnamese queries typed without diacritics), qrels `d92a3874` (Claude's labels), index `kb-2026-12-10-53593f`.
- Systems (`eval/systems/`): the chain adds one component per row; `q5-hybrid-restore-filters`, `q5-minilm-no-restore`, `q5-haiku-no-restore` and `q5-haiku-no-filters` are new for this card, `k3-minilm-n50-bigram` is `g5-minilm-stage` without filters.
- Statistics (`pipeline compare`): paired randomization test (10,000 sign flips), 95% bootstrap CI of the mean difference, W/T/L = queries where the row is better / equal / worse than the row it is compared with. Holm is applied within each comparison file: across the 3 rows compared with `g5-minilm-stage`, across the 2 rows compared with `k6-haiku-n20`, none needed for the single-row steps.

## The chain (each row compared with the row above it)

| Row | System | dev nDCG@10 | Δ [95% CI], p, W/T/L (dev, n 50) | nodiac nDCG@10 | Δ [95% CI], p, W/T/L (nodiac, n 29) |
|---|---|---|---|---|---|
| BM25 alone | `bm25-syllable-fold` | 0.3519 | | 0.4005 | |
| Dense alone | `dense-e5-small` | 0.4064 | | 0.2267 | |
| Hybrid RRF, vs BM25 | `hybrid-e5-small` | 0.4307 | +0.0787 [+0.0378, +0.1177], 0.0003, 37/6/7 | 0.3618 | −0.0386 [−0.1164, +0.0384], 0.34, 14/2/13 |
| Hybrid RRF, vs dense | | | +0.0242 [−0.0278, +0.0761], 0.38, 25/2/23 | | +0.1352 [+0.0685, +0.2026], 0.0001, 20/2/7 |
| + accent restoration | `q2-bigram-fuse` | 0.4638 | +0.0331 [+0.0051, +0.0721], 0.031, 9/40/1 | 0.4482 | +0.0864 [+0.0419, +0.1333], 0.0012, 19/4/6 |
| + rule slot filters | `q5-hybrid-restore-filters` | 0.5015 | +0.0378 [+0.0116, +0.0698], 0.0056, 16/25/9 | 0.4681 | +0.0199 [−0.0108, +0.0509], 0.23, 12/11/6 |
| + mMiniLM top 50 | `g5-minilm-stage` | 0.5991 | +0.0976 [+0.0360, +0.1566], 0.0022, 36/3/11 | 0.5774 | +0.1092 [+0.0562, +0.1639], 0.0002, 20/2/7 |
| + Haiku listwise top 20 (current-best) | `k6-haiku-n20` | **0.7737** | +0.1747 [+0.1300, +0.2262], Holm 0.0003, 45/3/2 | **0.7401** | +0.1628 [+0.1095, +0.2191], Holm 0.0003, 25/1/3 |

## Leave one out (each row compared with the full system of its stage)

| Stage | Without | System | dev nDCG@10 | Δ [95% CI], Holm p, W/T/L (dev) | nodiac nDCG@10 | Δ [95% CI], Holm p, W/T/L (nodiac) |
|---|---|---|---|---|---|---|
| mMiniLM (`g5-minilm-stage`, 0.5991 / 0.5774) | restoration | `q5-minilm-no-restore` | 0.5441 | −0.0550 [−0.1028, −0.0142], 0.018, 1/40/9 | 0.3855 | −0.1919 [−0.2864, −0.1022], 0.0004, 9/0/20 |
| | filters | `k3-minilm-n50-bigram` | 0.5435 | −0.0556 [−0.0995, −0.0200], 0.0016, 3/31/16 | 0.5538 | −0.0235 [−0.0506, +0.0027], 0.11, 3/17/9 |
| Haiku (`k6-haiku-n20`, 0.7737 / 0.7401) | restoration | `q5-haiku-no-restore` | 0.7191 | −0.0547 [−0.1096, −0.0113], 0.024, 1/40/9 | 0.6213 | −0.1188 [−0.1843, −0.0600], 0.0012, 5/5/19 |
| | filters | `q5-haiku-no-filters` | 0.7189 | −0.0548 [−0.0977, −0.0196], 0.0028, 7/23/20 | 0.7198 | −0.0203 [−0.0591, +0.0119], 0.32, 7/12/10 |

## Conclusions

- Every component of current-best adds nDCG@10 on dev, and each added component is significant on dev at 0.05, except fusion over dense alone (+0.024, p 0.38). The two rerankers give most of the gain: mMiniLM +0.098 and Haiku +0.175, together 0.272 of the 0.422 from BM25 alone to current-best.
- Restoration and filters stay useful after Haiku: taking either out of current-best costs about 0.055 on dev (both significant after Holm). Haiku does not make up for them.
- Restoration matters most where it was meant to: on `nodiac` it is worth +0.086 at the first stage, +0.192 at the mMiniLM stage and +0.119 at the Haiku stage. On dev it leaves 40 of the 50 queries unchanged at the first stage. On these qrels it is significant at the first stage (p 0.031, a single comparison); the Q2 card, on qrels `c193d09b` with Holm across its candidates, found no first stage that passed.
- Filters help the dev queries that name a brand, model or code (16/25/9 at the first stage); on `nodiac` alone their effect is not significant at any stage (Δ +0.020, −0.024, −0.020; n 29, MDE about 0.04–0.05).
- Fusion: on `nodiac` the hybrid is not better than BM25 alone (−0.039, n.s.), because e5-small reads unaccented text poorly (0.227); restoration is what lifts the hybrid there.
- Decision: no change. Every component of `current-best` stays; this card is the ablation table for the report.

## Limits

- Dev labels are Claude's, not the members'. The numbers are dev numbers, used to choose `current-best`; the test set has to confirm them.
- Unjudged sections count as non-relevant. Most rows have judged@10 ≥ 0.99, but `dense-e5-small` on `nodiac` has 0.748, and `q5-minilm-no-restore` and `q5-haiku-no-restore` on `nodiac` 0.931 (`summary.csv`): those scores are lower bounds, and the restoration deltas on `nodiac` may be somewhat smaller with a complete pool.
- `nodiac` holds 29 queries, so its CIs are wide.
- The latencies in `summary.csv` mix cached and live Haiku calls on a shared laptop: not official.

## Cost

The Haiku rows made 95 new rerank calls (46 for the two leave-one-out rows on dev, 49 on `nodiac`); the other Haiku calls of these rows were already cached by earlier runs. From the client's log (`calls/*.json`, the `since` block from 2026-12-19T17:15 UTC): 696,387 prompt and 57,281 completion tokens, 0.098 USD at 0.10 / 0.50 USD per million tokens. The other rows use local models only.

## Commands

The Haiku calls are cached by content in `eval/cache/llm`; `pipeline.llm_calls` counts, without calling the API, how many calls of a system a run would add (all 0 now), so a rerun costs nothing and reproduces the run records.

```bash
cd data
LOCAL="bm25-syllable-fold dense-e5-small hybrid-e5-small q2-bigram-fuse q5-hybrid-restore-filters g5-minilm-stage q5-minilm-no-restore k3-minilm-n50-bigram"
HAIKU="k6-haiku-n20 q5-haiku-no-restore q5-haiku-no-filters"
for v in "" nodiac; do
  V=(); [ -n "$v" ] && V=(--variant $v)
  uv run python -m pipeline eval --experiment q5-ablation --version kb-2026-12-10-53593f "${V[@]}" --system $(for s in ${=LOCAL}; do echo ../eval/systems/$s.yaml; done)
  for s in ${=HAIKU}; do   # the dry run first: new calls and spend, written to calls/
    uv run --extra llm python -m pipeline.llm_calls --system ../eval/systems/$s.yaml "${V[@]}" --since 2026-12-19T17:15 --out ../eval/results/q5-ablation/calls/$s${v:+.$v}.json
  done
  uv run --extra llm python -m pipeline eval --experiment q5-ablation --version kb-2026-12-10-53593f "${V[@]}" --system $(for s in ${=HAIKU}; do echo ../eval/systems/$s.yaml; done)
  C=(uv run python -m pipeline compare --experiment q5-ablation "${V[@]}")
  "${C[@]}" --baseline bm25-syllable-fold --systems hybrid-e5-small
  "${C[@]}" --baseline dense-e5-small --systems hybrid-e5-small
  "${C[@]}" --baseline hybrid-e5-small --systems q2-bigram-fuse
  "${C[@]}" --baseline q2-bigram-fuse --systems q5-hybrid-restore-filters
  "${C[@]}" --baseline q5-hybrid-restore-filters --systems g5-minilm-stage
  "${C[@]}" --baseline g5-minilm-stage --systems k6-haiku-n20 q5-minilm-no-restore k3-minilm-n50-bigram
  "${C[@]}" --baseline k6-haiku-n20 --systems q5-haiku-no-restore q5-haiku-no-filters
done
```

The comparison tables are the `compare-<baseline>[.nodiac]-ndcg@10-dev.md` files of this folder; per-query scores are in the run records (`<system>[.nodiac].dev.json`).
