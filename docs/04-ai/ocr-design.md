# OCR design

Owner task: **AMA-12** (M03.2): pipeline and output contract. The candidate comparison section is added by AMA-26 (M03.1).

The OCR module turns one photo of a device (display panel or nameplate) into an `OcrResult`: KB ids for brand, model and error code, the text it read, and what is uncertain or missing. It never decides what the fault is; it only says what it read and how sure it is.

- Schema: [`contracts/schemas/ocr-result.schema.json`](../../contracts/schemas/ocr-result.schema.json)
- Fixtures: [`contracts/fixtures/modules/ocr_result.*.json`](../../contracts/fixtures/modules/)
- Check: `python contracts/validate.py` (also run in CI by `.github/workflows/data.yml`)

## 1. Pipeline

```
image ─► 1 preprocessing ─► 2 OCR ─► 3 entity extraction ─► 4 normalisation ─► 5 validation ─► OcrResult
```

| # | Stage | Does | Output | Can raise issue |
|---|---|---|---|---|
| 1 | Preprocessing | Fix EXIF rotation, grayscale/contrast; quality gate (blur, too dark, too small). Detect the image type (display panel / nameplate / unknown) for stage 3. No resize: the engine scales internally, and an extra downscale loses the detail that separates `5`/`S`. | Clean image, image type | `UNREADABLE_IMAGE` (stops the pipeline) |
| 2 | OCR | Run the engine chosen in M03.1 (OCR engine or VLM). Keep every text line with its engine score. | `raw_text`, lines + scores | `UNREADABLE_IMAGE` (no text), `ENGINE_ERROR` (crash/timeout) |
| 3 | Entity extraction | Find brand (known brand names), model (brand-specific model-number patterns) and error code (brand-specific code patterns) in the lines. | Raw strings per field | `MULTIPLE_CODES` |
| 4 | Normalisation | Upper-case, strip spaces/dashes, canonical brand spelling. For ambiguous glyphs (`5/S`, `0/O`, `1/I`, `8/B`, `2/Z`, `6/b`, `d/D`) generate **all** readings; never correct silently. | Readings per field | `AMBIGUOUS_CHARACTERS` |
| 5 | Validation | Map each reading to a KB id (`brand_id`, `model_id`, `error_code_id`, AMA-11). Readings with an id become `candidates`, best first; the rest stay only in `raw_text`. Set the field lists, `issues` and `status`. | Final `OcrResult` | `UNSUPPORTED_DEVICE`, `UNKNOWN_CODE` |

Stages 3–5 are deterministic Python; only stage 2 calls a model, so everything after the engine is unit-testable with fixed OCR text. If the engine fails, the module returns a `failed` result; it does not retry with another engine in the MVP.

## 2. Output contract

The base shape (`status`, `needs_user_confirmation`, `candidates`, `raw_text`) is the one proposed in AMA-17 and already used by the backend skeleton (AMA-28). AMA-12 adds `uncertain_fields`, `missing_fields`, `issues` and a nullable `confidence`.

| Field | Meaning |
|---|---|
| `status` | `ok`: every field found is certain. `uncertain`: something needs the user. `failed`: no usable device context (unreadable image, unsupported device, engine error). |
| `needs_user_confirmation` | `true` unless `status` is `ok`. On `failed` the user types the values in. |
| `candidates` | `{brand_id, model_id, error_code_id}` → list of `{value, display, confidence}`, best first. `value` is a KB id (`samsung:washer:5C`), `display` is what the user sees (`5C`). A field with no KB match is left out. |
| `raw_text` | All text read, `null` if nothing was read. Readings without a KB id are only here. |
| `uncertain_fields` | Fields read but ambiguous, several values, or not in the KB. |
| `missing_fields` | Fields not found in the image. |
| `issues` | `{code, field?, message}`: why the result is not `ok`. `message` is for developers, never shown to users. |

### Rules (checked by the schema)

1. `ok` ⇒ `needs_user_confirmation = false` and `uncertain_fields` empty. Any other status ⇒ `needs_user_confirmation = true`.
2. `uncertain` ⇒ at least one entry in `uncertain_fields`.
3. `failed` ⇒ at least one entry in `issues`.
4. Every candidate `value` matches the AMA-11 id pattern for its field (`common.schema.json`).

A field in `missing_fields` alone does not make the result uncertain: the agent asks for it as a normal question (for example, a display photo has no model number).

### Confidence

Engine scores are not calibrated probabilities, and a VLM usually gives none (`null`). So **consumers decide on `status` and the field lists, never on `confidence`**. Only the OCR module turns scores into statuses, with thresholds set in M03.3 from the OCR dev split and stored in config. `confidence` is kept for ranking candidates, logging and evaluation.

