# Data & Knowledge Base Design

- **Status:** Part A and Part B proposed — pending review by Member 2 and Member 3
- Part A (data & domain schema): **AMA-11**, Member 1 · Reviewers: Member 2 (OCR/agent), Member 3 (ERD)
- Part B (knowledge base architecture): **AMA-24**, Member 1 · Reviewer: Member 3 (ERD consistency, AMA-18). Decision record: [ADR-0007](../adr/0007-knowledge-storage.md)

---

# Part A — Data & Domain Schema (AMA-11)

Machine-readable schemas are in [`contracts/schemas/`](../../contracts/schemas/) (JSON Schema 2020-12). Example records are in [`contracts/fixtures/`](../../contracts/fixtures/). Run `python contracts/validate.py` to check the records against the schemas and each other; the same script runs on the real dataset with `--root data`.

## A0. Design decisions
| # | Decision | Why |
|---|---|---|
| D1 | **The document section is the unit of retrieval judgement and citation.** Qrels (AMA-62) and evidence references point to a stable `section_id`, never to a chunk. | RQ4 compares chunking strategies, and each produces different chunks. With section-level qrels every strategy is scored on the same judgements. |
| D2 | **Chunks never cross a section boundary.** Every chunk records its `section_id`; a chunk-level run is mapped to sections by the best-scoring chunk (MaxP) before scoring. | Makes D1 work for fixed-size, section-based and table-preserving chunkers. |
| D3 | **Team knowledge is written as nested repair cards** (Symptom or Error code → Causes → Fix steps), stored as JSON in git and validated by schema. Shared vocabularies (categories, brands, models, symptoms, error codes) live in separate files. | Easy to write and review by hand; vocabularies avoid duplicated or misspelled IDs. |
| D4 | **Symptoms use a controlled vocabulary with Vietnamese and English synonyms.** User queries stay free text. | Enables metadata filters and query expansion (RQ2), symptom tagging of test queries (AMA-62), and hazard hints for the Safety Gate. |
| D5 | **Error codes are optional and scoped by brand and category.** | Many devices show no code; the same code means different things across brands (see device-coverage.md, findings). |
| D6 | **Every cause and fix is backed by evidence from a registered source.** A curated card cannot be evidence for another card. | Grounding (NFR-02) and RQ6 citation checks. |

## A1. Entities
| Entity | Description | Key fields | Schema |
|---|---|---|---|
| DeviceCategory | Washing machine, air conditioner… with its coverage tier | `category_id`, name (vi/en), `tier`, user scope, technician boundary | `category.schema.json` |
| Brand | Manufacturer and its official support channel | `brand_id`, name, aliases, `category_ids`, support url/hotline | `brand.schema.json` |
| DeviceModel | Model and its regional variants | `model_id`, `brand_id`, `category_id`, `model_code`, variants, markets | `device-model.schema.json` |
| Symptom | User-observable problem (controlled vocabulary) | `symptom_id`, label, synonyms (vi/en), cue, hazard hints | `symptom.schema.json` |
| ErrorCode | Brand- and category-scoped code (optional) | `error_code_id`, code, aliases, applicable models, meaning, evidence | `error-code.schema.json` |
| Source | One registered document: manual, official support article, iFixit guide, web article | `source_id`, `source_type`, `trust_level`, language, licence, status, sha256 | `source.schema.json` |
| Section | Stable part of a source (or of a card); the retrieval and judgement unit | `section_id`, `document_id`, order, heading path, pages, `section_type` | `section.schema.json` |
| RepairCard | Team-written diagnostic knowledge for one trigger | `card_id`, trigger (symptoms / error codes), applies_to, causes, escalate_if, authors, reviewers | `repair-card.schema.json` |
| Cause (in card) | Possible fault behind the trigger | `cause_id`, `section_id`, likelihood, confirm_by, steps, evidence | inside `repair-card` |
| Step (in cause) | One fix or check | order, actor (user / technician), instruction, `safety_level`, hazards, requires_power_off, evidence | inside `repair-card` |
| EvidenceRef | Pointer into a source | `document_id` (a source), `section_id`, page, short quote | `common.schema.json` |
| Chunk | Indexing unit produced by a chunker | `chunk_id`, `section_id`, strategy, text | defined in AMA-24 (constraint D2 applies) |

**Source types and default trust levels**

