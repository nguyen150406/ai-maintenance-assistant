# eval

Reproducible evaluation harness (AMA-30) and experiments (AMA-8). Results are stored with config hash, model versions and dataset checksums.

Planned layout:
- `notebooks/` — exploratory notebooks, e.g. `00-retrieval-spike.ipynb` (AMA-61)
- `results/` — committed result tables and run files (TREC run format for retrieval)
- Retrieval test collection (queries, qrels) lives in `data/benchmark/retrieval/` (AMA-62)