## 3. Error cases

| Case | `status` | Fields | `issues` | Fixture |
|---|---|---|---|---|
| Clear reading, all in KB (success) | `ok` | all in `candidates` | — | `ocr_result.ok.json` |
| Ambiguous glyph: `SC` or `5C` (low confidence) | `uncertain` | `error_code_id` uncertain | `AMBIGUOUS_CHARACTERS` | `ocr_result.uncertain.json` |
| Unreadable image (blur, dark, no text) | `failed` | all missing, `raw_text = null` | `UNREADABLE_IMAGE` | `ocr_result.failed.json` |
| Unsupported device (brand not in KB) | `failed` | read text kept in `raw_text`, no candidates | `UNSUPPORTED_DEVICE` | `ocr_result.unsupported_device.json` |
| Several codes on the display (`dE` + `CL`) | `uncertain` | `error_code_id` uncertain, one candidate per code | `MULTIPLE_CODES` | `ocr_result.multiple_codes.json` |
| Code read clearly but not in KB (supported brand) | `uncertain` | `error_code_id` uncertain, code only in `raw_text` | `UNKNOWN_CODE` | — |
| No code on a display photo | `ok` | `error_code_id` missing | — | — |
| Engine crash or timeout | `failed` | all missing | `ENGINE_ERROR` | — |

A code that is not in the KB is never dropped silently: it stays in `raw_text`, the field is `uncertain` and the user confirms it. Invalid uploads (wrong type, too large) are rejected by the API before OCR runs and never produce an `OcrResult`.

## 4. Interface

Proposed for the OCR section of `docs/03-api/module-interfaces.md` (§7, AMA-17), which already has this signature:

```python
class OcrEngine(Protocol):                      # backend/app/modules/ocr/interface.py
    def extract(self, image: bytes, hint: Slots) -> OcrResult: ...
```

- `image` is already type- and size-checked by `sessions`; `hint` is the device context the session already has and narrows extraction.
- Image and engine problems are **returned** as a `failed` result with an issue, never raised.
- **Mock:** `MockOcrEngine` returns a fixture from `contracts/fixtures/modules/`; any of the five files above can be returned by name (`load_fixture(OcrResult, "ocr_result.<case>")`).
- DTO changes for AMA-17/AMA-28: add `uncertain_fields`, `missing_fields`, `issues` to `OcrResult`, and make `OcrCandidate.confidence` `float | None = None` (in `api_models.py` and `openapi.yaml`).

## 5. How consumers use the result

- **Agent (M05):** `needs_user_confirmation` → show `candidates` and let the user pick or type; `UNREADABLE_IMAGE` → ask for a new photo; `UNSUPPORTED_DEVICE` → say the device is not supported; `model_id` in `missing_fields` → ask for the model number.
- **Retrieval (M04):** filter only on ids the user confirmed, or on candidates of an `ok` result.
- **API / frontend (M06):** the OCR upload response returns the result as is; the user's correction comes back through the session API as device context. OCR is not re-run on a correction.

## 6. Privacy

The contract has no serial-number field. `raw_text` may still contain one from a nameplate, so it is kept only in the session and must not be written to application logs.

With the engine chosen in section 7 (Claude Haiku 5.5 vision), the photo itself is sent to the Anthropic API; the user is told before upload.

## 7. Candidate comparison (AMA-26)

A smoke test, not an evaluation: 15 CC-licensed web photos, one run, no tuning. The formal comparison on the frozen OCR test split is AMA-53 (M07.2).

**Setup.** 13 appliance displays (LED/LCD/VFD, including seven-segment digits and letters), 1 printed remote label, 1 worn metal nameplate; 31 key strings in total. Labels, licences and URLs: [`eval/ocr_smoke/items.jsonl`](../../eval/ocr_smoke/items.jsonl). Images are downloaded to `eval/cache/` and not committed. Run: see [`eval/ocr_smoke/run.py`](../../eval/ocr_smoke/run.py). Raw outputs: [`eval/results/ocr_smoke/`](../../eval/results/ocr_smoke/). A key string counts as read if it appears in the engine output after upper-casing and removing everything but letters and digits; this is lenient (`11221` counts as `12:21`).

| Engine | Key strings read | Images fully read | Median time / image | Notes |
|---|---|---|---|---|
| PaddleOCR 3.8 (PP-OCRv6 medium det/rec, `lang="en"`) | **26/31 (84%)** | **12/15** | 9.2 s | CPU, oneDNN off |
| EasyOCR 1.7.2 (`en`) | 15/31 (48%) | 6/15 | 7.2 s | CPU |
| Qwen2-VL-2B-Instruct (local VLM, Apache-2.0) | 19/31 (61%) | 7/15 | 33.8 s | CPU, fp32, `max_pixels` 1024×28×28, load 140 s |
| **PaddleOCR, then Qwen2-VL on the whole photo** | **30/31 (97%)** | **14/15** | 118.9 s | counts a string if **either** engine read it: an upper bound, not the accuracy after choosing |

