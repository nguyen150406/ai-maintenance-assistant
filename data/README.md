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

- **HTML**: one section per heading. Samsung, iFixit, Điện máy Xanh, MediaMart, Sunhouse, Toshiba and Midea are parsed from their main-content container, with page chrome (related links, product cards, image captions) removed; trafilatura drops every heading of some Điện máy Xanh articles. Sunhouse marks headings as paragraphs set wholly in bold; these are read as headings. Daikin's code lookup keeps only the residential tab and makes each code a section. Other sites go through trafilatura, whose image captions (italic lines) and markdown escapes are removed. Tables become one `| cell | cell |` line per row, so an error-code row is never split. A "heading" over 120 characters is kept as text: Điện máy Xanh puts the article intro in `<h2>` (real headings are at most ~100 characters). Its decorative heading numbers (`<span class="dropcap">`) are removed.
- **PDF**: one section per page (`page_start` = `page_end`), table rows first, then the text outside tables. Scanned PDFs without a text layer are out of scope (no OCR).
- Navigation, promotion lines ("Mua ngay", "Tư vấn ngay"), sign-offs ("Hy vọng…", "Bài viết trên đây…"), "related articles", summary and product-suggestion blocks, and iFixit page chrome are dropped. So are lines that hold only a link ("Website: https://…", video URLs) or no word at all (lone bullets, zero-width spaces), and Samsung's screenshot disclaimer. Sales words that also occur in repair advice ("liên hệ ngay", "siêu thị", "hotline") drop a line only when it has no advice ("khắc phục", "bảo hành", "kỹ thuật"…). Sections under 40 characters, or holding only a lead-in line ending in ":", are dropped.
- Section IDs are `<source_id>#sNNNN` in document order. The same raw file always gives the same IDs, so qrels and repair cards can point to them. A changed source gets a new `source_id` (see rules above), never new IDs under the old one.
- A document with less than 100 characters of text (Bosch's pages about a single code have 110 to 170) becomes `excluded` with the reason (video-only page, image-only page, container not found).
- `processed/extraction_report.csv` lists sections, characters, table rows, error-code sections and duplicates per source.

Result on 2026-12-10: 99 sources ingested, 883 sections (500 troubleshooting, 135 error-code tables, 68 procedures, 2 safety, 178 other), about 522k characters. 14 Samsung pages excluded: 13 video-only, 1 without the article container. 12 sections appear verbatim in more than one iFixit page; they are kept because each page is a separate source.

On 2026-12-22, with 586 more sources: 685 sources ingested, 5,771 sections (3,389 troubleshooting, 594 error-code tables, 599 procedures, 99 safety, 1,090 other). The sections of the earlier sources did not change.

## Chunking (AMA-35)

Three strategies share one interface (`pipeline/chunk.py`); `configs/kb.yaml` picks the one used by a build. Chunks never cross a section, and chunk IDs are `<section_id>@<strategy>-NNN` (data-knowledge-base.md B3).

| Strategy | Rule |
|---|---|
| `section` | whole section |
| `fixed` | 200-word windows, 40 words overlap, inside a section |
| `table_rows` | one chunk per table row (with the header row); other lines grouped into as few parts of up to 1,200 characters as possible, of about equal size (no short last part), never cut inside a line (a longer line is split after a sentence end), and a lead-in line ending in ":" kept with the lines it introduces |

`uv run python -m pipeline chunk` compares them on the extracted corpus (2026-12-10):

| Strategy | Chunks | Mean chars | Max chars | Table rows cut |
|---|---|---|---|---|
| section | 883 | 700 | 6,722 | 0 |
| fixed | 1,095 | 618 | 1,345 | 10 of 194 |
| table_rows | 1,162 | 566 | 1,317 | 0 |

`section` keeps sections of up to 6.7k characters whole, beyond what an embedding model reads (512 tokens), and `fixed` cuts 10 table rows. Which one retrieves best is measured in M07.3.

## Building and loading the KB (AMA-39)

```bash
uv sync --extra dense --extra db                 # sentence-transformers, psycopg, pgvector
uv run python -m pipeline build                  # -> indexes/kb-<date>-<hash6>/ (about 1 min on CPU)
uv run python -m pipeline search "máy giặt không vắt" --category washer [--brand samsung] [--mode bm25|tfidf|dense]
DATABASE_URL=postgresql://ama:ama@localhost:5432/ama uv run python -m pipeline load-db
```

- `build` writes an immutable index version (data-knowledge-base.md B2): chunks, sections, sources, cards, vocabularies, the `bm25s` index and the embeddings, plus a manifest with the config, input checksums and the embedding model revision. The same inputs give the same version name and identical files; an existing version is never overwritten.
- `search` reads the files, applies the filters (B5) and returns sections (best chunk per section) with title, URL, source type and trust level. It is the KB-side baseline (see AMA-42 below), not the retrieval module.
- `load-db` creates the `kb` schema (`pipeline/kb_schema.sql`) and replaces that version's rows in one transaction.

Build on 2026-12-10 (`kb-2026-12-10-329bde`): 99 sources, 883 sections, 1,162 chunks (`table_rows`), BM25 vocabulary 4,757 tokens, 1,162 vectors from `intfloat/multilingual-e5-small` (384 d, placeholder until AMA-37).

Build on 2026-12-22 (`kb-2026-12-22-a23a3a`): 685 sources and 33 cards, 5,958 sections, 8,395 chunks, BM25 vocabulary 8,244 terms. `search` and the app take the newest index in `indexes/` unless a version is given; the dev experiments before KB2 stay on `kb-2026-12-10-53593f`.

## Lexical analyzers (AMA-64)

`pipeline/analyze.py` turns text into BM25 terms. `lexical.analyzer` in `configs/kb.yaml` picks one; the manifest records it and `search` analyses the query with the same one.

| Spec | Terms |
|---|---|
| `v1` | NFC, lower-case, `\w+` syllables (first build; baseline) |
| `syllable` | v1 + one tone-mark placement ("hoà" = "hòa") + technical tokens kept whole: "F-07", "WM-1234", "WW90T554DAW/SV" become `f07`, `wm1234`, `ww90t554dawsv` (+ `ww90t554daw`), so "F07" matches "F-07" |
| `word` | `syllable` with Vietnamese word segmentation (pyvi): "máy giặt" -> `máy_giặt` |
| `+fold` | also index every term without diacritics, so "may giat khong vat" matches "máy giặt không vắt" |
| `+stop` | drop Vietnamese and English function words ("và", "của", "the"…); "không" is kept |

The default stays `v1` until the analyzers are compared on the dev queries (AMA-62); the choice and its numbers go into an ADR.

## Lexical baselines and filters (AMA-42)

```bash
uv run python -m pipeline search "may giat bao loi UE" --mode bm25 --analyzer syllable+fold --k1 1.2 --b 0.6
uv run python -m pipeline search "washer won't drain" --mode tfidf --error-code samsung:washer:4C
uv run python -m pipeline search "không vắt" --model samsung:ww90t554daw --source-types official_support_article
```

- `pipeline/lexical.py`: `BM25` (bm25s, `k1`/`b`) and `TfIdf` (scikit-learn cosine, sublinear tf) over any analyzer. `search` builds them in memory from the version's chunks (under a second), so analyzers and parameters vary without a new build; with the version's own settings the scores equal the stored `bm25/` index (tested).
- Filters are the retrieval contract's: `category_id`, `brand_id`, `model_id`, `error_code_id`, `source_types`. B5: a source with no brand or model list matches every brand or model; an error code implies its brand and category.
- Results are sections (MaxP over chunks) with the contract's fields: `section_id`, `document_id`, `rank`, `score`, `stage_scores`, `title`, `heading_path`, `page`, `url`, `source_type`, `trust_level`, `text`.
- The backend retrieval module can import these or take them over; they live here so the build and the experiments share one analyzer.

## Retrieval test collection (AMA-62)

`benchmark/retrieval/`: dev queries, pools, judgments and qrels, with `pipeline pool`, `judge` and `qrels`. See its README.

## Validating the KB (AMA-40)

`uv run python -m pipeline validate [--version <index_version>]` checks the registry, raw files, sections, model compatibility and the latest (or given) index version (data-knowledge-base.md B9). Blocking errors exit with code 1. On 2026-12-06 the full corpus gives 0 blocking errors and 1 warning (6 section texts shared by several iFixit pages). Checks that need git-ignored folders are skipped where those folders are absent, so CI (`.github/workflows/data.yml`) checks the committed metadata, runs the tests and runs `contracts/validate.py`.

Tests: `uv run pytest`. The PostgreSQL test runs only with `AMA_TEST_DATABASE_URL` set (see `pipeline/tests/test_db.py`).

## Current coverage (2026-12-22)

685 sources are in the KB, for 26 kinds of appliances and 53 brands: 171 official support articles (Bosch, Samsung, Sunhouse, Toshiba, Casper, Karofi, Ariston, Panasonic, Daikin, Midea; Vietnamese sites), 53 iFixit pages and 461 articles from Vietnamese retailers (FPT Shop, Điện Máy Chợ Lớn, Điện Máy Xanh, MediaMart). 582 are in Vietnamese, 103 in English.

| Category | Official | iFixit | Retailer | Error codes | Brands with the most sources |
|---|---|---|---|---|---|
| Washing machine | 35 | 8 | 41 | 380 | Bosch, Samsung, Toshiba, Electrolux, Aqua, LG and 11 more |
| Air conditioner | 16 | 0 | 44 | 802 | Casper, Daikin, Toshiba, Panasonic, Sharp, Midea and 15 more |
| Refrigerator | 24 | 8 | 26 | 227 | Toshiba, Samsung, Bosch, Panasonic, Hitachi, Electrolux and 6 more |
| Television | 23 | 4 | 23 | 15 | Samsung, Casper, Sony, TCL, LG, Xiaomi and 3 more |
| Dishwasher | 18 | 8 | 19 | 145 | Bosch, Candy, Electrolux, Panasonic, Toshiba, Teka and 3 more |
| Induction / infrared cooktop | 6 | 0 | 33 | 30 | Sunhouse, Kangaroo, Bosch, Sanaky, Philips, Midea |
| Robot vacuum | 0 | 11 | 23 | 0 | Xiaomi, Ecovacs, Dreame |
| RO water purifier | 17 | 0 | 16 | 32 | Karofi, Sunhouse, A. O. Smith, Kangaroo, Toshiba |
| Clothes dryer | 2 | 8 | 21 | 161 | Electrolux, Bosch, Samsung, LG, Candy, Whirlpool and 2 more |
| Water heater | 10 | 0 | 19 | 0 | Ariston, Ferroli, Panasonic, Sunhouse |
| Rice cooker | 0 | 0 | 24 | 170 | Cuckoo, Sharp, Sunhouse, Toshiba, Panasonic, Tiger and 4 more |
| Air fryer | 1 | 0 | 20 | 0 | Philips, Xiaomi, LocknLock, Sunhouse |
| Vacuum cleaner | 3 | 0 | 17 | 0 | Bosch, Dyson, Deerma, Roidmi, Kangaroo |
| Fan | 2 | 0 | 16 | 0 | Sunhouse |
| Air purifier | 0 | 0 | 18 | 38 | Daikin, Samsung, Sharp, Coway, Electrolux, Hitachi and 4 more |
| Blender | 0 | 6 | 10 | 0 | — |
| Freezer | 1 | 0 | 15 | 0 | Alaska, Sanaky, Hòa Phát, Darling, Aqua, Bosch |
| Dehumidifier | 0 | 0 | 12 | 50 | Sharp, Electrolux, Panasonic, FujiE, Whirlpool |
| Range hood | 3 | 0 | 8 | 0 | Bosch, Sunhouse |
| Air cooler | 2 | 0 | 9 | 0 | Sunhouse, Honeywell |
| Iron | 0 | 0 | 11 | 0 | Philips |
| Oven | 4 | 0 | 7 | 0 | Bosch |
| Water dispenser | 2 | 0 | 8 | 0 | Sunhouse, Karofi |
| Pressure cooker | 1 | 0 | 8 | 0 | Sunhouse |
| Kettle | 0 | 0 | 8 | 0 | Xiaomi |
| Room heater | 1 | 0 | 5 | 0 | Sunhouse |

The brand IDs of a source are set only when the page is about that brand; a page with none applies to every brand. The 1,956 error codes added on 2026-12-22 were read from the pages by Claude Haiku 5.5 and no member has checked them yet.

Known gaps:
- **LG and Sony official pages** refuse automated access, and **no official LG/Sony source is registered yet**. Their coverage comes from retailer articles. Save the official LG VN and Sony VN support pages or PDF manuals manually.
- **Model-level sources** exist only for 4 Samsung models (`vocab/models.jsonl`).
- **Error codes** are missing for 15 kinds of appliances, robot vacuums and water heaters among them.
- Problems without a good source: see the list in `eval/results/kb2-more-appliances/README.md`.
- 41 pages are `excluded`, each with its reason: only a video or images, nothing about repair, a copy of another page, or advice that a user must not follow.
