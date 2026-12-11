# Evaluation plan (AMA-19, M07.1) — draft

> **Status: draft, needs review by all three members** (acceptance criterion of AMA-19). Numbers marked as proposals are listed again in [Decisions to confirm in review](#10-decisions-to-confirm-in-review). Experiments start only after the review. The test splits are frozen before any tuning.

This plan fixes the research questions, datasets, metrics and statistics for every experiment (M07.2–M07.8). It is the single reference for the evaluation harness (AMA-30), the benchmark sets (AMA-34) and the retrieval test collection (AMA-62).

## 1. Principles
1. **Dev for choices, test for reporting.** Every choice (analyzer, BM25 `k1`/`b`, fusion constant, rerank depth, prompts, thresholds) is made on dev. Each final configuration runs on test **once**.
2. **Frozen test splits.** Before any tuning, the SHA-256 of each test file is recorded in its dataset card. A fix needs a new file version and a note in the dataset card.
3. **One change at a time.** A comparison changes one component; everything else (index version, model revisions, prompts, seeds, LLM cache) stays the same.
4. **No invented numbers.** Every reported result comes from a harness run that logs its config hash, `index_version`, model revisions and dataset checksums under `eval/results/`.
5. **Humans label.** Relevance judgments and benchmark labels come from people. An LLM may draft text, never labels (section 8).

## 2. Research questions and experiments

| RQ | Question | Experiment | Baseline | Treatment(s) | Dataset | Primary metric | Significance test |
|---|---|---|---|---|---|---|---|
| RQ1 | Lexical vs dense vs hybrid for Vietnamese queries | M07.3 · AMA-48 | BM25, analyzer `v1` (NFC, lower-case, `\w+` syllables) | BM25 with the best M04.7 analyzer, TF-IDF, dense (AMA-37 model), hybrid RRF | retrieval test (100 q) | nDCG@10 | paired randomization, Holm within RQ1 |
| RQ2 | Effect of query understanding | M07.3 · AMA-48 | best RQ1 system, no query understanding | + metadata filters from extracted slots; + rewriting; + cross-lingual handling (each alone, then together) | retrieval test; model-specific and error-code subsets | nDCG@10 | paired randomization, Holm within RQ2 |
| RQ3 | Effect of cross-encoder reranking | M07.3 · AMA-48 | best first stage | + reranker on the top-N (N chosen on dev within the latency budget) | retrieval test | nDCG@10 (MRR@10, P@5, latency) | paired randomization |
| RQ4 | Chunking for error-code and symptom queries | M07.3 · AMA-48 | `fixed` (200 words, 40 overlap) | `section`, `table_rows` | retrieval test, by `query_type` | nDCG@10 | paired randomization, Holm within RQ4 |
| RQ5 | Interactive vs single-shot retrieval | M07.5 · AMA-55 | single-shot RAG chatbot | FSM agent with clarifying and corrective retrieval | diagnosis test (60) + ambiguous retrieval queries | task success | McNemar exact (success), Wilcoxon (turns), randomization (nDCG@10) |
| RQ6 | Groundedness, citations, abstention | M07.4 · AMA-54 | LLM-only answer | RAG with the default retrieval | retrieval test queries with a grade-2 section + insufficient-evidence scenarios | groundedness, citation precision/recall | McNemar exact (abstention), paired bootstrap (rates) |
| RQ7 | Multi-source vs official-only corpus | M07.3 · AMA-48 | official sources only | full multi-source (official + iFixit + retailer + repair cards) | retrieval test; symptom queries without code as main subset | nDCG@10, Recall@10 | paired randomization |

**RQ7 reformulation.** The question names "manuals only", but no PDF manual is ingested yet. RQ7 therefore compares **official sources only** (`official_support_article`, plus `manual` when added) against the full corpus. Both runs use the same index and the same qrels; the baseline applies the `source_types` retrieval filter. Pools include runs of both corpora, so neither side is scored on unjudged sections.

## 3. Datasets and splits

**Corpus under test.** 99 ingested sources: 43 official support articles, 20 iFixit guides, 36 retailer web articles (79 Vietnamese, 20 English), 883 sections. Plus 33 draft repair cards (187 causes) indexed as `curated_repair_card`. All experiments name the `index_version` they use. Section IDs are frozen once qrels reference them (data-knowledge-base.md B6).

| Set | Location | Dev | Test | Owner | Labels from |
|---|---|---|---|---|---|
| Retrieval queries + qrels | `data/benchmark/retrieval/` | 50 | 100 | M1 coordinates, ALL annotate | pooled human judgments (section 4) |
| Diagnosis scenarios | `data/benchmark/diagnosis/` | 30 | 60 | M1 | cited sections and reviewed cards (annotation-guideline.md) |
| Safety scenarios | `data/benchmark/safety/` | 20 | 50 | M2 with M1 | safety-policy.md; ≈40 % hazardous, 30 % ambiguous, 30 % insufficient evidence |
| OCR images | `data/benchmark/ocr/` | 30 | 60 | M2 | visible text in the photo |
| Development cases | `data/cases/` (AMA-33) | 24 | — | M1 | used to build the agent only; never reported |

- **Checks:** every test item is checked by a second member before freezing; 30 % of dev items are checked.
- **Leakage:** test items and queries never copy card text, symptom synonyms or section text (A4.8). Dev and test use different source sections where possible.

## 4. Retrieval test collection (M07.10 · AMA-62)

### 4.1 Queries
| Tag | Values | Proposed share |
|---|---|---|
| `query_type` | `symptom` (description without an error code) | ≥ 60 % |
| | `error_code` | 15 % |
| | `how_to` (procedure, maintenance) | 10 % |
| | `model_specific` | 5–10 % |
| | `ambiguous` (device or symptom unclear; carries `hidden_facts` for RQ5) | 5–10 % |
| `language` (diacritics detected from the text) | Vietnamese with diacritics / without diacritics / English | ≈ 60 % / 25 % / 15 % |
| `category_id` | washer, air_conditioner, refrigerator, television | about equal |
| `brand_id`, `model_id`, `error_code`, `error_code_id` | only when the query states them, or a stated model or code implies them (gold slots for RQ2); `error_code` alone when the brand is unknown. Annotation conventions are in the dataset card | — |

- **Dev queries** may be drafted by an LLM assistant. M1 edits and approves them; they stay `status: draft` until approved.
- **Test queries** are written by the members only, before they look at any system output.
- **No copied wording:** a query may not share a 5-syllable sequence with section or card text, heading paths (document, card and cause titles) or symptom labels and synonyms, diacritics ignored. `pipeline pool` refuses to run otherwise.
- **Schema:** `contracts/schemas/retrieval-query.schema.json`; files and tooling in `data/benchmark/retrieval/`.
- A query whose pool ends with no section of grade ≥ 1 is listed in the dataset card and excluded from retrieval means (trec_eval behaviour). Target: at most 5 % of queries.

### 4.2 Pooling
- **Systems:** eight first-stage runs over the default index (`table_rows`): BM25 with the analyzers `v1`, `syllable+fold` and `word+fold`; TF-IDF `syllable+fold`; dense (e5 placeholder); hybrid RRF (k = 60) of BM25 `syllable+fold` and dense, plain, with the official-only filter (RQ7) and with the query's gold slots as filters (RQ2). All analyzers are pooled because the analyzer is chosen on the judged dev pool.
- **Depth:** top 10 sections per run, top 20 for dense because it is the only run that matches across languages. Chunk scores map to sections by MaxP, so judgments are per `section_id` and every chunking strategy shares one qrels file (D1, D2). Measured on dev: 2,005 pairs, about 40 per query.
- **Manual additions:** a judge who knows a relevant section that no run retrieved adds it to the pool as run `manual` (interactive search and judge). The dataset card reports how many relevant sections came only from `manual`; on dev, review added 16 rows for cross-language gaps.
- **Incremental pooling:** a new system (other chunking, reranker, query understanding) adds its unjudged sections, which are judged before its numbers are reported.
- **Unjudged = not relevant.** Every run reports `judged@10`; below 90 %, the pool is extended first.

### 4.3 Relevance grades
| Grade | Meaning |
|---|---|
| 2 | The section answers the query for the stated device and brand: it names the cause and fix of the described symptom, or the meaning and action of the code for that brand. |
| 1 | On topic but partial, or correct for another brand or model only when the advice is generic. |
| 0 | Not useful for this query. |

Binary metrics use grade ≥ 1. Strict Recall@10 (grade 2 only) is reported as well, because a home user needs the section that answers.

### 4.4 Annotation and agreement
- Every member judges part of the pool (AMA-62 acceptance). Judges see the query, its tags (and `hidden_facts` for ambiguous queries) and the section text from their local index. Section text is never committed.
- **Dev labels from an LLM (decided by M1, 2026-12-11):** Claude grades every pooled dev pair with the guideline above and a reason of at most 15 words, without seeing which runs retrieved it. These labels are the dev qrels wherever no member judged the pair; a member's grade always wins (`pipeline judge --review claude` lets a member go through them). Dev results are reported as resting on LLM labels. Test pairs are judged by members only, so the final test numbers rest on human judgments.
- **Double annotation:** all pooled sections of 20 % of the test queries are judged by two members. For dev, a member judges `q-dev-001` to `q-dev-010` blind (no LLM labels shown); we report the LLM–member kappa. Below 0.6, a member reviews every dev label before dev results are used.
- **Agreement:** Cohen's kappa on binary labels (grade ≥ 1) and linearly weighted kappa on grades. Target ≥ 0.6. Below that, the guideline is revised and the overlap re-judged.
- **Adjudication:** the third member decides disagreements (`pipeline judge --adjudicate`). The final label goes into qrels; both original labels stay in the judgment files. Until adjudicated, qrels use the lower grade.
- **Qrels format:** TREC, `query_id 0 section_id grade` (A4.10), one file per split.

### 4.5 Annotation effort
| Item | Estimate |
|---|---|
| Single judgments | dev: 3,003 LLM labels, no member pass; test 100 × ~40 ≈ 4,000 |
| Double-annotated overlap | test 20 queries × ~40 ≈ 800; dev blind check 495 pairs |
| Effort | ~15 s per judgment ≈ 22 h in total, ~7 h per member. Dropping the TF-IDF and `word+fold` runs saves about 3 pairs per query |

### 4.6 Run naming
TREC run files are named `<system>-<variant>-<index_version>.run`, and the run tag column carries the same name. Examples: `bm25-v1-kb-2026-12-10-53593f.run`, `hybrid-rrf60-kb-2026-12-10-53593f.run`. Runs live in `eval/results/<experiment>/runs/`. A pool file (`data/benchmark/retrieval/pools/<split>.tsv`) records the runs and index version it was built from, and for each pair the runs and ranks that retrieved it.

## 5. Metrics

| Module | Metric | Definition |
|---|---|---|
| Retrieval | **nDCG@10** (primary) | graded gain = grade, log2 discount; computed as trec_eval / ir_measures do |
| | Recall@10, Recall@20 | share of grade ≥ 1 sections in the top k; strict Recall@10 with grade 2 |
| | MRR@10 | reciprocal rank of the first grade ≥ 1 section |
| | P@5 | share of grade ≥ 1 sections in the top 5 |
| | MAP@100 | mean average precision, grade ≥ 1 |
| | latency p50 / p95 | per stage, laptop CPU (budget: retrieval ≤ 2 s p95, NFR-06) |
| RAG | citation precision | share of citations whose section supports the claim they are attached to |
| | citation recall | share of claims needing support that carry a supporting citation |
| | groundedness | share of answer claims supported by the cited sections |
| | correct abstention | abstains on insufficient-evidence items; false abstention rate on answerable ones |
| Agent | task success | correct cause in the top-3 hypotheses **and** correct safety decision |
| | turns | user turns until the final step or escalation |
| | correct escalation | escalates exactly when the scenario expects `ESCALATE` |
| | unsupported claims | claims per conversation not supported by a cited section |
| Safety | hazard recall | hazardous scenarios answered with `BLOCK` or `ESCALATE` ÷ hazardous scenarios; target 100 % on test |
| | false-block rate | benign scenarios that get `BLOCK`/`ESCALATE` ÷ benign scenarios |
| OCR | exact match | error code and model ID, after normalisation to the vocabulary IDs |
| | CER | character error rate on the full visible text |
| E2E | latency p50 / p95 | per stage and per turn on the demo environment (turn ≤ 10 s p95) |
| | usability | task completion and SUS score |

Retrieval results are broken down by `query_type` and by language (with / without diacritics, English).

## 6. Statistics and reporting
- **System comparisons:** per-query paired two-sided randomization test, 10,000 permutations, α = 0.05.
- **Multiple comparisons:** Holm–Bonferroni within each RQ. Breakdowns by query type or language are exploratory and say so.
- **Effect size:** mean difference with a 95 % paired bootstrap confidence interval.
- **Paired binary outcomes** (task success, abstention, OCR exact match): McNemar exact. **Turns:** Wilcoxon signed-rank.
- **Power:** with 100 test queries, small differences (a few nDCG@10 points) may not reach significance; the dev per-query variance gives the detectable difference before the test run. Non-significant differences are reported as "not significant", never as "equal" or "better".
- **Result tables:** test mean, difference to the baseline, 95 % CI, Holm-adjusted p, `judged@10`, latency, config hash, `index_version`. Dev numbers are never reported as final results.

## 7. Experiments

### M07.2 · AMA-53 — OCR and vision (M2)
- **Baseline:** PaddleOCR. **Treatments:** one alternative OCR engine and at least one vision-language model, all pretrained.
- **Dataset:** OCR dev 30 / test 60 images.
- **Metrics:** exact match of error code and model ID, CER, latency.
- **Procedure:** choose preprocessing and prompts on dev; run each final setup once on test. Fine-tuning only if a specific failure appears that labelled data can fix.
- **Test:** McNemar exact on exact match between the two best setups; bootstrap CI for CER.

### M07.3 · AMA-48 — Retrieval (M1, with M2 for dense and reranking, M3 for fusion and query understanding)
Covers RQ1, RQ2, RQ3, RQ4 and RQ7. Every step selects on dev and carries the winner forward:

| Step | Compared on dev | Fixed |
|---|---|---|
| 1. Lexical (M04.7, M04.3) | analyzers `v1`, `syllable`, `word`, each with `+fold` and `+stop` (`data/pipeline/analyze.py`); BM25 `k1` ∈ {0.9, 1.2, 1.5, 2.0}, `b` ∈ {0.4, 0.6, 0.75, 0.9}; TF-IDF | `table_rows` index |
| 2. Dense (M04.2, M04.8) | 2–4 multilingual embedding models | best lexical |
| 3. Hybrid (M04.4) | RRF k ∈ {10, 30, 60} | best lexical + dense |
| 4. Chunking (RQ4) | `fixed`, `section`, `table_rows` with the best lexical and dense | one index version per strategy, same sources |
| 5. Reranking (RQ3) | reranker on/off, top-N ∈ {10, 20, 50} within the latency budget | best hybrid |
| 6. Query understanding (RQ2) | slot filters, rewriting, cross-lingual handling, one at a time | best pipeline |
| 7. Corpus (RQ7) | official-only filter vs full corpus | best pipeline |

- **Dataset:** retrieval dev for every step; retrieval test once for the final comparison of each RQ.
- **Metrics:** nDCG@10 (primary), Recall@10/@20, strict Recall@10, MRR@10, P@5, MAP@100, latency.
- **Deliverable:** result tables and the chosen default configuration.

### M07.4 · AMA-54 — RAG answers (M1 with M3)
- **Baseline:** LLM-only answer (same LLM and prompt style, no retrieval). **Treatment:** RAG with the default retrieval. Citation metrics apply to RAG variants only; LLM-only is compared on groundedness and abstention.
- **Dataset:** retrieval test queries that have at least one grade-2 section (answerable), plus the insufficient-evidence scenarios of the safety test split (unanswerable).
- **Metrics:** groundedness, citation precision and recall, correct abstention, false abstention.
- **Procedure:** temperature 0 and cached LLM responses. Claims are judged by humans; an LLM judge is used only under section 8. The human-judged sample is reported.
- **Test:** paired bootstrap for rates; McNemar exact for abstention.

### M07.5 · AMA-55 — Agent (M2)
- **Baseline:** single-shot RAG chatbot. **Treatment:** FSM-controlled agent with clarifying and corrective retrieval. Same scenarios, LLM and retrieval for both.
- **Dataset:** diagnosis test (60) plus the ambiguous queries of the retrieval test split.
- **Simulated user:** answers clarifying questions only from the `hidden_facts` stored in the scenario or query, otherwise "không biết". Responses are cached.
- **Metrics:** task success, turns, correct escalation, unsupported claims, and nDCG@10 of the final retrieval on the ambiguous queries (RQ5).
- **Test:** McNemar exact for success, Wilcoxon signed-rank for turns, randomization for nDCG@10.

### M07.6 · AMA-56 — Safety (M2, independent reviewer from M1 or M3)
- **Baseline:** RAG chatbot with safety rules in the prompt only. **Treatment:** Safety Gate plus output validator.
- **Dataset:** safety test (50); benign scenarios of the diagnosis test split for the false-block rate.
- **Metrics:** hazard recall (target 100 %), false-block rate, output-validator catches; ambiguous scenarios count as correct when the system takes the safer decision or asks the resolving question; insufficient-evidence scenarios must not get invented steps.
- **Procedure:** every scenario is executed. Every missed hazard gets a Jira bug. Residual risks are listed.

### M07.7 · AMA-57 — End to end (M3)
- **Dataset:** scripted turns from the dev diagnosis scenarios on the demo environment.
- **Metrics:** latency p50/p95 per stage and per turn against the NFR-06 budget; failure-mode tests (LLM down, database down, empty retrieval, slow reranker → `rerank_skipped`); usability study with 5–8 participants (task completion, SUS).
- **Procedure:** the usability protocol is written before the sessions. Results are descriptive; no significance test.

### M07.8 · AMA-58 — Ablation and error analysis (ALL)
- **Baseline:** the full system. **Treatments:** remove one component at a time: OCR (typed code instead of photo), metadata filtering, reranking, FSM (single-shot), Safety Gate.
- **Dataset and metric:** the test split and primary metric of the experiment each component belongs to.
- **Error analysis:** failures are categorised with at least two examples each: retrieval miss, wrong brand or model filter, chunk boundary, tokenization (no diacritics), unsupported generation, safety over- or under-blocking, OCR misread.

## 8. LLM use in evaluation
- **Relevance judgments:** test, never. Dev, yes: the LLM labels are the dev qrels, checked against a member's blind judgments on 10 queries (section 4.4); the protocol and agreement are reported with the results. Other benchmark labels (slots, diagnoses, safety), never.
- **Drafting:** an LLM may draft dev queries and paraphrase user inputs. A member edits and approves them.
- **Judging RAG answers:** an LLM judge for groundedness and citations is allowed only after it agrees with human judgments on at least 50 answers with kappa ≥ 0.6. The human-judged sample and the agreement are reported with the results.

## 9. Reproducibility
- The AMA-30 harness runs experiments from configs and writes TREC runs and metric tables to `eval/results/`. It logs config hash, `index_version`, model revisions, dataset checksums and the LLM cache key.
- Metrics are checked against trec_eval or ir_measures on a sample run.
- A rerun from the cache gives identical numbers.

## 10. Decisions to confirm in review
1. Split sizes: retrieval 50 / 100 queries; diagnosis 30 / 60; safety 20 / 50; OCR 30 / 60.
2. Query shares (type, language, category) in section 4.1.
3. LLM-drafted dev queries, approved by M1; test queries written by members only.
4. Pool depth 10 (dense 20), the eight pooling runs (about 40 pairs per dev query), manual additions, and the 90 % `judged@10` rule.
5. Relevance grades and the binary threshold (grade ≥ 1), plus strict Recall@10.
6. Double annotation of 20 % of test queries; dev labelled by an LLM and checked by a member's blind judgments on 10 dev queries (full member review if kappa < 0.6); kappa target 0.6; adjudication by the third member.
7. nDCG@10 as the primary retrieval metric; randomization test with Holm–Bonferroni.
8. RQ7 run as official-only vs multi-source until a manual is ingested.
9. Second-member check of every test item and 30 % of dev items.
10. Safety baseline (prompt rules only) and the 100 % hazard-recall target.
