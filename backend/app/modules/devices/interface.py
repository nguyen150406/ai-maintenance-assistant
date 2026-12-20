"""Read-only device catalogue (system-design.md §2; openapi tag `catalog`). Owner M3."""

from __future__ import annotations

from typing import Literal, Protocol

from app.core.api_models import Brand, BrandSupport, Category, DeviceModel, ErrorCode, Symptom
from app.core.types import Dto, Slots


class DeviceLabel(Dto):
    """Human-readable names for a set of slots: session titles and escalation summaries."""

    category: str | None = None
    brand: str | None = None
    model_code: str | None = None
    symptoms: list[str] = []
    error_codes: list[str] = []
    support: BrandSupport | None = None


class Catalog(Protocol):
    status: Literal["ok", "mock", "degraded"]  # readiness: real vocabulary, fixtures, or nothing

    def categories(self) -> list[Category]: ...
    def brands(self, category_id: str | None) -> list[Brand]: ...
    def models(
        self, category_id: str | None, brand_id: str | None, q: str | None, limit: int
    ) -> list[DeviceModel]: ...
    def symptoms(self, category_id: str | None) -> list[Symptom]: ...
    def error_codes(
        self, category_id: str | None, brand_id: str | None, code: str | None
    ) -> list[ErrorCode]: ...
    def describe(self, slots: Slots) -> DeviceLabel: ...
