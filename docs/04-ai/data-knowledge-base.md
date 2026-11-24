# Data & Knowledge Base Design

- **Status:** Draft
- Part A (data & domain schema): **AMA-11**, Member 1 · Reviewers: Member 2 (OCR/agent), Member 3 (ERD)
- Part B (knowledge base architecture): **AMA-24**, Member 1 — written later

---

# Part A — Data & Domain Schema (AMA-11)

> Fill each section, then delete the `> TODO` lines. Schemas go in `contracts/schemas/`, examples in `contracts/fixtures/`.

## A1. Entities
| Entity | Description | Key fields |
|---|---|---|
| DeviceCategory | e.g. washing machine | `category_id`, name |
| Brand | Manufacturer | `brand_id`, name, aliases |
| DeviceModel | Model + regional variants | `model_id`, brand_id, category_id, model_code, variants |
| ErrorCode | Brand/model-scoped code | `error_code_id`, code, brand_id, applicable models, meaning |
| Symptom | User-observable problem | > TODO |
| FaultHypothesis | Possible cause | > TODO |
| Procedure / Step | Troubleshooting step | > TODO incl. safety level |
| Document | Source document | `document_id`, registry source_id, version, language |
| EvidenceRef | Pointer into a document | document_id, page/section, chunk_id |

## A2. Identifier and naming rules
> TODO: ID format (e.g. `brand:samsung`, `model:samsung:WW90T`), normalisation of codes (upper-case, no spaces), aliases.

## A3. Relationships
```mermaid
erDiagram
  BRAND ||--o{ DEVICE_MODEL : makes
  DEVICE_CATEGORY ||--o{ DEVICE_MODEL : groups
  DEVICE_MODEL }o--o{ ERROR_CODE : "applies to"
  ERROR_CODE ||--o{ FAULT_HYPOTHESIS : suggests
  FAULT_HYPOTHESIS ||--o{ PROCEDURE : "resolved by"
  PROCEDURE }o--o{ EVIDENCE_REF : "supported by"
```
> TODO: confirm with Member 3 so the application ERD (AMA-18) uses the same identifiers.

## A4. Rules
- Every fault hypothesis and procedure must reference at least one EvidenceRef.
- The same code means different things for different brands — never look up a code without brand (and model when available).
- > TODO

## A5. Examples
- [ ] `contracts/fixtures/samsung_washer_5C.json`
- [ ] 2–4 more examples from other brands/categories chosen in AMA-10

---

# Part B — Knowledge Base Architecture (AMA-24)
> Written in AMA-24 (storage, chunk metadata, versioning, provenance).
