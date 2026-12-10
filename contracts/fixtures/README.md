# Fixtures

Example records for the data schemas defined in AMA-11. They follow the same layout as the real dataset under `data/`:

| Path | Schema |
|---|---|
| `vocab/categories.jsonl` | `category.schema.json` |
| `vocab/brands.jsonl` | `brand.schema.json` |
| `vocab/models.jsonl` | `device-model.schema.json` |
| `vocab/symptoms.jsonl` | `symptom.schema.json` |
| `vocab/error_codes.jsonl` | `error-code.schema.json` |
| `registry/sources.csv` | `source.schema.json` (list columns separated by `;`) |
| `sections/*.jsonl` | `section.schema.json` (metadata only, no copyrighted text) |
| `cards/*.json` | `repair-card.schema.json` |

The content is **illustrative**. Section IDs and pages are placeholders until AMA-23 registers the real sources, and card text must be re-checked against those sources in AMA-33.

Validate with:

```bash
pip install jsonschema
python contracts/validate.py
```
