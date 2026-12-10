# contracts

JSON Schemas (`schemas/`) and example payloads (`fixtures/`) shared by modules, mocks and tests. Defined in AMA-11, AMA-12, AMA-13, AMA-27 and consolidated in AMA-17.

- `fixtures/modules/`: one example per in-process module interface (docs/03-api/module-interfaces.md, AMA-17).
- `check_openapi.py`: checks `$ref`s and examples in `docs/03-api/openapi.yaml`.
