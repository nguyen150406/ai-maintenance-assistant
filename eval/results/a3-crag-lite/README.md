# A3: CRAG-lite corrective retrieval (AMA-159 one round, AMA-160 two rounds)

**Decision: keep current-best (`k6-haiku-n20`).** No corrective setting is significantly better on dev, at the
mMiniLM stage or with the Haiku reranker on top; a cross-validated threshold gives no gain. The only significant
effect is on the cross-language `xl` variant (+0.061 nDCG@10 with Haiku on top, p 0.001): a noted effect, not a reason
to change current-best. Two rounds are not better than one and are worse on `nodiac`: dropped, kept as a row.

## Question

Does a corrective round (an LLM rewrites the query when the first retrieval looks weak, the rewrites are searched and
fused, the same reranker scores the merged candidates) improve retrieval over the same system without it?

## Setup

- Code: `data/pipeline/crag.py` (`CragSystem`, a `System` with a `crag:` key; hook in `evaluate.py`), test
  `data/pipeline/tests/test_crag.py`. Systems `eval/systems/a3-crag-*.yaml`.
- Trigger: the top score of the mMiniLM stage under a threshold (the G5 signal: AUROC 0.889 for current-best's top 5).
  With the Haiku reranker on top the trigger still reads the mMiniLM score, never Haiku's ranks; Haiku then reads the
  final candidates once. Checked: the 15 / 20 / 12 queries corrected on dev / `xl` / `nodiac` and their trigger scores
  and rewrites are identical in `a3-crag-q30-r1` and `a3-crag-q30-haiku`, and every query not corrected keeps the
  baseline's top 20 exactly.
- Rewrite: Claude Haiku 5.5, effort low, thinking off, one call per corrected query: the query and the heading paths of
  the top 5 sections in, up to 3 alternative queries out (other language, manual vocabulary, more general).
- Merge: the alternatives are searched like the restored query; all rankings join one RRF (k 60, depth 100); mMiniLM
  rescores the top 50 against the query as typed. Two rounds (`r2`): the second rewrite sees the merged top 5; a round
  that brings no new wording ends the loop.
- Thresholds: `q10`…`q90` = the 10…90% quantiles of the baseline's mMiniLM top score on dev (−1.07, 0.82, 3.22, 5.10,
  6.89), `always` = every query, `never` = none (equal to the baseline, checked). The same absolute values are used on
  `xl` and `nodiac`, where they correct more queries (q30: 40% and 41%).
- Data: dev 50 queries, `xl` 50 (cross-language rewordings), `nodiac` 29; index `kb-2026-12-10-53593f`, qrels
  `d92a3874`. Unjudged sections count as not relevant, so a corrected run (judged@10 0.97–0.98 against 0.986–1.00 for
  the baselines) is scored from below. Paired randomization test, 95% bootstrap CI, Holm across the systems of one
  compare file.

## Results

### 1. Threshold sweep at the mMiniLM stage (baseline `g5-minilm-stage`, current-best without Haiku)

nDCG@10, Δ against the baseline [95% CI], p (Holm across the 7 systems); W/T/L.

| System | Corrected (dev) | dev (n 50, base 0.5991) | `xl` (n 50, base 0.5503) | `nodiac` (n 29, base 0.5774) |
|---|---|---|---|---|
| q10, 1 round | 5 | +0.004 [−0.000, +0.011] p 0.51 (1.00) 2/47/1 | +0.021 [−0.001, +0.049] p 0.13 (0.16) | +0.024 [−0.009, +0.061] p 0.15 (1.00) |
| q30, 1 round | 15 | +0.016 [+0.000, +0.035] p 0.082 (0.58) 7/40/3 | **+0.038 [+0.007, +0.076] p 0.031 (0.16)** 9/33/8 | +0.024 [−0.013, +0.066] p 0.27 (1.00) 6/19/4 |
| q50, 1 round | 25 | +0.015 [−0.001, +0.035] p 0.11 (0.66) | +0.041 [+0.005, +0.082] p 0.041 (0.16) | +0.030 [−0.008, +0.071] p 0.17 (1.00) |
| q70, 1 round | 35 | +0.013 [−0.005, +0.033] p 0.21 (1.00) | +0.052 [+0.015, +0.094] p 0.011 (0.067) | +0.029 [−0.009, +0.070] p 0.19 (1.00) |
| q90, 1 round | 45 | +0.014 [−0.006, +0.036] p 0.21 (1.00) | +0.047 [+0.008, +0.090] p 0.031 (0.16) | +0.028 [−0.010, +0.070] p 0.20 (1.00) |
| always, 1 round | 50 | +0.011 [−0.010, +0.034] p 0.34 (1.00) 14/24/12 | +0.047 [+0.008, +0.091] p 0.031 (0.16) 19/14/17 | +0.028 [−0.010, +0.070] p 0.20 (1.00) 8/15/6 |
| always, 2 rounds | 50 | +0.009 [−0.015, +0.034] p 0.47 (1.00) 13/26/11 | +0.059 [+0.018, +0.103] p 0.009 (0.064) 22/14/14 | −0.021 [−0.093, +0.038] p 0.61 (1.00) 5/15/9 |

