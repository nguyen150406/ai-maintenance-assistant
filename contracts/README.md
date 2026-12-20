# contracts

JSON Schemas (`schemas/`) and example payloads (`fixtures/`) shared by modules, mocks and tests. Defined in AMA-11, AMA-12, AMA-13, AMA-27 and consolidated in AMA-17.

Data schemas (AMA-11): `common`, `category`, `brand`, `device-model`, `symptom`, `error-code`, `source`, `section`, `repair-card`; `diagnostic-case` (AMA-33); `retrieval-query` (AMA-62). Check records with `python contracts/validate.py` (see `fixtures/README.md`).

- `fixtures/modules/`: one example per in-process module interface (docs/03-api/module-interfaces.md, AMA-17).
- `check_openapi.py`: checks `$ref`s and examples in `docs/03-api/openapi.yaml`.

Module contracts: `ocr-result` (AMA-12), with fixtures in `fixtures/modules/ocr_result.*.json`; also checked by `validate.py`.
