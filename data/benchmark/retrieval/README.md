# Retrieval test collection (AMA-62)

Queries, pools, relevance judgments and qrels for the retrieval experiments. Protocol: `docs/05-evaluation/evaluation-plan.md`, section 4. Schema: `contracts/schemas/retrieval-query.schema.json` (checked by `contracts/validate.py --root data`).

| File | Content | Committed |
|---|---|---|
| `dev.jsonl` | 50 dev queries, LLM-drafted, approved by M1 (`status: approved`) | yes |
| `breadth.jsonl` | 80 questions about the appliances and brands added on 2026-12-22 (KB2), written by Claude from the list of devices and codes, `status: draft`; it checks coverage and is not a test set | yes |
| `test.jsonl` | 100 test queries, written by members before they see any system output | not yet |
| `variants/<split>.<variant>.jsonl` | the same queries reworded, sharing their qrels: `nodiac` (diacritics removed by `pipeline variants`, 29 dev queries) and `xl` (Vietnamese ↔ English, 50 dev queries, LLM-drafted, `status: draft` until a member approves) | yes |
| `variants/dev.minus-<brand\|category\|code>.jsonl` | A1 first turns (AMA-87): a dev query with one slot cut out by rules (`python -m pipeline.simulator`, no LLM, rows failing the leak check dropped), the cut value added to `hidden_facts` as an id and the cut words kept in `removed`, `origin: derived`; 18, 47 and 6 dev queries, scored against the original query's qrels | yes |
| `pools/<split>.tsv` | pooled (query, section) pairs and the runs that retrieved them (`run@rank`) | yes, IDs only |
| `judgments/<split>.<M1\|M2\|M3\|adj>.tsv` | one file per annotator, plus adjudications | yes, IDs and grades |
| `judgments/<split>.claude.tsv` | LLM labels with a short reason (never for test); they fill the qrels where no member judged. The `breadth` labels come from Claude Haiku 5.5 (`pipeline label`; kappa with the existing dev labels 0.77 binary, 0.73 weighted, on 500 pairs) | yes, IDs, grades, notes |
| `qrels/<split>.qrels` | TREC qrels `query_id 0 section_id grade` | yes |

Section text is never committed; `judge` reads it from the local index.

## Queries

Fields: `query_id`, `text`, `language`, `query_type` (`symptom`, `error_code`, `how_to`, `model_specific`, `ambiguous`), `category_id`, and `brand_id` / `model_id` / `error_code` / `error_code_id` (gold slots for RQ2). Ambiguous queries keep `category_id` only when the device is stated; their `hidden_facts` are what a simulated user answers (RQ5). `notes` explains any non-obvious label.

Dev composition: 30 symptom, 8 error code, 5 how-to, 4 ambiguous, 3 model-specific · 29 Vietnamese with diacritics, 13 without, 8 English · 13 washer, 13 television, 12 refrigerator, 12 air conditioner · 8 short (≤ 5 words), 9 long (≥ 14 words), median 11 · 21 state a brand, 3 a model, 10 a code. Edge cases on purpose: a misread code (`q-dev-002`, letter O for 0), a code without brand (`q-dev-025`), two brands outside the vocab (`q-dev-023` Aqua, `q-dev-026` Toshiba), two safety queries (`q-dev-031`, `q-dev-048`).

### Annotation conventions

1. **Implied slots.** A stated model or code also sets the brand and category it belongs to (`WW80J4233` → `samsung`, `washer`).
2. **Type precedence** when several apply: `ambiguous` > `model_specific` > `error_code` > `how_to` > `symptom`.
3. **Partial model codes** count as stated when they match exactly one vocab model; the form users type is added to that model's `variants` in `vocab/models.jsonl` (`UA55KU6400`).
4. **Codes** use the canonical vocab form in `error_code` (`0E`, not the `OE` typed) and in `error_code_id`.
5. **LED blink patterns** are codes (`RED-BLINK-n`); the text states the count and that it repeats.
6. **A code without a brand** is typed `ambiguous`: `error_code` is set, `error_code_id` is not, and the brand goes in `hidden_facts`. `error_code` mirrors `input.error_code` in diagnostic cases.
7. **Ambiguous queries are judged against `hidden_facts`**, not only the words typed (`judge` prints them).
8. **What `hidden_facts` does not say is unknown to the user.** Ambiguous queries always state the brand, or "không nhớ hãng", and whether a code is shown.
9. **Brands outside the vocab** get no slot and a note; the gold filter is "no brand filter".

