"""OCR engine on Claude Haiku 5.5 vision (AMA-12 contract, docs/04-ai/ocr-design.md).

Stage 2 (reading the photo) is one Messages API call with structured output, through the llm
module's AnthropicClient. Stages 3-5 (map readings to KB ids, set status, fields and issues) are
plain Python on the device catalogue. Engine problems are returned as a `failed` result, never
raised (ocr-design.md §4). `raw_text` may hold a serial number: never log it (§6).
"""

from __future__ import annotations

import base64
import io
import json
import re
from dataclasses import dataclass

from PIL import Image

from app.core.api_models import OcrCandidate, OcrField, OcrIssue, OcrResult
from app.core.errors import ModuleError
from app.core.types import Slots
from app.modules.devices.interface import Catalog
from app.modules.llm.providers.anthropic import AnthropicClient

FIELDS: tuple[OcrField, ...] = ("brand_id", "model_id", "error_code_id")
KINDS: dict[str, OcrField] = {"brand": "brand_id", "model": "model_id", "error_code": "error_code_id"}

# Stage 1 gate, set on the 15 smoke photos: their short side is >= 240 px and their 99th-percentile
# brightness >= 163 (a lit display on a black panel included); the same photos at 15% brightness are
# <= 38. Blur is left to the model: sharpness scores of sharp and blurred photos overlapped.
MIN_SIDE, DARK_P99 = 100, 40

PROMPT = """You read photos of home appliances (display panels and nameplates) for a repair assistant.
Return:
- raw_text: all visible text, one text region per line, exactly as shown; "" if no text is readable.
- readings: the brand name, the model number and the error codes you can see, each once. kind is \
"brand", "model" or "error_code"; text is exactly as shown; confidence (0 to 1) that the text is right; \
alternatives are other readings of the same characters when glyphs are ambiguous (5/S, 0/O, 1/I/7, \
8/B, 2/Z, 6/b, d/D on seven-segment displays), else [].
The brand is the manufacturer name or logo, not a feature or programme label. An error code is a \
short code on a display (e.g. 5C, E21, dE, F07). Times, temperatures, spin speeds and programme \
names are not error codes. Never guess characters you cannot see."""

_TEXT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["text", "confidence"],
    "properties": {"text": {"type": "string"}, "confidence": {"type": "number"}},
}
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["raw_text", "readings"],
    "properties": {
        "raw_text": {"type": "string"},
        "readings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["kind", "text", "confidence", "alternatives"],
                "properties": {
                    "kind": {"enum": list(KINDS)},
                    "text": {"type": "string"},
                    "confidence": {"type": "number"},
                    "alternatives": {"type": "array", "items": _TEXT},
                },
            },
        },
    },
}


@dataclass(frozen=True)
class Reading:
    field: OcrField
    text: str
    confidence: float
    alternatives: list[tuple[str, float]]