| `source_type` | Default `trust_level` | Notes |
|---|---|---|
| `manual` | high | Usually English PDF; copyrighted, never committed |
| `official_support_article` | high | Brand support site (VI or EN) |
| `ifixit_guide` | medium | CC BY-NC-SA 4.0, attribute in answers |
| `web_article` | medium | Reputable VN retailers (FPT Shop, Điện Máy Xanh…); screened for unsafe advice before ingestion |
| `curated_repair_card` | derived | high if every cause cites a high-trust source, otherwise medium; not in the registry |
| `video_segment` | — | **Reserved** until the team decides on YouTube; would add `video_id`, `start_s`, `end_s` to Source/EvidenceRef as a backward-compatible change |

## A2. Identifier and naming rules
IDs are human-readable, lower-case and **never renamed or reused**. If a source's content changes, register a new `source_id` and mark the old one `superseded`; existing qrels keep pointing to the old sections.

| ID | Format | Example |
|---|---|---|
| `category_id` | snake_case | `washer`, `air_conditioner` |
| `brand_id` | snake_case | `samsung`, `lg` |
| `model_id` | `brand_id:model_code`, model code lower-cased, spaces and regional suffix (`/SV`) removed | `samsung:ww90t554daw` (variant `WW90T554DAW/SV`) |
| `symptom_id` | `category_id.snake_case` | `washer.no_spin` |
| `error_code_id` | `brand_id:category_id:CODE`, code upper-case without spaces | `samsung:washer:5C` |
| `source_id` | `src:` + kebab-case slug | `src:panasonic-vn-ac-not-cooling` |
| `card_id` | `card:category_id:` + kebab-case slug | `card:washer:no-spin` |
| `section_id` | `document_id#sNNNN`, 4-digit order within the document | `src:samsung-vn-laundry-support#s0001`, `card:washer:no-spin#s0002` |
| `chunk_id` | defined in AMA-24; must embed or reference its `section_id` | — |
| Member | `M1`–`M3` (roles, not names) | `M2` |

Section IDs of a source are assigned once when the source is first extracted and are frozen in `data/sections/*.jsonl`. Re-extraction must reuse them. A card's section IDs are written in each cause; new causes are appended, existing ones are never reordered.

## A3. Relationships
```mermaid
erDiagram
  DEVICE_CATEGORY ||--o{ DEVICE_MODEL : groups
  BRAND ||--o{ DEVICE_MODEL : makes
  DEVICE_CATEGORY ||--o{ SYMPTOM : has
  BRAND ||--o{ ERROR_CODE : defines
  DEVICE_MODEL }o--o{ ERROR_CODE : "applies to"
  ERROR_CODE }o--o{ SYMPTOM : "shows as"
  REPAIR_CARD }o--o{ SYMPTOM : "triggered by"
  REPAIR_CARD }o--o{ ERROR_CODE : "triggered by"
  REPAIR_CARD ||--|{ CAUSE : lists
  CAUSE ||--|{ STEP : "fixed by"
  CAUSE ||--|{ EVIDENCE_REF : "supported by"
  SOURCE ||--|{ SECTION : contains
  EVIDENCE_REF }o--|| SECTION : "points to"
  SECTION ||--o{ CHUNK : "split into"
```
**Shared identifiers with the application ERD (AMA-18):** `category_id`, `brand_id`, `model_id`, `symptom_id`, `error_code_id`, `source_id`, `section_id`, `card_id`. The database stores them as unique natural keys (surrogate keys are allowed internally), so diagnosis sessions, citations and audit logs refer to the same IDs as the dataset and the qrels.

## A4. Rules
1. Every cause and every error code has at least one `EvidenceRef` to a **registered source** (not a card).
2. Never look up an error code without its brand and category; use the model when known.
3. When an official source and a `web_article` disagree, the official source wins; record the conflict in `notes`.
4. `actor = technician` ⇔ `safety_level = technician_only`. Such steps are never shown as instructions; the assistant only explains that a technician is needed.
5. `safety_level = caution` steps must state `requires_power_off` or list their hazards.
6. Symptoms with `hazard_hints` and card `escalate_if` conditions are input to the Safety Gate (AMA-15, AMA-45); the Safety Gate always runs before guidance.
7. A card with `status = reviewed` has at least one reviewer who is not an author.
8. **Leakage rule:** test queries (AMA-62) are written from user-style descriptions and forum inspiration, never copied from card text or symptom synonyms.
9. Raw copyrighted text (manuals, web articles) and its extracted section text stay in git-ignored folders; only registry rows and section metadata (IDs, headings, pages, hashes) are committed.
10. Qrels use TREC format with section IDs: `query_id 0 section_id grade`.

## A5. Examples
All examples validate with `python contracts/validate.py` (36 records). They are **illustrative**: section IDs and page numbers are placeholders until AMA-23 registers and extracts the real sources, and card text must be re-checked against those sources in AMA-33.

