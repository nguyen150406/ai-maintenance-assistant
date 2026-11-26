# Data & Knowledge Base Design

- **Status:** Part A proposed — pending review by Member 2 and Member 3
- Part A (data & domain schema): **AMA-11**, Member 1 · Reviewers: Member 2 (OCR/agent), Member 3 (ERD)
- Part B (knowledge base architecture): **AMA-24**, Member 1 — written later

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
> Written in AMA-24 (storage, chunk metadata, versioning, provenance).
