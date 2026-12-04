"""OCR interface (module-interfaces.md §7, proposed; owner M2, AMA-12). DTOs are the openapi shapes."""

from __future__ import annotations

from typing import Protocol

from app.core.api_models import OcrCandidate, OcrResult
from app.core.errors import ModuleError
from app.core.types import Slots

__all__ = ["OcrCandidate", "OcrEngine", "OcrError", "OcrResult"]


class OcrError(ModuleError):
    pass


class OcrEngine(Protocol):
    def extract(self, image: bytes, hint: Slots) -> OcrResult: ...