class ClaudeOcrEngine:
    def __init__(self, claude: AnthropicClient, catalog: Catalog, max_tokens: int = 4096):
        self.claude, self.catalog, self.max_tokens = claude, catalog, max_tokens

    def extract(self, image: bytes, hint: Slots) -> OcrResult:
        if reason := quality_problem(image):  # no API call for a photo nobody can read
            return _result("failed", {}, None, [], list(FIELDS), [_issue("UNREADABLE_IMAGE", None, reason)])
        try:
            raw_text, readings = self._read(image)
        except (ModuleError, ValueError, KeyError, TypeError) as e:  # LlmError/LlmUnavailable, bad output
            return _result("failed", {}, None, [], list(FIELDS), [_issue("ENGINE_ERROR", None, repr(e))])
        if not raw_text.strip():
            issue = _issue("UNREADABLE_IMAGE", None, "No text read.")
            return _result("failed", {}, None, [], list(FIELDS), [issue])
        return self._map(raw_text, readings, hint)

    # stage 2
    def _read(self, image: bytes) -> tuple[str, list[Reading]]:
        # sessions already rotated, stripped and shrank the photo under the API's 5 MB limit (clean_image)
        media_type = "image/png" if image.startswith(b"\x89PNG") else "image/jpeg"  # sessions sniffed it
        data = base64.standard_b64encode(image).decode("ascii")
        response = self.claude.create(
            {
                "model": self.claude.model,
                "max_tokens": self.max_tokens,
                "system": PROMPT,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {"type": "base64", "media_type": media_type, "data": data},
                            },
                            {"type": "text", "text": "Read this photo."},
                        ],
                    }
                ],
                "output_config": {
                    "effort": self.claude.effort,
                    "format": {"type": "json_schema", "schema": SCHEMA},
                },
            }
        )
        if response.stop_reason != "end_turn":  # refusal, max_tokens: no valid JSON to trust
            raise ValueError(f"stop_reason {response.stop_reason}")
        out = json.loads("".join(b.text for b in response.content if b.type == "text"))
        readings = [
            Reading(
                KINDS[r["kind"]],
                r["text"],
                _clamp(r["confidence"]),
                [
                    (a["text"], _clamp(a["confidence"]))
                    for a in r["alternatives"]
                    if _norm(a["text"]) != _norm(r["text"])  # case-only variants are not ambiguous
                ],
            )
            for r in out["readings"]
        ]
        return out["raw_text"], readings

    # stages 3-5
    def _map(self, raw_text: str, readings: list[Reading], hint: Slots) -> OcrResult:
        candidates: dict[OcrField, list[OcrCandidate]] = {}
        uncertain: list[OcrField] = []
        issues: list[OcrIssue] = []
        brand_id, category_id = hint.brand_id, hint.category_id

        def flag(field: OcrField, code: str | None = None, message: str = "") -> None:
            if field not in uncertain:
                uncertain.append(field)
            if code:
                issues.append(_issue(code, field, message))

        for field in FIELDS:  # brand first: it narrows the model and code lookups
            mine = [r for r in readings if r.field == field]
            for r in mine:
                found = [
                    OcrCandidate(value=value, display=text, confidence=conf)
                    for text, conf in [(r.text, r.confidence), *r.alternatives]
                    for value in self._lookup(field, text, brand_id, category_id)
                ]
                for c in found:
                    if c.value not in [x.value for x in candidates.get(field, [])]:
                        candidates.setdefault(field, []).append(c)
                if r.alternatives:
                    flag(field, "AMBIGUOUS_CHARACTERS", f"{r.text!r} could also read as {r.alternatives}.")
                if found:
                    continue
                if field == "brand_id":
                    flag(field, "UNSUPPORTED_DEVICE", f"Brand {r.text!r} is not in the KB.")
                elif field == "error_code_id":
                    flag(field, "UNKNOWN_CODE", f"Code {r.text!r} is not in the KB for this device.")
                else:
                    flag(field)
            if field == "error_code_id" and len({_norm(r.text) for r in mine}) > 1:
                flag(field, "MULTIPLE_CODES", "Several codes on the display; the user picks one.")
            if len(candidates.get(field, [])) > 1:
                flag(field)
            if field == "brand_id" and candidates.get("brand_id"):
                brand_id = candidates["brand_id"][0].value
        for field in candidates:
            candidates[field].sort(key=lambda c: -c.confidence)

        missing = [f for f in FIELDS if not any(r.field == f for r in readings)]
        if any(i.code == "UNSUPPORTED_DEVICE" for i in issues) and "brand_id" not in candidates:
            return _result("failed", {}, raw_text, uncertain, missing, issues)
        return _result("uncertain" if uncertain else "ok", candidates, raw_text, uncertain, missing, issues)

    def _lookup(self, field: OcrField, text: str, brand_id: str | None, category_id: str | None) -> list[str]:
        t = _norm(text)
        if not t:
            return []
        if field == "brand_id":
            return [
                b.brand_id
                for b in self.catalog.brands(category_id)
                if t in (_norm(b.name), _norm(b.brand_id))
            ]
        if field == "model_id":
            models = self.catalog.models(category_id, brand_id, None, 100_000)
            return [m.model_id for m in models if t in {_norm(n) for n in [m.model_code, *m.variants]}]
        codes = self.catalog.error_codes(category_id, brand_id, None)
        return [e.error_code_id for e in codes if t in {_norm(c) for c in [e.code, *e.aliases]}]


def quality_problem(image: bytes) -> str | None:
    """Why the photo cannot be read (too small, too dark), or None. Undecodable bytes pass: sessions
    already rejects those."""
    try:
        with Image.open(io.BytesIO(image)) as img:
            w, h = img.size
            if min(w, h) < MIN_SIDE:
                return f"Image too small ({w}x{h} px); take the photo closer."
            hist = img.convert("L").histogram()
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    if sum(hist[DARK_P99:]) < 0.01 * sum(hist):  # 99% of pixels darker than DARK_P99
        return "Image too dark; turn on a light or use the flash."
    return None


def _norm(s: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", s.upper())


def _clamp(x) -> float:
    return min(max(float(x), 0.0), 1.0)


def _issue(code: str, field: OcrField | None, message: str) -> OcrIssue:
    return OcrIssue(code=code, field=field, message=message[:300] or code)


def _result(status, candidates, raw_text, uncertain, missing, issues) -> OcrResult:
    return OcrResult(
        status=status,
        needs_user_confirmation=status != "ok",
        candidates=candidates,
        raw_text=raw_text,
        uncertain_fields=uncertain,
        missing_fields=missing,
        issues=issues,
    )
