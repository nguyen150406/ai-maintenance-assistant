"""Catalogue from the vocabulary files (data/vocab/*.jsonl, layout checked by contracts/validate.py).

ponytail: files loaded once into memory; switch to the `kb` read API when AMA-24 lands.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.core.api_models import Brand, Category, DeviceModel, ErrorCode, Symptom
from app.core.types import Slots
from app.modules.devices.interface import DeviceLabel


def _read(path: Path, model):
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [model.model_validate(json.loads(line)) for line in lines if line.strip()]


class FileCatalog:
    def __init__(self, vocab_dir: Path, fallback_dir: Path | None = None):
        """`vocab_dir` is the real dataset; `fallback_dir` (contracts fixtures) is served as `mock`."""
        self.status = "degraded"
        for folder, status in ((vocab_dir, "ok"), (fallback_dir, "mock")):
            if folder is not None and (folder / "categories.jsonl").exists():
                vocab_dir, self.status = folder, status
                break
        self._categories = _read(vocab_dir / "categories.jsonl", Category)
        self._brands = _read(vocab_dir / "brands.jsonl", Brand)
        self._models = _read(vocab_dir / "models.jsonl", DeviceModel)
        self._symptoms = _read(vocab_dir / "symptoms.jsonl", Symptom)
        self._codes = _read(vocab_dir / "error_codes.jsonl", ErrorCode)

    def categories(self) -> list[Category]:
        return self._categories

    def brands(self, category_id: str | None) -> list[Brand]:
        return [b for b in self._brands if category_id is None or category_id in b.category_ids]

    def models(
        self, category_id: str | None, brand_id: str | None, q: str | None, limit: int
    ) -> list[DeviceModel]:
        q = (q or "").upper()
        out = [
            m
            for m in self._models
            if (category_id is None or m.category_id == category_id)
            and (brand_id is None or m.brand_id == brand_id)
            and any(name.upper().startswith(q) for name in [m.model_code, *m.variants])
        ]
        return out[:limit]

    def symptoms(self, category_id: str | None) -> list[Symptom]:
        return [s for s in self._symptoms if category_id is None or s.category_id == category_id]

    def error_codes(self, category_id: str | None, brand_id: str | None, code: str | None) -> list[ErrorCode]:
        return [
            e
            for e in self._codes
            if (category_id is None or e.category_id == category_id)
            and (brand_id is None or e.brand_id == brand_id)
            and (code is None or code in [e.code, *e.aliases])
        ]

    def describe(self, slots: Slots) -> DeviceLabel:
        category = next((c for c in self._categories if c.category_id == slots.category_id), None)
        brand = next((b for b in self._brands if b.brand_id == slots.brand_id), None)
        model = next((m for m in self._models if m.model_id == slots.model_id), None)
        return DeviceLabel(
            category=category.name.vi if category else None,
            brand=brand.name if brand else None,
            model_code=model.model_code if model else None,
            symptoms=[s.label.vi for s in self._symptoms if s.symptom_id in slots.symptom_ids],
            error_codes=[e.code for e in self._codes if e.error_code_id == slots.error_code_id],
            support=brand.support if brand else None,
        )