MRR@10 and recall@10 (same files): no significant difference on dev for any system (dev MRR@10 ties on 48–50 of 50
queries; the corrected runs lose it on 0–2); on `xl` recall@10 is significant only for two rounds (+0.032, p 0.040,
Holm 0.28).

### 2. Cross-validated threshold

5-fold cross-validation over the `*-r1` family (never, q10…q90, always) on dev: each fold takes the setting with the
best mean on the other four. The folds choose q30, q90, q10, q30, q90. Cross-validated nDCG@10 **0.5943 against 0.5991,
Δ −0.005 [−0.017, +0.007], p 0.46**, 6/36/8, n 50. No threshold is supported by dev. q30 (chosen most often, 2 of 5
folds) is used below as the representative setting, not as a tuned one.

### 3. Current-best with the corrective round (`a3-crag-q30-haiku` against `k6-haiku-n20`), threshold q30

| Split | n | Baseline | Δ nDCG@10 [95% CI] | p | W/T/L | Δ MRR@10 (p) | Δ recall@10 (p) | judged@10 |
|---|---|---|---|---|---|---|---|---|
| dev | 50 | 0.7737 | −0.011 [−0.054, +0.021] | 0.72 | 5/39/6 | −0.023 (0.50) | −0.013 (0.56) | 0.98 |
| `xl` | 50 | 0.6624 | **+0.061 [+0.026, +0.103]** | **0.0013** | 14/33/3 | +0.016 (0.50) | +0.032 (0.019) | 0.97 |
| `nodiac` | 29 | 0.7401 | +0.025 [−0.022, +0.077] | 0.36 | 7/18/4 | +0.020 (1.00) | +0.005 (0.88) | 0.976 |

Dev: no significant difference (the largest loss is q-dev-022, −0.832, below). `xl`: significantly higher; one test per
metric, the threshold was not tuned on `xl`.

### 4. Two rounds against one (`always`, nDCG@10, paired)

| Split | Δ (r2 − r1) | 95% CI | p | W/T/L | n |
|---|---|---|---|---|---|
| dev | −0.002 | [−0.012, +0.008] | 0.74 | 2/41/7 | 50 |
| `xl` | +0.012 | [−0.005, +0.029] | 0.19 | 13/30/7 | 50 |
| `nodiac` | −0.049 | [−0.111, −0.008] | 0.015 | 0/22/7 | 29 |

The second round is not better on any split and is lower on `nodiac` (q-dev-030 −0.746 against the baseline). Only 24
of 50 (dev), 35 of 50 (`xl`) and 14 of 29 (`nodiac`) second rounds brought a new wording.

### 5. The five queries current-best still fails (`error-analysis/`, addendum 2026-12-19)

All five are under the q30 threshold, so all five are rewritten. None is fixed:

| Query | Cause (error analysis) | Rewrites (q30) | First grade-2 rank, current-best → with CRAG | Δ nDCG@10 |
|---|---|---|---|---|
| q-dev-018 "máy giặt cứ dừng giữa chừng" | ambiguous | "stops midway, unknown cause" / "dừng giữa chu trình, không vắt …" / "does not spin or drain, error code" | 7 → 36 | −0.285 |
| q-dev-020 "nó không lên nguồn nữa" | ambiguous, no device | "appliance not powering on" / "Máy không khởi động … khóa trẻ em" | 10 → 10 | 0 |
| q-dev-022 washer smells after the wash | KB gap | three faithful rewordings (EN, VI, manual terms) | none → none | −0.832 (grade-1 sections displaced) |
| q-dev-031 fridge door gives a shock | cross-language | includes the Vietnamese "tủ lạnh bị giật khi chạm vào cửa" | beyond 100 → 81 | 0 |
| q-dev-047 AC clanks at night | KB gap | "máy lạnh kêu lộc cộc lớn vào ban đêm" and an English variant | none → none | 0 |

