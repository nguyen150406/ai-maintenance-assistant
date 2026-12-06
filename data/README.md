# data

Source registry, vocabularies, curated knowledge and the knowledge-base pipeline (Epics AMA-2, AMA-3). Schemas and ID rules: [`docs/04-ai/data-knowledge-base.md`](../docs/04-ai/data-knowledge-base.md) and [`contracts/schemas/`](../contracts/schemas/).

| Path | Content | In git |
|---|---|---|
| `registry/sources.csv` | One row per source: type, trust level, licence, URL, checksum, status (AMA-23) | yes |
| `vocab/*.jsonl` | Categories, brands, models, symptoms, error codes | yes |
| `cards/*.json` | Repair cards: symptom → causes → steps, with evidence (AMA-33, [dataset card](cards/README.md)) | yes |
| `cases/*.jsonl` | Diagnostic cases for agent development (AMA-33) | yes |
| `raw/` | Downloaded or manually saved originals | **no** (copyrighted) |
| `sections/*.jsonl` | Section metadata: ID, heading path, type, page, checksum (AMA-25) | yes |
| `processed/` | Section text, extraction report | **no** (derived from raw) |
| `pipeline/` | Collector and KB pipeline (`uv run python -m pipeline --help`) | yes |

## Setup

```bash
cd data
uv sync                      # Python 3.11+, installs the pipeline dependencies
```

## Collecting sources (AMA-23)

1. Add a row to `registry/sources.csv` with `status=registered`. Required: `source_id` (`src:` + kebab-case, never renamed), `source_type`, `trust_level`, `title`, `publisher`, `url`, `language`, `category_ids`, `licence`.
2. Run `uv run python -m pipeline collect`. It respects `robots.txt`, waits 1.5 s between requests to the same host, saves the page as `raw/<slug>.html|pdf|json`, and fills `sha256`, `retrieved_at` and `status=collected`.
3. If a site refuses automated download, the collector prints `FAIL`. Open the URL in a browser, save the page as `raw/<slug>.html` (or the PDF as `raw/<slug>.pdf`) and run `collect` again: it only records the checksum.
4. Check everything: `uv run python ../contracts/validate.py --root .`

Rules:
- Raw files never enter git and are never redistributed. Answers show short quotes with a link to the original (NFR-07).
- iFixit content is CC BY-NC-SA 3.0: keep the author attribution from the page.
- Forums are not sources; they only inspire test queries. YouTube videos are not collected until the team decides.
- A source that changes content gets a **new** `source_id`; the old row becomes `superseded`.
- `excluded` rows keep their reason (for example video-only page, or unsafe advice found during screening).

## Extracting sections (AMA-25)

`uv run python -m pipeline extract` turns every `collected` source into sections:

- **HTML**: one section per heading. Samsung and iFixit use their main-content container; other sites go through trafilatura. Tables become one `| cell | cell |` line per row, so an error-code row is never split.
- **PDF**: one section per page (`page_start` = `page_end`), table rows first, then the text outside tables. Scanned PDFs without a text layer are out of scope (no OCR).
- Navigation, promotion lines ("Mua ngay", "Tư vấn ngay"), "related articles" blocks and iFixit page chrome are dropped. Sections under 40 characters are dropped.
- Section IDs are `<source_id>#sNNNN` in document order. The same raw file always gives the same IDs, so qrels and repair cards can point to them. A changed source gets a new `source_id` (see rules above), never new IDs under the old one.
- A document with less than 200 characters of text becomes `excluded` with the reason (video-only page, image-only page, container not found).
- `processed/extraction_report.csv` lists sections, characters, table rows, error-code sections and duplicates per source.

Result on 2026-12-06: 99 sources ingested, 821 sections (506 troubleshooting, 86 error-code tables, 65 procedures, 2 safety, 162 other), about 580k characters. 14 Samsung pages excluded: 13 video-only, 1 without the article container. 12 sections appear verbatim in more than one iFixit page; they are kept because each page is a separate source.

## Chunking (AMA-35)

Three strategies share one interface (`pipeline/chunk.py`); `configs/kb.yaml` picks the one used by a build. Chunks never cross a section, and chunk IDs are `<section_id>@<strategy>-NNN` (data-knowledge-base.md B3).