A hosted VLM (Groq) was not run: we kept to free, local options for now; `run.py groq` stays available.

Hardware: laptop CPU (Windows 11); all engines on CPU. Times are slow because PaddlePaddle 3.3 on Windows crashes with oneDNN on and runs without it; they are not representative of a Linux server.

**What we saw**

- PaddleOCR read the washing-machine LCD (`40 End 1000`), the seven-segment clock (`7:32`), mixed Japanese/digit panels (`3:36`) and the worn embossed nameplate. EasyOCR failed on most seven-segment text (`40 End 1000` → `Koeociioo`, `CLOCK` → `ELQEK`).
- PaddleOCR's misses are the seven-segment risk named in the backlog: yellow LED digits on a fridge (`38`, `21` not read), the segmented `K` in `CLOCK` read as `1`, and the boiler's `68` skipped. Its brand reading also dropped a letter (`VIESMANN`).
- The local VLM read three things PaddleOCR missed (fridge `38`/`21`, `VIESSMANN`, `CLOCK`) and gave clean text on labels and nameplates. But it failed on four seven-segment displays (`60`, `72`, `3:36`, `3:30`): on three of them it returned box coordinates instead of text, and elsewhere it often skipped the digits and kept only words (`22.5`, `12:21`, `62`, `68`, `1400` missed). It is also about 4× slower on CPU.
- Both OCR engines add noise lines (button labels, symbols); entity extraction (stage 3) has to pick the code by brand pattern, not by position.

**Decision (2026-12-17, superseded on 2026-12-20: see the next section)**

- **PaddleOCR is the stage-2 engine for the MVP** (decided 2026-12-17): best accuracy here, runs locally, Apache-2.0, no per-image cost, no image leaves the server.
- Drop EasyOCR as a candidate (same Apache-2.0 licence, clearly lower accuracy).
- **No VLM in the MVP.** The small local VLM is weakest exactly where a fallback was wanted (seven-segment digits), and it is slow on CPU. Revisit in AMA-53 if PaddleOCR's seven-segment accuracy is too low (a larger or hosted VLM, or fine-tuning); any VLM must still go through the ambiguity rules (it can invent characters).

**Risks**

- 15 web photos are cleaner and better framed than user photos; real accuracy will be lower.
- Seven-segment `5/S`, `1/7`, `K/1` errors remain: the normalisation rules (stage 4) and user confirmation are still required.
- PaddlePaddle on Windows needs oneDNN off; deployment should run on Linux.
- Recognition models are general text models; if AMA-53 shows seven-segment accuracy is too low, a fine-tuning decision is taken there.

### Decision (2026-12-20)

**Stage 2 uses Claude Haiku 5.5 vision** (`claude-haiku-5-5`, Anthropic API, through the LLM adapter), not PaddleOCR. Decided by the repo owner; the comparison above stays as measured.

- **Basis: a second smoke run by the owner** on a different set: 15 in-scope appliance photos (washer, air-conditioner and remote displays, an error display, model and service labels), 35 printed targets, the same image for both engines. Haiku vision read **33/35** (13/15 images fully), PaddleOCR **30/35** (10/15). PaddleOCR missed the only real error code (`Err` on a washer display) and read large LCD / seven-segment digits poorly: **3/7**, against 27/28 for the other printed targets. Haiku read all 7 digit targets and missed 2 nameplate strings.
- **Caveats.** The targets are Claude's readings of the photos, not verified by a member, so these numbers are not a benchmark and the images must not go into `data/benchmark/ocr` as labelled. That run's outputs are not in this repository: the files in `eval/results/ocr_smoke/` are the first run above (31 key strings; `vlm.jsonl` is the local Qwen2-VL-2B, not Haiku). The formal comparison stays AMA-53.
- **What changes.**
  - No PaddleOCR (or PaddlePaddle) dependency in the backend, and no local OCR model to load. Stages 1 and 3–5 do not change; the VLM still goes through the ambiguity rules, because it can invent characters, and `confidence` is `null` (section 2).
  - **Privacy: user photos leave the device and the server**, to the Anthropic API. The upload screen says so, and the extracted values are still used only after the user confirms them (`needs_user_confirmation`, FR-03). EXIF is stripped before sending.
  - Cost and latency are per image (one API call), and an API outage gives `ENGINE_ERROR` (section 3): the user types the code or model instead.

