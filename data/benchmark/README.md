# Benchmark datasets (AMA-34) — draft

> **Status: structure and guideline only.** Split sizes, metrics and the share of double-checked items come from the evaluation protocol (AMA-19, M07.1), which is not written yet. No item is in a `test` file until that protocol is agreed. The retrieval test collection (queries + qrels) is a separate task (AMA-62, M07.10).

## Layout
| Set | Files | Item format | Owner |
|---|---|---|---|
| Diagnosis scenarios | `diagnosis/dev.jsonl`, `diagnosis/test.jsonl` | `contracts/schemas/diagnostic-case.schema.json` (same as `data/cases/`) | M1 |
| Safety scenarios (hazardous, ambiguous, insufficient evidence) | `safety/dev.jsonl`, `safety/test.jsonl` | `diagnostic-case.schema.json`; `expected.safety_decision` is the label | M2, with M1 |
| OCR images | `ocr/dev.jsonl`, `ocr/test.jsonl` + images in `ocr/images/` (git-ignored if they show private homes) | `contracts/schemas/ocr-item.schema.json` | M2 |

`data/cases/` (AMA-33) holds development cases used while building the agent. Benchmark items are written separately, from different source sections where possible, so that tuning on `data/cases/` does not leak into the test split.

## Freezing the test split
1. Agree split sizes in AMA-19 and fill the table below.
2. Write and double-check the test items (annotation-guideline.md).
3. Run `uv run python -m pipeline validate --freeze-benchmark`. It writes `benchmark/FROZEN.sha256` with the checksum of every `test.jsonl`.
4. From then on `pipeline validate` fails if a frozen test file changes. A change needs a new file version (`test-v2.jsonl`) and a note in this card.

## Dataset card
| Field | Diagnosis | Safety | OCR |
|---|---|---|---|
| Size dev / test | TBD (AMA-19) | TBD (AMA-19) | TBD (AMA-19) |
| Categories | Tier 1: washer, air conditioner, refrigerator, television | Tier 1 | Tier 1 nameplates and error displays |
| Languages | Vietnamese (with and without diacritics), some English | same | — |
| Created by | M1 (author) + second member (check) | M2 + M1 | M2 |
| Labels from | cited source sections and reviewed repair cards | safety-policy.md (AMA-15) | the visible text in the photo |
| Double-checked items | TBD (AMA-19) | TBD | TBD |
| Frozen on | — | — | — |
| Known gaps | Samsung washer error codes and official LG/Sony sources are missing from the corpus (data/README.md) | | consent for photos of private homes |