The rewriter guesses the missing facts of the ambiguous queries (018 becomes "does not spin or drain"), which moves
the unbalanced-load sections down: these need a clarifying question, not more retrieval. For q-dev-031 the Vietnamese
rewrite brings the grade-2 section into the pool, but mMiniLM scores it against the English query as typed
(rank 81, outside Haiku's top 20); the same query asked in Vietnamese (`xl`) has it at rank 1. KB gaps stay gaps.

### Cost and latency

- Calls: one Haiku call per corrected query (two rounds: up to two), about 560 tokens in and 105 out, 0.0001 USD; with
  Haiku on top, the corrected queries also need a new Haiku rerank call (new candidates).
- Latency, **not official** (shared laptop, several agents running), dev, `--latency` (reranker cache off, live
  rewrite calls), `eval/results/a3-crag-lite-latency/`: `g5-minilm-stage` p50 250 ms, p95 292 ms; `a3-crag-q30-r1`
  p50 265 ms, p95 1974 ms. The 30% of corrected queries pay the rewrite call (API p50 1238 ms) and a second search and
  rerank. The live run's nDCG@10 is 0.612 against 0.6148 cached: Haiku's live rewrites differ from the cached ones.
- Verification (AMA-71, `pipeline check --verify`): every run here and the latency `g5-minilm-stage` rerun identically
  from the commit (`../verified.tsv`). The ranking of the latency `a3-crag-q30-r1` comes from uncached live rewrites
  and is not reproducible for the 15 rewritten queries (the gate decisions and the other 35 queries are, and are what
  is verified); this card cites its latency, and its nDCG@10 only to show that live rewrites differ.

## Conclusion

- Keep current-best. Dev shows no significant gain at any threshold, with one or two rounds, at the mMiniLM stage
  (best +0.016, Holm 0.58) or with Haiku on top (−0.011, p 0.72); the cross-validated threshold is −0.005 (p 0.46).
- Noted effect: on `xl` (questions in the other language from their answers) the corrective round raises nDCG@10 by
  0.038–0.061 with CIs above zero. The rewrite "in the other language" may simply restore the original dev wording of
  these machine-made variants, so this is a lead for a language-mismatch trigger or query translation, measured on
  test, not a result on real cross-language users.
- Two rounds: dropped (no gain over one, −0.049 on `nodiac`).

## Limits

- n 50 (dev, `xl`) and 29 (`nodiac`); MDE of the dev comparisons 0.009–0.054. On dev current-best already has 45 of
  50 queries `ok` (error analysis): there is little room for a retrieval change.
- Unjudged sections in the corrected top 10 are scored as not relevant: 56 distinct (query, section) pairs at the
  mMiniLM stage and 32 with Haiku on top (`unjudged-*-dev.tsv`), none labelled here.
- Dev labels are Claude's; the rewriter is Claude too.
- The quantile thresholds come from the dev scores of the same queries (no labels used); on `xl` and `nodiac` the dev
  values are reused.

## Files

- `compare-g5-minilm-stage*-{ndcg,mrr,recall}@10-dev.md` (table 1), `cv-a3-crag--r1-ndcg@10-dev.md` (2),
  `compare-k6-haiku-n20*-dev.md` (3), `compare-a3-crag-always-r1*-ndcg@10-dev.md` (4).
- `crag-g5-minilm-stage-dev.md`, `crag-k6-haiku-n20-dev.md`: per run, queries corrected, better / same / worse,
  every losing query, the corrected queries of the q30 systems with their rewrites (table 5), tokens, real spend.
- `*.dev.json` (the `crag` key: per query the trigger score and the rewrites; every LLM request with its cache key),
  `runs/dev/`, `summary.csv`, `unjudged-*-dev.tsv`; latency records in `../a3-crag-lite-latency/`.

## Reproduce

From `data/`, with the project Python. Every LLM call is cached (`pipeline crag --count` prints 0 new for every
system on the three splits), so the first block sends nothing; the latency run makes 15 live rewrite calls.

```bash
S="../eval/systems/g5-minilm-stage.yaml ../eval/systems/k6-haiku-n20.yaml $(ls ../eval/systems/a3-crag-*.yaml)"
R1="a3-crag-q10-r1 a3-crag-q30-r1 a3-crag-q50-r1 a3-crag-q70-r1 a3-crag-q90-r1 a3-crag-always-r1 a3-crag-always-r2"
for V in "" "--variant xl" "--variant nodiac"; do
  python -m pipeline crag --count $S $V
  python -m pipeline eval --experiment a3-crag-lite --system $S $V
  for M in ndcg@10 mrr@10 recall@10; do
    python -m pipeline compare --experiment a3-crag-lite --baseline g5-minilm-stage --systems $R1 --metric $M $V
    python -m pipeline compare --experiment a3-crag-lite --baseline k6-haiku-n20 --systems a3-crag-q30-haiku --metric $M $V
  done
  python -m pipeline compare --experiment a3-crag-lite --baseline a3-crag-always-r1 --systems a3-crag-always-r2 $V
done
python -m pipeline cv --experiment a3-crag-lite --family 'a3-crag-*-r1' --baseline g5-minilm-stage
python -m pipeline crag --experiment a3-crag-lite --baseline g5-minilm-stage --detail a3-crag-q30-r1 --since 2026-12-19T16:41
python -m pipeline crag --experiment a3-crag-lite --baseline k6-haiku-n20 --detail a3-crag-q30-haiku --since 2026-12-19T16:41
# latency, not official; needs the API key (live calls)
python -m pipeline eval --experiment a3-crag-lite-latency --latency --system ../eval/systems/g5-minilm-stage.yaml ../eval/systems/a3-crag-q30-r1.yaml
```

Spend (usage log of the LLM cache, the requests of every run in this folder): 202 rewrite calls, 108,262 tokens in,
19,704 out, 0.0207 USD; 46 Haiku rerank calls, 302,327 in, 28,858 out, 0.0447 USD; total 0.0653 USD. The latency
run's 15 live calls (cache off, so not in the log; tokens in its record): 8,431 in, 1,629 out, 0.0017 USD.
