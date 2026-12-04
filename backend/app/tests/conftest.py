from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.core.db import Base
from app.core.settings import Settings
from app.main import create_app
from app.modules.auth import tables as _auth  # noqa: F401  (register tables)
from app.modules.sessions import tables as _sessions  # noqa: F401
from app.modules.work_orders import tables as _work_orders  # noqa: F401
from app.tests.contract import check

VOCAB = {
    "categories": [
        {"category_id": "washer", "name": {"vi": "Máy giặt", "en": "Washing machine"}, "tier": 1},
        {"category_id": "air_conditioner", "name": {"vi": "Máy lạnh"}, "tier": 1},
    ],
    "brands": [
        {
            "brand_id": "samsung",
            "name": "Samsung",
            "category_ids": ["washer"],
            "support": {"url": "https://www.samsung.com/vn/support/"},
        }
    ],
    "models": [
        {
            "model_id": "samsung:ww90t554daw",
            "brand_id": "samsung",
            "category_id": "washer",
            "model_code": "WW90T554DAW",
            "variants": ["WW90T554DAW/SV"],
            "markets": ["VN"],
        }
    ],
    "symptoms": [
        {"symptom_id": "washer.no_spin", "category_id": "washer", "label": {"vi": "Máy giặt không vắt"}},
        {
            "symptom_id": "air_conditioner.no_cooling",
            "category_id": "air_conditioner",
            "label": {"vi": "Không lạnh"},
        },
    ],
    "error_codes": [
        {
            "error_code_id": "samsung:washer:5C",
            "brand_id": "samsung",
            "category_id": "washer",
            "code": "5C",
            "aliases": ["5E", "SE"],
            "meaning": {"vi": "Lỗi xả nước"},
        }
    ],
}


class Api:
    """TestClient wrapper: every call is checked against openapi.yaml."""

    def __init__(self, client: TestClient):
        self.client = client

    def __call__(self, method: str, path: str, *, params=None, expect: int | None = None, **kw):
        template, _, query = path.partition("?")
        url = "/api/v1" + template.format(**(params or {})) + (f"?{query}" if query else "")
        r = self.client.request(method, url, **kw)
        check(r, method, template)
        if expect is not None:
            assert r.status_code == expect, r.text
        return r

    def register(self, email: str = "a@example.com", password: str = "password-123"):
        return self("POST", "/auth/register", json={"email": email, "password": password}, expect=201)


@pytest.fixture
def settings(tmp_path) -> Settings:
    vocab = tmp_path / "vocab"
    vocab.mkdir()
    for name, rows in VOCAB.items():
        (vocab / f"{name}.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        vocab_dir=vocab,
        upload_dir=tmp_path / "uploads",
        upload_max_mb=1,
    )


@pytest.fixture
def app(settings):
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    yield app
    app.state.engine.dispose()


@pytest.fixture
def api(app) -> Api:
    return Api(TestClient(app))


@pytest.fixture
def other(app) -> Api:
    """A second, independent browser (own cookie jar)."""
    return Api(TestClient(app))