Leakage rule: no query shares a 5-syllable sequence with section or card text, heading paths (document titles, card and cause titles), or symptom labels and synonyms, diacritics ignored. `pool` refuses to run otherwise. Shorter copies (a 4-syllable heading) are not caught; reviewers check those by eye. Test queries are written by members only.

## Workflow

```bash
uv run python -m pipeline variants --split dev                     # regenerate variants/dev.nodiac.jsonl
uv run --extra dense python -m pipeline pool --split dev          # leakage check (queries and variants), then pool (8 runs)
uv run --extra dense python -m pipeline pool --split dev --runs ../eval/results/<exp>/runs/*.run  # add other systems' top 10
uv run python -m pipeline judge --split dev --annotator M1 --review claude --queries 'q-dev-0[0-1]*'  # optional: go through the LLM labels
uv run python -m pipeline judge --split dev --annotator M3 --queries 'q-dev-00*'   # blind check: no LLM labels shown
uv run python -m pipeline judge --split dev --annotator M3 --adjudicate
uv run python -m pipeline qrels --split dev                       # qrels + Cohen's kappa per annotator pair
```

- **Runs pooled** on `kb-2026-12-10-53593f`: BM25 with `v1`, `syllable+fold` and `word+fold`; TF-IDF `syllable+fold`; dense (e5 placeholder); hybrid RRF (k = 60) of BM25 `syllable+fold` and dense, plain, with the official-only filter (RQ7) and with the query's gold slots as filters (RQ2). Depth 10, dense depth 20 because it is the only run that crosses languages → 2,005 pairs. Then the top 10 of the candidate systems from the eval harness (`eval/results/pool-extension-dev`): dense bge-m3, Qwen3-Embedding-0.6B and multilingual-e5-large-instruct; hybrid RRF of BM25 and bge-m3; that hybrid reranked by bge-reranker-v2-m3 (top 50 and top 20), AITeamVN/Vietnamese_Reranker and Qwen3-Reranker-0.6B (top 20); and the hybrid on the `nodiac` and `xl` variants. The systems we expect to compare are thus judged at depth 10. Not pooled yet: gte-multilingual-base (needs `trust_remote_code`). Then (2026-12-11) the top 10 of the R1 analyzer runs (`eval/results/r1-analyzers`, 10 analyzers on dev and on the `nodiac` variant) and of the R2 k1 × b grid (`eval/results/r2-bm25`, 32 runs): 552 new pairs, labelled by Claude with the same rules. Then (2026-12-12) the top 10 of the L1, C3, Q2 and K3 runs (`eval/results/l1-language-balance`, `c3-translated-field`, `q2-diacritics`, `k3-small-reranker`; 50 run files on dev and on the `nodiac` and `xl` variants): 875 new pairs, labelled by Claude with the same rules (62 grade 2, 88 grade 1, 725 grade 0). 424 of them were found only by a run on the `xl` variant, 40 of the grade-2 ones among them: the earlier pool missed relevant sections in the other language. Then (2026-12-13) the top 10 of the K4 runs (`eval/results/k4-combined`): 72 new pairs (1 grade 2, 4 grade 1, 67 grade 0). Then (2026-12-18) the top 10 of the T1 runs (`eval/results/t1-query-translation`, dev and `xl`): 145 new pairs (4 grade 2, 12 grade 1, 129 grade 0). Then (2026-12-18) the top 10 of the K5 cascade runs (`eval/results/k5-cascade`, dev and the `xl` and `nodiac` variants): 25 new pairs (2 grade 2, 3 grade 1, 20 grade 0). Then (2026-12-18) the top 10 of the C1/C2 chunking runs (`eval/results/c1-chunking`, six eval-only index variants `kb-2026-12-10-53593f+<name>` with the same sections) and of the Q1/S1 filter runs (`eval/results/q1-slots`): 216 new pairs (10 grade 2, 29 grade 1, 177 grade 0). Then (2026-12-18) the top 10 of the K6 LLM-reranker runs (`eval/results/k6-llm-rerank` and `k6-llm-rerank-latency`, dev and the `xl` and `nodiac` variants): 113 new pairs (6 grade 2, 13 grade 1, 94 grade 0).
- **Manual additions:** a judge who knows a relevant section the runs missed appends `query_id<TAB>section_id<TAB>manual` to the pool, then reruns `pool` to re-sort it (TREC interactive search and judge). Report how many relevant sections came only from `manual`. Current: 16 rows for the cross-language gaps found in review (`q-dev-024` → washer door-locked card, `q-dev-034` → iFixit fridge door, `q-dev-031` → VI fridge electric leak). Pool total 4,888 pairs from 150 runs (4,502 from 127 runs before the 2026-12-18 extensions), 38 to 145 per query, median 90 (3,555 before the 2026-12-12 extension; 3,003 from the first 18 runs, 34 to 97 per query, median 58.5); 982 pairs come only from the candidate systems, 356 of them only from the `xl` variant.
- **Incremental pooling:** a new system adds its unjudged sections to the pool; existing judgments stay valid.
- **Grades:** 2 answers the query for the stated device and brand; 1 on topic but partial, or right only for another brand/model when the advice is generic; 0 not useful. Binary metrics use grade ≥ 1. In detail:
  - 2 for a symptom query: causes and fixes for this symptom on this device, from that brand or from a source that applies to all brands (repair card, iFixit). For a code: meaning and action of that code for that brand. For a how-to: the procedure. For a model: that model, or the brand and device when the procedure does not depend on the model.
  - 1: same device and the same or a close problem but only part of the answer (causes without fixes, one narrow step, a code row with meaning but no action, symptom advice for what a code indicates without explaining the code); or another brand's page whose advice is generic.
  - 0: another device or problem, another brand's meaning of the same code (codes differ across brands), navigation or marketing text.
