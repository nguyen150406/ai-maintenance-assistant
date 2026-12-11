# ADR-0008: Keep multilingual-e5-small as the dense embedding model

- **Status:** Proposed
- **Date:** 2026-12-11
- **Jira:** AMA-37

## Context

The dense retriever used `intfloat/multilingual-e5-small` (118M) as a placeholder. Experiment R3 (`eval/results/r3-embedders/`) compared it on the 50 dev queries with three larger open multilingual models, under the decision rule fixed in its card before the run: Holm p < 0.05, 95% CI excluding 0 on nDCG@10, retrieval ≤ 2 s p95 on a laptop CPU. The E0 noise floor puts the detectable difference at about 0.09 nDCG@10.

## Options considered

| Model | nDCG@10 dev | Δ, Holm p | recall@100 | p95 query encoding (CPU) |
|---|---|---|---|---|
| multilingual-e5-small | 0.421 | | 0.750 | 41 ms |
| BAAI/bge-m3 (568M) | 0.491 | +0.070, 0.22 | 0.821 | 275 ms |
| multilingual-e5-large-instruct (560M) | 0.485 | +0.063, 0.22 | 0.748 | 1,241 ms |
| Qwen3-Embedding-0.6B | 0.486 | +0.064, 0.22 | 0.817 | 1,851 ms |

Not run: gte-multilingual-base (needs `trust_remote_code`, team decision pending); OpenAI text-embedding-3-small (paid reference, M3, joins the R3 table when run).

## Decision

Keep `intfloat/multilingual-e5-small`, revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, pinned in `data/configs/kb.yaml`. No candidate passes the rule: the gains are below the MDE and every CI includes 0. e5-small is the cheapest by far.

## Consequences

- `eval/systems/current-best.yaml` stays `hybrid-e5-small`; R5 (fusion) and C1 (chunking) start from e5-small.
- bge-m3 and Qwen3 may be much better on English and cross-language queries: +0.26 to +0.34 on `en` (8 queries, descriptive) and on `xl` (provisional until those runs are pooled). Q3 (cross-lingual retrieval) has to close that gap for e5-small, by translation or language-aware fusion; if it cannot, bge-m3 is the model to retest, as it fits the latency budget and has the best recall@100.
- Revisit when the R1/R2 pool extension and the blind-check kappa change the dev qrels (rescore R3 from the cache), or when the `xl` and `nodiac` runs are pooled.
