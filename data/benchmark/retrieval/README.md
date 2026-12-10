# Retrieval test collection (AMA-62)

Queries, pools, relevance judgments and qrels for the retrieval experiments. Protocol: `docs/05-evaluation/evaluation-plan.md`, section 4. Schema: `contracts/schemas/retrieval-query.schema.json` (checked by `contracts/validate.py --root data`).

| File | Content | Committed |
|---|---|---|
| `dev.jsonl` | 50 dev queries, `status: draft` (LLM-drafted; M1 edits and approves) | yes |
| `test.jsonl` | 100 test queries, written by members before they see any system output | not yet |
| `pools/<split>.tsv` | pooled (query, section) pairs and the runs that retrieved them (`run@rank`) | yes, IDs only |
| `judgments/<split>.<M1\|M2\|M3\|adj>.tsv` | one file per annotator, plus adjudications | yes, IDs and grades |
| `qrels/<split>.qrels` | TREC qrels `query_id 0 section_id grade` | yes |

Section text is never committed; `judge` reads it from the local index.

## Queries

Fields: `query_id`, `text`, `language`, `query_type` (`symptom`, `error_code`, `how_to`, `model_specific`, `ambiguous`), `category_id`, and `brand_id` / `model_id` / `error_code_id` only when the query states them (gold slots for RQ2). Ambiguous queries have no category; their `hidden_facts` are what a simulated user answers (RQ5).

Dev composition: 30 symptom, 8 error code, 5 how-to, 4 model-specific, 3 ambiguous · 30 Vietnamese with diacritics, 12 without, 8 English · 13 washer, 13 television, 12 refrigerator, 12 air conditioner.

Rules: no query shares a 5-syllable sequence with section or card text, diacritics ignored (`pool` refuses to run otherwise). Test queries are written by members only.

## Workflow

```bash
uv run --extra dense python -m pipeline pool --split dev          # leakage check, then pool (top 10 of 8 runs)
uv run python -m pipeline judge --split dev --annotator M1 --queries 'q-dev-0[0-1]*'
uv run python -m pipeline judge --split dev --annotator M3 --adjudicate
uv run python -m pipeline qrels --split dev                       # qrels + Cohen's kappa per annotator pair
```

- **Runs pooled** on `kb-2026-12-10-53593f`: BM25 with `v1`, `syllable+fold` and `word+fold`; TF-IDF `syllable+fold`; dense (e5 placeholder); hybrid RRF (k = 60) of BM25 `syllable+fold` and dense, plain, with the official-only filter (RQ7) and with the query's gold slots as filters (RQ2). Depth 10 → 1,550 pairs, 31 per query.
- **Incremental pooling:** a new system adds its unjudged top-10 sections to the pool; existing judgments stay valid.
- **Grades:** 2 answers the query for the stated device and brand; 1 on topic but partial, or right only for another brand/model when the advice is generic; 0 not useful. Binary metrics use grade ≥ 1.
- **Double annotation:** `q-dev-001` to `q-dev-010` are judged by two members. Kappa target ≥ 0.6 (binary and linear weighted).
- **Disagreements:** the third member adjudicates (`--adjudicate`). Until then qrels use the lower grade.
- Queries whose pool has no section of grade ≥ 1 are listed here after judging and excluded from means.

## Status

- Dev: 50 queries drafted and pooled; not yet approved or judged.
- Test: not written. When frozen, its SHA-256 is recorded here and any change needs a new file version.