- [x] Error-code case: [`cards/samsung_washer_5C.json`](../../contracts/fixtures/cards/samsung_washer_5C.json) with [`vocab/error_codes.jsonl`](../../contracts/fixtures/vocab/error_codes.jsonl)
- [x] Symptom-only: [`cards/washer_no_spin.json`](../../contracts/fixtures/cards/washer_no_spin.json)
- [x] Symptom-only with technician boundary and escalation: [`cards/ac_not_cooling.json`](../../contracts/fixtures/cards/ac_not_cooling.json)
- [x] Symptom-only, Tier 1 television: [`cards/tv_sound_no_picture.json`](../../contracts/fixtures/cards/tv_sound_no_picture.json)
- [x] Vocabularies, source registry and section metadata in [`contracts/fixtures/`](../../contracts/fixtures/)

---

# Part B — Knowledge Base Architecture (AMA-24)

Part B says how the curated data of Part A becomes something retrieval can search: where it is stored, how it is versioned, and how an answer citation leads back to the original source. The storage choice is recorded in [ADR-0007](../adr/0007-knowledge-storage.md), which builds on ADR-0004 (PostgreSQL + pgvector, AMA-16).

## B0. Design decisions
| # | Decision | Why |
|---|---|---|
| K1 | **Git is the source of truth; the database and the index files are derived.** Git holds the registry, vocabularies, section metadata and cards. Raw files and section text live in git-ignored folders on each machine. One command rebuilds everything else. | Anyone can rebuild the KB from a clean clone plus the raw files. Nothing in the database has to be backed up. |
| K2 | **Every build is an immutable `index_version`.** A build never changes an earlier version. The API serves the version named by `INDEX_VERSION`, and every retrieval trace stores it. | Experiments compare versions side by side, and any old answer can be traced to the exact chunks it used. |
| K3 | **Chunks copy the filter metadata of their source** (`category_ids`, `brand_ids`, `model_ids`, `source_type`, `trust_level`, `language`). | Filters are one condition on the chunk table, with no join at query time. A source cannot change inside a version, so the copies cannot drift. |
| K4 | **Lexical (BM25) and dense indexes are built in the same run from the same chunk set.** BM25 uses the `bm25s` library over our own tokenizer and is stored as files. Vectors go into PostgreSQL (pgvector). | A fair BM25 baseline (PostgreSQL full-text ranking is not BM25 and has no Vietnamese segmentation), and lexical and dense runs always pair matching versions. |
| K5 | **The embedding model name and revision are stored with the vectors** (manifest and every `kb.chunks` row). | Vectors from different models are never mixed. AMA-37 picks the model; the default `intfloat/multilingual-e5-small` (384 dimensions) is a placeholder until then. |
| K6 | **Exact vector search, no ANN index** while the corpus is small (a few thousand chunks). | Exact results make experiments easier to explain. Add an HNSW index if the corpus passes about 100k chunks or dense search exceeds its latency budget (system-design.md, 0.4 s). |

## B1. Pipeline
Commands run from `data/` (`uv run python -m pipeline <command>`). Each stage reads the previous stage's output.

| Stage | Command | Input → output | Task |
|---|---|---|---|
| Collect | `collect` | `registry/sources.csv` → `raw/<slug>.html\|pdf` + checksum | AMA-23 |
| Extract | `extract` | raw file → `sections/<slug>.jsonl` (metadata, git) + `processed/sections/<slug>.jsonl` (text) | AMA-25 |
| Chunk + index | `build --config configs/kb.yaml` | sections + cards + vocab → `indexes/<index_version>/` | AMA-35, AMA-39 |
| Load database | `load-db --version <v>` | index files → PostgreSQL `kb` schema | AMA-39 |
| Search (check) | `search "<query>"` | index files → top sections with provenance | AMA-39 |
| Validate | `validate [--version <v>]` | everything above → report, exit code 1 on blocking errors | AMA-40 |

Repair cards (`data/cards/*.json`, AMA-33) enter at the build stage: each cause of a card becomes one section of document `card_id`, with `source_type = curated_repair_card`. Its section ID is the `section_id` written in the cause (A2).

> The system design names the command `python -m data.pipeline build`. In the repository the pipeline is its own uv project in `data/`, so the command is `cd data && uv run python -m pipeline build`. The backend container mounts `data/indexes/` read-only and never runs the pipeline.

