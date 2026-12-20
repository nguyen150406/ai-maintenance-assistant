# ADR-0007: Knowledge storage and index versioning

- **Status:** Proposed
- **Date:** 2026-12-06
- **Jira:** AMA-24

## Context

ADR-0004 (AMA-16) chose PostgreSQL + pgvector for app data and vectors, with the lexical index as versioned files. AMA-24 has to settle the details:

- where the curated data lives and what is derived from it;
- how a KB build is versioned, so experiments (RQ1–RQ6) and old answers stay reproducible;
- how chunks carry document version and model compatibility for filtering;
- how an answer citation leads back to the registered source.

Constraints:
- Raw manuals and web articles are copyrighted and stay out of git (data/README.md).
- The retrieval study compares chunking strategies, tokenizers and embedding models. That needs several KB builds side by side.
- The corpus is small (about 100 sources, under 1,000 sections, a few thousand chunks).
- The team has three students and no operations budget.

## Options considered

1. **Git as source of truth + immutable index versions (files + `kb` schema keyed by `index_version`).**
   - Pros: rebuildable from a clone with one command, and nothing to back up. Versions coexist, so an experiment or an old answer always finds its exact chunks.
   - Cons: every build copies the corpus (small here). Old versions must be cleaned up by hand.
2. **One mutable KB in PostgreSQL, updated in place (upsert per source).**
   - Pros: no copies.
   - Cons: an experiment run and the stored answers can silently point to text that has changed. Comparing two chunking strategies needs two databases.
3. **Separate vector database (Qdrant, Chroma, Weaviate) next to PostgreSQL.**
   - Pros: ANN indexes and payload filters out of the box.
   - Cons: a second store to run and keep in step with PostgreSQL. No benefit at a few thousand chunks. Already rejected in ADR-0004.
4. **Lexical search engine (OpenSearch/Elasticsearch, or Pyserini/Lucene).**
   - Pros: mature BM25, and analyzers for many languages.
   - Cons: OpenSearch is another server to run. Pyserini needs a JDK in every environment. Neither has a ready Vietnamese word segmenter, so we would still bring our own tokenizer. `bm25s` is pure Python + NumPy, implements Lucene's BM25 variant and takes pre-tokenized input.
5. **PostgreSQL full-text search for the lexical baseline.**
   - Pros: no extra files.
   - Cons: `ts_rank` is not BM25, and PostgreSQL has no Vietnamese configuration. Rejected in ADR-0004.

## Decision

Option 1, with `bm25s` for the lexical index:

- Git holds the registry, vocabularies, section metadata, cards and the build config. Raw files and section text stay in git-ignored folders.
- `pipeline build` writes an immutable `data/indexes/<index_version>/` folder containing:
  - the manifest;
  - chunks;
  - sections;
  - sources;
  - the `bm25s` index;
  - the embeddings.
- `pipeline load-db` copies that version into the PostgreSQL `kb` schema, where every table is keyed by `index_version`.
- The version name is `kb-<date>-<hash6>`, with the hash taken over the config and the input checksums.
- Chunks copy the filter metadata of their source. Vectors store their embedding model.
- Dense search is exact (no HNSW) until the corpus or the latency budget requires an ANN index.

Details: [data-knowledge-base.md Part B](../04-ai/data-knowledge-base.md#part-b--knowledge-base-architecture-ama-24).

## Consequences

- One command rebuilds the KB. Two builds of the same inputs produce the same chunk checksum, which `pipeline validate` and the manifest make visible.
- Every retrieval trace stores `index_version`. Error analysis (AMA-58) and RQ experiments can reload the exact build.
- The backend reads `kb` and mounts `data/indexes/` read-only, and its Alembic migrations must exclude the `kb` schema. This needs a follow-up in the backend skeleton (AMA-28) once it is merged.
- Old versions use disk and database space until someone deletes them. The retention rule is in Part B, B6.
- Changing the embedding model (AMA-37) or the tokenizer only needs a config change and a new build.
