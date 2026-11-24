# Sequence Diagrams

- **Jira:** AMA-16 · **Owner:** Member 3 · **Status:** Draft

Each flow must match the OpenAPI contract (AMA-17) and the FSM (AMA-14).

## 1. Diagnosis from a photo (OCR → confirm → retrieve → diagnose)
```mermaid
sequenceDiagram
  actor U as User
  participant FE as Frontend
  participant API as Backend
  participant OCR
  participant AG as Agent/FSM
  U->>FE: Upload photo of display
  FE->>API: POST /ocr
  API->>OCR: extract(image)
  OCR-->>API: OcrResult (needs_user_confirmation?)
  API-->>FE: brand/model/error code
  Note over U,AG: TODO: confirm, start session, retrieve, ask follow-up
```

## 2. Diagnosis from text description
> TODO

## 3. Safety block / escalation
> TODO

## 4. Escalation to technician work order
> TODO
