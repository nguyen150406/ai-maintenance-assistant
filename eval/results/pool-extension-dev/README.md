# pool-extension-dev (pooling, not an experiment)

- Purpose: put the top 10 of the systems the R3 and K1 experiments will compare into the dev pool before judging, so their nDCG@10 is not lowered by unjudged sections.
- Systems: the four baselines that match the pooled runs, dense bge-m3, Qwen3-Embedding-0.6B and multilingual-e5-large-instruct, the bge-m3 hybrid (also on the `nodiac` and `xl` variants), and that hybrid reranked by bge-reranker-v2-m3 (top 50 and top 20), AITeamVN/Vietnamese_Reranker and Qwen3-Reranker-0.6B (top 20).
- Fixed: `kb-2026-12-10-53593f`, dev, pinned model revisions (see each `*.dev.json`), harness commit in each file.
- Rerun from the caches gives byte-identical run files; the runs pooled into `data/benchmark/retrieval/pools/dev.tsv` are these files.
- Metrics: none until the pool is judged. Latency here is `cached` mode, not a measurement.
- Not pooled: gte-multilingual-base (`trust_remote_code`, team decision pending).