### Local alternative tried: PaddleOCR, then a VLM (not adopted)

Recorded 2026-12-21 as the free option that keeps photos on our server, in case the API's cost, privacy or availability becomes a problem. **It does not change the decision above.** PaddleOCR reads the photo, then Qwen2-VL-2B re-reads the whole photo; on the first smoke set this reaches 30/31 (table above). It was not run on the owner's set, so it cannot be compared with Haiku's 33/35. Reproduce with `run.py paddle+vlm`; the threshold, per-box and alignment checks below were one-off local runs whose scripts are not in the repository.

**Findings**

- The two make different mistakes, so together they miss only the boiler's `68`. Alternatives tried on the same photos were worse: lowering PaddleOCR's `text_det_thresh`/`text_det_box_thresh` (down to 0.1/0.2) read 26–27/31, and having the VLM re-read each PaddleOCR box read 28/31. Re-reading boxes cannot recover text that has no box, and on small crops the VLM invented text (`62` → `System`, `194` → `12345678`).
- PaddleOCR's scores separate noise only partly. Of its 137 lines, 11 score below 0.8 (mostly noise such as `cOo`, `WATEG`) and none holds a key string, so a 0.8 cut keeps 26/31; a 0.87 cut already loses `11221` (`12:21`). Wrong readings can still score high (`VIESMANN` 0.96). These are the same photos the threshold was picked on, so it is provisional.
- Straightening or enlarging the photo before PaddleOCR (PaddleOCR alone, same 15 photos):

  | Input | Key strings read | Images fully read | Median time / image | Change from the original |
  |---|---|---|---|---|
  | Original | 26/31 | 12/15 | 7.9 s | — |
  | Rotated by the median box tilt | 27/31 | 12/15 | 7.6 s + the first pass | gains `68` |
  | Enlarged ×1.5 | 27/31 | 12/15 | 16.1 s | gains `68`, `CLOCK`; loses `12:21` |
  | Enlarged ×2 | 25/31 | 10/15 | 26.0 s | gains `68`; loses `12:21`, `3:36` |

  Only one photo (the boiler) is tilted more than 3°, so this does not prove that rotation helps. On that photo the result is also unstable: `68` was read after rotating by 8.3° (canvas enlarged) and 12°, but not by 5°, 8° or 10° (canvas size kept), nor after a full perspective correction. Tilt is therefore not the only cause.

**How it would work, if adopted.** Stages 3–5 run on each reading and compare them per field:

| PaddleOCR | VLM | Result for the field |
|---|---|---|
| value A | value A | `A`, normal rules |
| value A, score ≥ 0.8 | nothing | `A`, normal rules (the VLM often skips digits, so silence is not evidence against A) |
| value A, score < 0.8 | nothing | `A` is a candidate, field is uncertain, `AMBIGUOUS_CHARACTERS` |
| value A | value B | both are candidates, field is uncertain, `AMBIGUOUS_CHARACTERS` |
| nothing | value B | `B` is a candidate, field is uncertain (the VLM can invent text) |

- If the VLM fails, PaddleOCR is used alone; if PaddleOCR fails, the result is `failed` with `ENGINE_ERROR`.
- Score: PaddleOCR lines under 0.8 (provisional) are marked uncertain, never deleted, so a faint error code becomes a question to the user instead of disappearing.
- Icons: entity extraction skips lines with no Latin letter and no digit; they stay in `raw_text`. The score cannot do this: the wash-tub icon is read as `山` with 0.98. Japanese/Chinese labels are skipped too.
- Alignment (not verified): if the median box tilt is above about 5°, rotate, read again and keep both readings.

**Why it is not ready**

- Latency: the VLM step is too slow on CPU for an interactive upload. Together the two take 118.9 s per photo, far more than the sum of the separate runs (43 s); the cause is not confirmed (possibly memory, with both models loaded on a 16 GB laptop). It needs a GPU or a hosted model; neither is measured yet.
- The VLM can invent text, which adds confirmations.
- None of the 15 photos has an error code as its target, so the gain on real codes (`5C`, `dE`) is unproven.

## 8. Open points

- Confidence thresholds: AMA-36 (M03.3).
- Tilted, glare, dark, blurred and distant photos, and real error codes (`5E`, `dE`, `E21`), are barely covered by the first smoke set (one tilted photo, no error code), and the second has one real error code: 20–30 phone photos, with the same display shot at 0°, 10°, 20° and 30°, are needed before AMA-53 whatever the engine.
- Nameplate models with regional variants: AMA-41 (M03.4) returns several `model_id` candidates; no contract change expected.
- The unsupported-device fixture uses a made-up brand (`ACME`); real out-of-scope brands come from the MVP coverage list (AMA-10).
