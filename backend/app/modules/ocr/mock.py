"""Fixture-backed OCR: every photo reads as an uncertain Samsung 5C."""

from __future__ import annotations

from app.core.types import Slots, load_fixture
from app.modules.ocr.interface import OcrResult


class MockOcrEngine:
    def extract(self, image: bytes, hint: Slots) -> OcrResult:
        return load_fixture(OcrResult, "ocr_result.uncertain")