- **Judging notes:** `samsung-vn-wm-ai-no-drain` is about softener dosing ("nước xả" = nước xả vải), not drain faults: grade 0 for drain queries. `samsung-vn-tv-update#s0001` holds only the intro of the firmware page (extraction gap).
- **LLM labels (dev only, decided by M1 on 2026-12-11):** Claude grades every pooled dev pair with the rules above and a reason of at most 15 words, without seeing which runs retrieved it. `qrels` uses them wherever no member judged the pair; a member's grade always wins, and `judge --review claude` lets a member go through them (Enter keeps the grade, a key replaces it). Dev results are reported as resting on LLM labels. Test pairs are judged by members only.
- **Blind check:** a member judges `q-dev-001` to `q-dev-010` without seeing the LLM labels; their grades replace Claude's there. `qrels` reports the Claude–member kappa. Target ≥ 0.6 (binary and linear weighted); below that, a member reviews every dev label before dev results are used.
- **Disagreements between members:** the third member adjudicates (`--adjudicate`). Until then qrels use the lower grade.
- Queries whose pool has no section of grade ≥ 1 are listed here after judging and excluded from means.
- **Reporting:** give metrics per stratum (query type, language, diacritics, category) as well as overall; split English queries by whether their relevant sections are English or Vietnamese (derived from the qrels).

## Status

- Dev: 50 queries approved by M1 and pooled with the candidate systems, the R1/R2 runs and the L1/C3/Q2/K3/K4/T1/K5/C1/C2/Q1/S1/K6 runs (5,001 pairs). Labelled by Claude: 5,001 pairs after the eighth pool extension (421 grade 2, 518 grade 1, 4,062 grade 0; 48 queries have a grade-2 section, `q-dev-022` and `q-dev-047` do not; decisions and hard cases in `judgments/dev.claude.hard-cases.md`). `qrels/dev.qrels` is built from these labels; every query has a relevant section and every pooled run has `judged@10` = 1.00. Blind check of `q-dev-001` to `q-dev-010` pending. `xl` variants are LLM drafts awaiting review; rewording one only adds pairs.
- Dev queries without a grade-2 section (KB audit, `docs/04-ai/kb-audit.md`): `q-dev-022` (washer, sour smell) and `q-dev-047` (air conditioner clanking at night). The KB has no answer for either, only related grade-1 sections. Both are kept and scored, not excluded: nDCG is defined, and dropping queries after seeing scores would bias the comparisons. Content for both is planned between experiment phases; its sections will be pooled and judged.
- Test: not written. When frozen, its SHA-256 is recorded here and any change needs a new file version.
- Breadth: 80 draft questions, pool of 3,933 pairs from 13 runs on `kb-2026-12-22-a23a3a` and `kb-2026-12-10-53593f`, all labelled by Haiku; 15 questions have no grade-2 section. No member has read them yet. Card: `eval/results/kb2-more-appliances`.
