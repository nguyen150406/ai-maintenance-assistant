# ADR-0004: PostgreSQL + pgvector

- **Status:** Proposed
- **Date:** 2026-11-29
- **Jira:** AMA-16

## Context

We store relational app data (users, sessions, turns, traces, audit log, work orders) and the knowledge base (sources, sections, chunks, embeddings, vocabularies). Dense retrieval needs vector search with metadata filters (category, brand, model, `source_type`, `trust_level`). Lexical retrieval needs Vietnamese-aware tokenisation (word segmentation, diacritics), which RQ1 and RQ2 study.

## Options considered

1. **PostgreSQL + pgvector:** one database for relational data and vectors. SQL metadata filters, transactions, a mature Docker image (`pgvector/pgvector`). Thousands to tens of thousands of chunks fit easily.
2. **PostgreSQL + a separate vector database (Qdrant, Chroma):** better ANN features, but a second store to run, back up and keep consistent.
3. **SQLite + FAISS files:** simple, but weak for multi-user app data, and FAISS has no metadata filtering.
4. **PostgreSQL full-text search for lexical retrieval:** convenient, but it has no Vietnamese word segmentation, and its ranking is not BM25.

## Decision

PostgreSQL 16 with pgvector holds both the app tables (default `public` schema, database-erd.md) and the `kb` schema. Dense search uses pgvector (exact search first, HNSW only if latency requires it). The **lexical index is built offline into versioned files** (for example `bm25s` or Pyserini) from the `kb` tables with our own tokenizer config, and loaded by the `retrieval` module. Final details are in AMA-24 (KB architecture) and AMA-13 (RAG design).

## Consequences

- One database to run, with consistent metadata filters for dense search.
- The lexical index has its own lifecycle and is tagged with `index_version`. The pipeline must build the lexical index and the vectors in the same run, so that experiments always pair matching versions.
- The app tables and the `kb` schema share natural keys only (`section_id`, `model_id`, …), not foreign keys. Rebuilding the KB does not break stored citations.
