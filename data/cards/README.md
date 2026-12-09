# Dataset card: repair cards, error codes and diagnostic cases (AMA-33)

> **Status: draft, 2026-12-06.** Every card, code and case is `status: draft` and needs a check by a second member before it is used as ground truth (AMA-33 acceptance criteria). The checklist is at the end.

## Contents
| Set | Files | Size | Format |
|---|---|---|---|
| Repair cards | `cards/<category>_<slug>.json` | 33 cards, 187 causes, 344 steps (258 for the user, 86 technician-only) | `contracts/schemas/repair-card.schema.json` |
| Error codes | `vocab/error_codes.jsonl` | 94 codes | `contracts/schemas/error-code.schema.json` |
| Diagnostic cases | `cases/<category>.jsonl` | 24 cases | `contracts/schemas/diagnostic-case.schema.json` |

### Coverage (Tier 1)
| Category | Cards | Causes | Symptoms without a card | Error codes | Cases |
|---|---|---|---|---|---|
| Washer | 8 | 41 | none | Samsung 6 (official), LG 12, Panasonic 23 | 6 |
| Air conditioner | 7 (2 for Daikin E5, U4) | 31 | `no_power`, `remote_not_working` (no evidence) | Daikin 29 | 6 |
| Refrigerator | 9 | 66 | none | LG 17, Samsung 2 (official) | 6 |
| Television | 9 | 49 | `burning_smell` (only as escalation in other cards) | Sony 5 | 6 |

- Every card cites at least two sources. 31 of 33 cite at least one official source.
- Evidence references: 338 to official support articles, 256 to iFixit guides and 392 to retailer articles.
- Cases by safety decision: 9 ALLOW, 7 ALLOW_WITH_WARNING, 5 ESCALATE, 3 BLOCK. Languages: 20 Vietnamese (some without diacritics) and 4 English.

## How it was made
1. The sources are the 99 ingested sources of `registry/sources.csv` (AMA-23/AMA-25), and evidence points to their frozen section IDs.
2. One drafting pass per category with an LLM assistant. It read every section of the category, wrote causes and steps in its own words, and cited the sections that support each cause. Labels come from the cited text, not from model knowledge.
3. Rules applied (data-knowledge-base.md A4):
   - **Technician-only work.** Anything involving the sealed system, boards, motors, capacitors, wiring or opening panels is `technician_only`, with hazards.
   - **Conflicting sources.** When an official source and a retailer disagree, the official source wins. The conflict is written in the evidence `note`, because the card schema has no `notes` field.
   - **Unsafe advice.** Retailer and iFixit tips that are unsafe for a home user were dropped or turned into technician steps, for example forcing a door open, tapping the TV, oiling a fan motor or replacing a wall socket.
4. Cases are written in a user's words. A check confirmed that no case contains a symptom synonym or a five-word sequence from a card (leakage rule A4.8).
5. All files pass `contracts/validate.py` (schemas and references) and `pipeline validate`. The KB build indexes the cards as `curated_repair_card` documents (`kb-2026-12-10-53593f`: 132 documents, 1,070 sections, 1,349 chunks).

## Known gaps
- **No official LG, Sony or Panasonic error-code source.** Those codes come from retailer articles. Samsung washer codes 4C and UE are not in the corpus; 5C and Ub are, from the official page.
- **Daikin retailer tables disagree with each other.** For the U codes, H7, H9, LC, C4, C5, CJ and AF, fptshop and dmx give different meanings. The dmx meanings are used, and the conflict is noted on each code. Where the official Daikin page lists the code for residential units, its label agrees with dmx and it is cited first. A7, A9, AF and H7 appear on the official page only for commercial units (SkyAir, VRV), which are not ingested, so they rest on retailer tables. AA was dropped: it is a commercial-only code with no other source.
- **13 Samsung pages are video-only and excluded.** Refrigerator no-ice, bad smell and noise therefore rest on iFixit and retailers.
- **Few models.** `models.jsonl` has only 4 Samsung models, so no case uses an air-conditioner or refrigerator `model_id`.

## Reviewer checklist (second member)
For each card: open the cited sections (`processed/sections/<slug>.jsonl` or the source URL) and confirm that each cause, `confirm_by` and step is supported, that the step order is sensible and that `actor`/`safety_level` follow A4. Then add your role to `reviewed_by` and set `status: reviewed`.

Decisions to take while reviewing:
1. **Sony blink codes** are written `RED-BLINK-<n>` (no rule existed). The OCR/normalizer must produce the same form.
2. **Display states as codes.** Samsung refrigerator `OFOF` (demo mode) and `8888` (display fault) are display states, not fault codes. Keep them in the error-code vocabulary or not?
3. **LG refrigerator codes** `15` (probably a typo in the source) and `DL` (vague meaning) need an official LG source. LG washer `0E` uses a zero in the sources, while the display shows the letter O; consider an alias `OE`.
4. **Refrigerant smell** in refrigerator `escalate_if` uses hazard `gas` (flammable R600a, so BLOCK + ventilate), not `refrigerant`. Confirm with the Safety Gate owner (AMA-15).
5. **Weak evidence to re-check:**
   - `card:television:screen-flicker` / `tv_hardware`;
   - `card:television:no-power` / `remote_or_button` (the Samsung section is about the standby light);
   - `card:air_conditioner:bad-smell` (mostly Daikin remote features);
   - `card:air_conditioner:noisy` (2 causes);
   - Daikin `U0` → `not_cooling` (an inference).
6. **Samsung `SUD`** comes from a page tagged for WW80J4233; `applies_to_models` is left empty because the content is generic for front loaders.