## B2. Storage layout
| What | Where | In git |
|---|---|---|
| Registry, vocabularies, section metadata, cards, build config | `data/registry/`, `data/vocab/`, `data/sections/`, `data/cards/`, `data/configs/` | yes |
| Raw files, section text, extraction report | `data/raw/`, `data/processed/` | no (copyright) |
| Index versions | `data/indexes/<index_version>/` | no (derived) |
| Served KB | PostgreSQL schema `kb` | no (derived) |

One index version folder holds:

| File | Content |
|---|---|
| `manifest.json` | `index_version`, creation time, the full build config and its hash, input checksums (registry, sections, cards, vocab), counts, chunking strategy, tokenizer, embedding model + dimension, library versions, `chunks_sha256` |
| `chunks.jsonl` | one record per chunk: `chunk_id`, `section_id`, `document_id`, `strategy`, `order`, `text`, the copied metadata (K3), `heading_path`, `page_start`/`page_end`, `section_type` |
| `sections.jsonl` | section metadata and text of every indexed section, cards included (what the API shows when it cites a section) |
| `sources.jsonl` | the registry rows of the indexed sources, plus one row per card |
| `cards.jsonl`, `vocab/` | copies of the cards and vocabularies, so a version is self-contained |
| `bm25/` | the `bm25s` index (sparse matrix, vocabulary, parameters) over the chunk texts |
| `embeddings.npy` | float32 matrix, one L2-normalised row per chunk in `chunks.jsonl` order (absent if dense is disabled) |

### Index version name
`kb-<YYYY-MM-DD>-<hash6>`. The hash is taken over the build config and every input checksum, so two builds from the same inputs get the same hash, and changed inputs always get a new name. `--version` overrides the name (for example `kb-2026-12-10-a`, the system-design example).

### Chunk ID
`<section_id>@<strategy>-<NNN>`, for example `src:samsung-vn-wm-4c#s0002@table_rows-003`. The part before `@` is the section ID (Part A, A2), so the chunk-to-section mapping (MaxP, D2) needs no lookup. Chunk IDs are unique inside one index version only; qrels never use them (D1).

## B3. Chunking strategies (AMA-35)
All strategies share one interface, `chunk(section) -> list[Chunk]`, and never cross a section boundary (D2). The config selects one strategy per build. The indexed text of every chunk starts with the document title and heading path, so a short chunk such as one table row keeps its context.

| Strategy | Rule | Purpose in RQ4 |
|---|---|---|
| `section` | the whole section is one chunk | section-aware baseline |
| `fixed` | windows of `max_words` words with `overlap_words` overlap inside a section, ignoring lines and tables | the naive baseline; it can cut an error-code row in half |
| `table_rows` | every table row is its own chunk, prefixed by the table header row; the other lines are grouped up to `max_chars` without breaking a line | keeps an error code with its meaning and action (backlog M02.3) |

Which strategy is best is decided by retrieval experiments (M07.3), not here.

## B4. Database schema `kb`
The pipeline owns the DDL (`data/pipeline/kb_schema.sql`) and is the only writer. The backend only reads, and its Alembic migrations must exclude the `kb` schema (`include_object` filter), or autogenerate would try to drop these tables. Every table is keyed by `index_version`, so several versions live side by side.

| Table | Key | Main columns |
|---|---|---|
| `kb.index_versions` | `index_version` | `created_at`, `manifest jsonb`, `embedding_model`, `embedding_dim`, `chunk_count` |
| `kb.sources` | `(index_version, source_id)` | `source_type`, `trust_level`, `title`, `publisher`, `url`, `language`, `category_ids text[]`, `brand_ids text[]`, `model_ids text[]`, `licence`, `retrieved_at`, `version`, `sha256` |
| `kb.sections` | `(index_version, section_id)` | `document_id`, `heading_path text[]`, `section_type`, `page_start`, `page_end`, `language`, `text`, `text_sha256` |
| `kb.chunks` | `(index_version, chunk_id)` | `section_id`, `document_id`, `strategy`, `ord`, `text`, the copied metadata (K3) as arrays and text, `embedding vector`, `embedding_model` |
| `kb.vocab` | `(index_version, kind, id)` | `record jsonb` for categories, brands, models, symptoms and error codes |
| `kb.cards` | `(index_version, card_id)` | `record jsonb` (the whole card, as validated by `repair-card.schema.json`) |

Indexes: `GIN` on `kb.chunks (category_ids)`, `(brand_ids)` and `(model_ids)`; B-tree on `kb.chunks (index_version, section_id)`. No vector index (K6). Application tables refer to KB rows by natural keys only, never by foreign keys (database-erd.md §4).

