# r6-adaptive-fusion (R6, query-adaptive fusion and exact match; RQ1)

- Question: when a query names an error code or a model, does leaning on BM25, or boosting the sections that state that code or model, rank the right sections higher?
- Baseline: `current-best` = `hybrid-e5-small` (BM25 `syllable+fold` + `multilingual-e5-small`, RRF k = 60, depth 100), kept by R5.
- Detection (`data/pipeline/detect.py`, new): codes, models and brands the query text names, matched against the vocab frozen with the index (94 codes, 4 models, 13 brands). No gold slots. A token counts as a code only if it has a digit or is not all lowercase ("off", "of" are words); two adjacent code-like tokens are also tried joined ("OF OF"); a partial model code matches the vocab model it starts (convention 3). When a brand is named, only its codes are kept, so a misread code ("OE" typed for LG's 0E) finds nothing.
- Exact sections: the `evidence` sections of each detected code (vocab), and the sections of chunks whose `model_ids` hold the detected model. 189 links in this index.
- Candidates (4, one table, Holm across them):
  - `hybrid-adaptive-w2`, `hybrid-adaptive-w3`: RRF weights BM25 2 (or 3) : dense 1 when the query names a model, or a code together with its brand; otherwise the baseline weights. The brand condition comes from R5: brandless and misread codes did better with dense.
  - `hybrid-exact`: add 1/61 to the fused score of the exact sections (one more rank-1 RRF vote), adding them if no retriever returned them.
  - `hybrid-exact-pin`: add 1, which puts the exact sections first.
- Detector check before the run (query text and gold slots only, no system output): on the 11 error-code and model-specific dev queries it finds the gold code or model in 9; it misses `q-dev-002` ("OE", misread on purpose) and `q-dev-007` (an LED blink described in words). Outside those 11 it fires on one query, `q-dev-025` ("dE" without a brand: LG and Samsung), and nowhere else, so the other 38 queries rank as the baseline. Disclosure: the brand condition was chosen after R5's per-query results on the same dev queries.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), depth 100, no filter, no variant, qrels with the R1/R2 pool extension.
- Primary metric: nDCG@10, tested on all 50 queries; because the untouched queries have a difference of exactly 0, the sign-flip test gives the same p as on the queries where detection fires. Reported also on the 11 error-code and model-specific queries (`--by query_type`, descriptive). Secondary: MRR@10, recall@10, judged@10.
- Expected effect and why: positive on code and model queries. BM25 already matches codes exactly, but dense often outranks it for short codes; the exact boost reaches the evidence sections even when neither retriever ranks them. `hybrid-exact-pin` risks pushing a list article's code table above a repair card with the steps.
- Decision rule: a candidate replaces the baseline if Holm p < 0.05, the 95% CI excludes 0, and no query outside the 11 code and model queries loses. If several pass, the highest mean; within the MDE of each other, the simpler (adaptive weights before boost, smaller constant before larger). Otherwise `current-best` stays. judged@10 ≥ 0.9 before trusting a score; below that the run goes to M1 for pooling first.
- Cost: 4 runs with cached passage vectors; no download, no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit fb304d9, not dirty)

judged@10 ≥ 0.998 for every run. Detection fires on 9 queries for the adaptive weights (a model, or a code with its brand) and 10 for the boosts (also `q-dev-025`); only those can change, and the other 40 rank as the baseline, so the rule's "no loss outside the code and model queries" holds for every candidate.

| System | nDCG@10 | Δ | 95% CI | p | p (Holm) | W/T/L | MDE | MRR@10 |
|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.445 | | | | | | | 0.723 |
| `hybrid-adaptive-w2` | 0.442 | −0.003 | [−0.014, +0.008] | 0.601 | 0.821 | 2/42/6 | 0.016 | 0.722 |
| `hybrid-adaptive-w3` | 0.440 | −0.005 | [−0.018, +0.007] | 0.410 | 0.821 | 2/42/6 | 0.018 | 0.722 |
| `hybrid-exact` | 0.471 | +0.026 | [+0.004, +0.054] | 0.059 | 0.176 | 6/42/2 | 0.036 | 0.755 |
| `hybrid-exact-pin` | 0.474 | +0.029 | [+0.004, +0.059] | 0.038 | 0.154 | 7/41/2 | 0.040 | 0.765 |

Δ by query type (descriptive): error code (8) +0.006 / −0.006 / **+0.108 / +0.142**; model-specific (3) −0.064 / −0.074 / −0.032 / −0.062; ambiguous (4) 0 / 0 / +0.126 / +0.126 (all from `q-dev-025`); how-to and symptom 0. Table: `compare-hybrid-e5-small-ndcg@10-dev-by-query_type.md`.

**Decision.** No candidate passes the rule: the boosts have CIs above 0 but Holm p 0.15 and 0.18 across the four. **`current-best` stays `hybrid-e5-small`.**

**What the per-query differences show.**
- The code boost works where the code is right: every query with a detected code gains or ties. `q-dev-025` ("máy giặt cứ hiện dE", no brand) 0.27 → 0.77, `q-dev-001` (Samsung 5C) 0.39 → 0.59, `q-dev-006` (LG fridge FF) 0.25 → 0.47, `q-dev-005` (Daikin A3) 0.60 → 0.87, `q-dev-003` (Panasonic H01) 0.54 → 0.70. Pinning also lifts `q-dev-008` (Samsung "OF OF") from 0 to 0.27.
- The model boost hurts: `model_ids` tags every section of a model's pages, whatever the topic. `q-dev-016` (UA55KU6400 turns itself off) gets the model's picture-quality page moved from rank 80 to 6 (to 1 when pinned), 0.36 → 0.32 (0.23 pinned); `q-dev-014` (WA10J5710 noisy spin) gets its no-power page at rank 2, under the model's noise page, 0.67 → 0.62.
- Leaning on BM25 does not help on its own: `q-dev-005` gains (0.60 → 0.77) but `q-dev-001` (0.39 → 0.30) and `q-dev-015` (WW80J4233 SUD, 0.81 → 0.61) lose: the heavier BM25 vote lifts sections that share the query's other words (Samsung door-opening sections for `q-dev-001`, unrelated Daikin U4 card sections for `q-dev-015`) above the relevant cards.

**Not tested here (after seeing the numbers, so not a candidate of this card):** a boost on detected error codes only, without models. On these queries it would keep the code gains and drop the model losses; it needs its own card and, better, the test split. The rule-based slot extractor of Q1 should reuse `detect.py` or replace it, so both experiments detect codes the same way.
