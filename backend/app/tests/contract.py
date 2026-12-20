"""Contract checks against docs/03-api/openapi.yaml (AMA-17): every tested response must match
the documented status code and JSON schema."""

from __future__ import annotations

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from app.core.settings import REPO_ROOT

SPEC = yaml.safe_load((REPO_ROOT / "docs" / "03-api" / "openapi.yaml").read_text(encoding="utf-8"))
_URI = "urn:oas"
_REGISTRY = Registry().with_resource(_URI, Resource.from_contents(SPEC, default_specification=DRAFT202012))


def _pointer(*parts: str) -> str:
    return "/" + "/".join(p.replace("~", "~0").replace("/", "~1") for p in parts)


def check(response, method: str, path: str) -> None:
    """`path` is the openapi template, e.g. "/sessions/{session_id}"."""
    assert response.headers.get("x-request-id"), "every response carries X-Request-ID"
    status = str(response.status_code)
    responses = SPEC["paths"][path][method.lower()]["responses"]
    assert status in responses, f"{method} {path}: undocumented status {status}: {response.text[:300]}"
    where = ("paths", path, method.lower(), "responses", status)
    spec = responses[status]
    if "$ref" in spec:
        name = spec["$ref"].split("/")[-1]
        where, spec = ("components", "responses", name), SPEC["components"]["responses"][name]
    if "content" not in spec:
        assert response.content == b"", f"{method} {path} {status}: expected an empty body"
        return
    schema = {"$ref": _URI + "#" + _pointer(*where, "content", "application/json", "schema")}
    validator = Draft202012Validator(
        schema, registry=_REGISTRY, format_checker=Draft202012Validator.FORMAT_CHECKER
    )
    errors = [f"{list(e.absolute_path)}: {e.message[:200]}" for e in validator.iter_errors(response.json())]
    assert not errors, f"{method} {path} {status} does not match openapi.yaml:\n" + "\n".join(errors)
