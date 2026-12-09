-- kb schema (data-knowledge-base.md B4). Written only by `pipeline load-db`; the backend reads it.
-- Every table is keyed by index_version so several builds live side by side.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS kb;

CREATE TABLE IF NOT EXISTS kb.index_versions (
    index_version   text PRIMARY KEY,
    created_at      timestamptz NOT NULL,
    manifest        jsonb NOT NULL,
    embedding_model text,
    embedding_dim   int,
    chunk_count     int NOT NULL
);

CREATE TABLE IF NOT EXISTS kb.sources (
    index_version text NOT NULL REFERENCES kb.index_versions ON DELETE CASCADE,
    source_id     text NOT NULL,
    source_type   text NOT NULL,
    trust_level   text NOT NULL,
    title         text NOT NULL,
    publisher     text,
    url           text,
    language      text,
    category_ids  text[] NOT NULL DEFAULT '{}',
    brand_ids     text[] NOT NULL DEFAULT '{}',
    model_ids     text[] NOT NULL DEFAULT '{}',
    licence       text,
    retrieved_at  text,
    version       text,
    sha256        text,
    PRIMARY KEY (index_version, source_id)
);

CREATE TABLE IF NOT EXISTS kb.sections (
    index_version text NOT NULL,
    section_id    text NOT NULL,
    document_id   text NOT NULL,
    ord           int NOT NULL,
    heading_path  text[] NOT NULL,
    section_type  text,
    page_start    int,
    page_end      int,
    language      text,
    text          text NOT NULL,
    text_sha256   text NOT NULL,
    PRIMARY KEY (index_version, section_id),
    FOREIGN KEY (index_version, document_id) REFERENCES kb.sources ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS kb.chunks (
    index_version   text NOT NULL,
    chunk_id        text NOT NULL,
    section_id      text NOT NULL,
    document_id     text NOT NULL,
    strategy        text NOT NULL,
    ord             int NOT NULL,
    text            text NOT NULL,
    source_type     text NOT NULL,
    trust_level     text NOT NULL,
    language        text,
    category_ids    text[] NOT NULL,
    brand_ids       text[] NOT NULL,
    model_ids       text[] NOT NULL,
    embedding       vector,          -- no fixed dimension: the model can change between versions (K5)
    embedding_model text,
    PRIMARY KEY (index_version, chunk_id),
    FOREIGN KEY (index_version, section_id) REFERENCES kb.sections ON DELETE CASCADE
);
-- ponytail: exact vector scan, no HNSW (K6); add a per-version HNSW index past ~100k chunks.
CREATE INDEX IF NOT EXISTS chunks_section ON kb.chunks (index_version, section_id);
CREATE INDEX IF NOT EXISTS chunks_category ON kb.chunks USING gin (category_ids);
CREATE INDEX IF NOT EXISTS chunks_brand ON kb.chunks USING gin (brand_ids);
CREATE INDEX IF NOT EXISTS chunks_model ON kb.chunks USING gin (model_ids);

CREATE TABLE IF NOT EXISTS kb.vocab (
    index_version text NOT NULL REFERENCES kb.index_versions ON DELETE CASCADE,
    kind          text NOT NULL,   -- categories | brands | models | symptoms | error_codes
    id            text NOT NULL,
    record        jsonb NOT NULL,
    PRIMARY KEY (index_version, kind, id)
);

CREATE TABLE IF NOT EXISTS kb.cards (
    index_version text NOT NULL REFERENCES kb.index_versions ON DELETE CASCADE,
    card_id       text NOT NULL,
    record        jsonb NOT NULL,
    PRIMARY KEY (index_version, card_id)
);
