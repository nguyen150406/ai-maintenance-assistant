# data

Source registry, vocabularies, curated knowledge and the knowledge-base pipeline (Epics AMA-2, AMA-3). Schemas and ID rules: [`docs/04-ai/data-knowledge-base.md`](../docs/04-ai/data-knowledge-base.md) and [`contracts/schemas/`](../contracts/schemas/).

| Path | Content | In git |
|---|---|---|
| `registry/sources.csv` | One row per source: type, trust level, licence, URL, checksum, status (AMA-23) | yes |
| `vocab/*.jsonl` | Categories, brands, models, symptoms, error codes | yes |
| `raw/` | Downloaded or manually saved originals | **no** (copyrighted) |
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

## Current coverage (2026-12-06)

113 sources collected: 57 official support articles (Samsung VN, Daikin VN, Panasonic VN), 20 iFixit troubleshooting pages and 36 articles from Vietnamese retailers (FPT Shop, Điện Máy Xanh, Điện Máy Chợ Lớn).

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