## B5. Device-to-document mapping and the model filter
Each source row lists the categories, brands and models it covers, exactly as the source states them (AMA-23). Chunks copy these lists (K3). The KB applies the following rule. The retrieval module (AMA-13) decides when to relax it, for example when strict filters return too few sections.

| Query slot | A chunk matches when |
|---|---|
| category | `category_ids` contains it |
| brand | `brand_ids` contains it, or `brand_ids` is empty (a source about the device type in general, such as most iFixit pages) |
| model | `model_ids` contains it, or `model_ids` is empty (a source for the brand or the category, not for listed models) |
| error code | the code's brand and category match (A4 rule 2); a code is never looked up without its brand |

A source that lists models but not the user's model does **not** match: its advice may be specific to other models.

## B6. Versioning and re-ingestion
- **Source changed:** register a new `source_id` and mark the old row `superseded` (A2). The next build indexes the new source only; old versions still contain the old one.
- **Section IDs are frozen** in `data/sections/*.jsonl`. Extraction is deterministic, so re-running it on the same raw file gives the same IDs and checksums. If an extractor change alters a committed section file, `git diff` shows it. Once qrels (AMA-62) reference a source, such a change is not allowed: register a new source instead.
- **Card changed:** new causes are appended with new section IDs; existing ones are never reordered (A2).
- **New model or brand:** add it to `vocab/`, add or update registry rows, rebuild. A new build never edits an old version.
- **Retention:** keep the version in `INDEX_VERSION` and every version referenced by `eval/results/`. Delete others with their folder and `DELETE FROM kb.* WHERE index_version = …`.
- **Reproducibility:** the same inputs and config give the same `chunks_sha256` and the same BM25 files. Dense vectors are equal within floating-point tolerance on the same model revision.

## B7. Provenance chain
Every answer can be traced back to a checksummed original:

```text
answer citation {section_id, document_id}            (reply.citations, retrieval_traces.trace + index_version)
  → chunk          kb.chunks / chunks.jsonl          chunk_id = section_id@strategy-NNN
  → section        kb.sections / sections.jsonl      heading path, page, text, text_sha256
  → document       kb.sources / sources.jsonl        url, publisher, licence, retrieved_at, sha256
  → registry row   data/registry/sources.csv (git)   same source_id and sha256
  → raw file       data/raw/<slug>.*                 sha256 matches the registry
```

For a card the chain is: card section → `kb.cards` → each cause's `evidence` → section of a registered source → the same chain. A card is never evidence for another card (D6).

## B8. KB read API (backend `kb` module)
The retrieval, agent, safety and devices modules use only these calls (module-interfaces.md):

| Call | Returns |
|---|---|
| `vocab(kind)` | categories, brands, models, symptoms or error codes |
| `sections(section_ids)` | section text, heading path, page, source title, url, `source_type`, `trust_level` |
| `lexical_index()` | the loaded `bm25s` index and the chunk metadata of `INDEX_VERSION` |
| `dense_search(vector, filters, k)` | top chunks by cosine similarity within `INDEX_VERSION`, after the B5 filter |
| `cards(card_ids)` / `card_for(symptom_id \| error_code_id)` | repair cards |

The backend implementation follows once the backend skeleton (AMA-28) is merged. Until then, `pipeline search` exercises the same data.

## B9. Validation (AMA-40)
`pipeline validate` checks the following. Blocking errors return exit code 1; warnings are only reported.

| Check | Level |
|---|---|
| Every raw file has a registry row, and its sha256 matches | blocking |
| Every `collected`/`ingested` row has a raw file (skipped where `raw/` is absent, as in CI) | blocking |
| `excluded` rows have a reason; required registry metadata is non-empty | blocking |
| Every section belongs to an `ingested` source, and every `ingested` source has sections | blocking |
| Section text matches its `text_sha256` (where `processed/` exists) | blocking |
| Model compatibility: a source's models belong to its brands and categories; error-code models belong to the code's brand and category | blocking |
| Index: no orphan chunks, chunk metadata equals its source row, one embedding per chunk, manifest counts and model match | blocking |
| The same section text in several documents | warning |

`contracts/validate.py` (AMA-11) still checks the schemas and cross-references; CI runs both.

## B10. Open points
1. **M3 (AMA-18):** confirm the `kb` table list and that Alembic excludes the `kb` schema.
2. **M2 (AMA-37):** the embedding model. Changing it only changes `dense.model` in `configs/kb.yaml` and needs a new build.
3. **M1 (lexical, RQ1/RQ2):** tokenizer v1 is NFC + lower-case + `\w+` syllables. Word segmentation and accent-free matching (users often type without diacritics) are later tokenizer versions, compared in experiments.
