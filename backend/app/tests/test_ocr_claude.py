"""Claude OCR engine (AMA-12) with a fake SDK client: readings -> KB ids -> a contract-valid OcrResult."""

import io
import json
from types import SimpleNamespace as NS

import anthropic
import httpx
import pytest
from jsonschema import Draft202012Validator
from PIL import Image
from referencing import Registry, Resource

from app.core.settings import FIXTURES_DIR, REPO_ROOT
from app.core.types import Slots
from app.modules.devices.service import FileCatalog
from app.modules.llm.providers.anthropic import AnthropicClient
from app.modules.ocr.service import ClaudeOcrEngine

SCHEMAS = [
    json.loads(p.read_text(encoding="utf-8")) for p in (REPO_ROOT / "contracts" / "schemas").glob("*.json")
]
REGISTRY = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in SCHEMAS)
CONTRACT = Draft202012Validator(next(s for s in SCHEMAS if s["title"] == "OcrResult"), registry=REGISTRY)


class FakeSdk:
    def __init__(self, result):
        self.result, self.calls, self.messages = result, [], self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def reply(raw_text, *readings):
    out = {
        "raw_text": raw_text,
        "readings": [dict(r, alternatives=r.get("alternatives", [])) for r in readings],
    }
    return NS(stop_reason="end_turn", content=[NS(type="text", text=json.dumps(out))])


def r(kind, text, confidence=0.95, **kw):
    return {"kind": kind, "text": text, "confidence": confidence, **kw}


CONNECTION_ERROR = anthropic.APIConnectionError(request=httpx.Request("POST", "https://x"))
CASES = {
    "ok": (
        reply(
            "SAMSUNG\nWW90T554DAW\n5C",
            r("brand", "SAMSUNG"),
            r("model", "WW90T554DAW"),
            r("error_code", "5C"),
        ),
        "ok",
        {
            "brand_id": ["samsung"],
            "model_id": ["samsung:ww90t554daw"],
            "error_code_id": ["samsung:washer:5C"],
        },
        [],
    ),
    "ambiguous": (
        reply("SC", r("error_code", "SC", 0.55, alternatives=[{"text": "5C", "confidence": 0.45}])),
        "uncertain",
        {"error_code_id": ["samsung:washer:5C"]},
        ["AMBIGUOUS_CHARACTERS"],
    ),
    "unsupported": (
        reply("ACME E9", r("brand", "ACME"), r("error_code", "E9")),
        "failed",
        {},
        ["UNSUPPORTED_DEVICE", "UNKNOWN_CODE"],
    ),
    "unreadable": (reply(""), "failed", {}, ["UNREADABLE_IMAGE"]),
    "engine_error": (CONNECTION_ERROR, "failed", {}, ["ENGINE_ERROR"]),
    "bad_output": (NS(stop_reason="max_tokens", content=[]), "failed", {}, ["ENGINE_ERROR"]),
}


@pytest.mark.parametrize("case", CASES)
def test_claude_ocr(case):
    sdk_result, status, values, issue_codes = CASES[case]
    sdk = FakeSdk(sdk_result)
    engine = ClaudeOcrEngine(AnthropicClient(api_key="k", client=sdk), FileCatalog(FIXTURES_DIR / "vocab"))

    result = engine.extract(b"\x89PNG\r\n\x1a\n...", Slots(category_id="washer", brand_id="samsung"))

    # As stored and served (nulls dropped), plus raw_text, which the module contract keeps as null.
    payload = result.model_dump(mode="json", exclude_none=True) | {"raw_text": result.raw_text}
    assert not [e.message for e in CONTRACT.iter_errors(payload)]
    assert result.status == status and result.needs_user_confirmation == (status != "ok")
    assert {f: [c.value for c in cs] for f, cs in result.candidates.items()} == values
    assert [i.code for i in result.issues] == issue_codes
    image = sdk.calls[0]["messages"][0]["content"][0]
    assert image["source"]["media_type"] == "image/png" and sdk.calls[0]["model"] == "claude-haiku-5-5"


def png(size, color=0, lit=None):
    img = Image.new("L", size, color)
    if lit:  # a bright box, like a lit display on a black panel
        img.paste(255, lit)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


@pytest.mark.parametrize(
    "image, reason",
    [
        (png((400, 300), 20), "too dark"),
        (png((80, 300), 200), "too small"),
        (png((400, 300), 5, lit=(150, 130, 190, 160)), None),  # 1.0% lit pixels: a dark display photo
        (png((400, 300), 128), None),
    ],
)
def test_quality_gate(image, reason):
    sdk = FakeSdk(reply("5C", r("error_code", "5C")))
    engine = ClaudeOcrEngine(AnthropicClient(api_key="k", client=sdk), FileCatalog(FIXTURES_DIR / "vocab"))

    result = engine.extract(image, Slots(category_id="washer", brand_id="samsung"))

    if reason:
        assert result.status == "failed" and [i.code for i in result.issues] == ["UNREADABLE_IMAGE"]
        assert reason in result.issues[0].message and not sdk.calls  # no API call spent
        assert not [
            e.message
            for e in CONTRACT.iter_errors(
                result.model_dump(mode="json", exclude_none=True) | {"raw_text": None}
            )
        ]
    else:
        assert result.status == "ok" and len(sdk.calls) == 1