| Strategy | Rule |
|---|---|
| `section` | whole section |
| `fixed` | 200-word windows, 40 words overlap, inside a section |
| `table_rows` | one chunk per table row (with the header row); other lines grouped up to 1,200 characters |

`uv run python -m pipeline chunk` compares them on the extracted corpus (2026-12-06):

| Strategy | Chunks | Mean chars | Max chars | Table rows cut |
|---|---|---|---|---|
| section | 821 | 840 | 47,110 | 0 |
| fixed | 1,129 | 691 | 1,455 | 8 of 191 |
| table_rows | 1,168 | 651 | 1,642 | 0 |

`section` keeps one 47k-character section whole, beyond what an embedding model reads (512 tokens), and `fixed` cuts 8 table rows. Which one retrieves best is measured in M07.3.

## Building and loading the KB (AMA-39)

```bash
uv sync --extra dense --extra db                 # sentence-transformers, psycopg, pgvector
uv run python -m pipeline build                  # -> indexes/kb-<date>-<hash6>/ (about 1 min on CPU)
uv run python -m pipeline search "máy giặt không vắt" --category washer [--brand samsung] [--mode dense]
DATABASE_URL=postgresql://ama:ama@localhost:5432/ama uv run python -m pipeline load-db
```

- `build` writes an immutable index version (data-knowledge-base.md B2): chunks, sections, sources, cards, vocabularies, the `bm25s` index and the embeddings, plus a manifest with the config, input checksums and the embedding model revision. The same inputs give the same version name and identical files; an existing version is never overwritten.
- `search` reads the files, applies the model filter rule (B5) and returns sections (best chunk per section) with title, URL, source type and trust level. It is a check of the KB, not the retrieval module.
- `load-db` creates the `kb` schema (`pipeline/kb_schema.sql`) and replaces that version's rows in one transaction.

Build on 2026-12-06 (`kb-2026-12-06-c23214`): 99 sources, 821 sections, 1,168 chunks (`table_rows`), BM25 vocabulary 4,859 tokens, 1,168 vectors from `intfloat/multilingual-e5-small` (384 d, placeholder until AMA-37).

## Validating the KB (AMA-40)

`uv run python -m pipeline validate [--version <index_version>]` checks the registry, raw files, sections, model compatibility and the latest (or given) index version (data-knowledge-base.md B9). Blocking errors exit with code 1. On 2026-12-06 the full corpus gives 0 blocking errors and 1 warning (6 section texts shared by several iFixit pages). Checks that need git-ignored folders are skipped where those folders are absent, so CI (`.github/workflows/data.yml`) checks the committed metadata, runs the tests and runs `contracts/validate.py`.

Tests: `uv run pytest`. The PostgreSQL test runs only with `AMA_TEST_DATABASE_URL` set (see `pipeline/tests/test_db.py`).

## Current coverage (2026-12-06)

113 sources collected (99 ingested after extraction): 57 official support articles (Samsung VN, Daikin VN, Panasonic VN), 20 iFixit troubleshooting pages and 36 articles from Vietnamese retailers (FPT Shop, Điện Máy Xanh, Điện Máy Chợ Lớn).

| Category | Official | iFixit | Retailer | Brands covered |
|---|---|---|---|---|
| Washing machine | 19 | 8 | 11 | Samsung (official), LG, Panasonic |
| Refrigerator | 16 | 8 | 7 | Samsung, Panasonic (official), LG |
| Television | 18 | 4 | 8 | Samsung (official), LG, Sony |
| Air conditioner | 4 | 0 | 10 | Daikin, Panasonic (official), LG |

Known gaps:
- **LG and Sony official pages** refuse automated access, and **no official LG/Sony source is registered yet**. Their coverage comes from retailer articles. Save the official LG VN and Sony VN support pages or PDF manuals manually.
- **Model-level sources** exist only for 4 Samsung models (`vocab/models.jsonl`). Manuals for the other Tier 1 brands are downloaded manually from the brand sites.
- **Air conditioner** has no iFixit coverage and fewer sources than the other Tier 1 categories.
- Some Samsung pages hold only a video or images; extraction (AMA-25) marks them `excluded` with the reason.
- Tier 2 categories have no sources yet (planned after Tier 1, see device-coverage.md §5.1).
