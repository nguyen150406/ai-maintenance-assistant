"""API tests: every response is validated against docs/03-api/openapi.yaml (conftest.Api)."""

from __future__ import annotations

from app.core.quota import DailyQuota
from app.main import create_app
from app.modules.sessions.tables import AuditLog
from app.tests.contract import SPEC

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 64
S = "/sessions/{session_id}"


def test_every_documented_operation_is_served(settings):
    served = {
        (path.removeprefix("/api/v1"), method)
        for path, item in create_app(settings).openapi()["paths"].items()
        for method in item
    }
    documented = {
        (path, method) for path, item in SPEC["paths"].items() for method in item if method != "parameters"
    }
    assert served == documented


def test_auth_flow(api, other):
    user = api.register().json()
    assert user["email"] == "a@example.com"
    assert "ama_session" in api.client.cookies
    other("POST", "/auth/register", json={"email": "A@example.com ", "password": "password-123"}, expect=409)
    assert api("GET", "/auth/me", expect=200).json() == user
    api("POST", "/auth/logout", expect=204)
    api("GET", "/auth/me", expect=401)
    r = api("POST", "/auth/login", json={"email": "a@example.com", "password": "wrong-password"}, expect=401)
    assert r.json()["code"] == "invalid_credentials"
    api("POST", "/auth/login", json={"email": "nobody@example.com", "password": "password-123"}, expect=401)
    api("POST", "/auth/login", json={"email": "a@example.com", "password": "password-123"}, expect=200)
    r = api("POST", "/auth/register", json={"email": "b@example.com", "password": "short"}, expect=422)
    assert r.json()["details"][0]["loc"] == ["body", "password"]


def test_request_id_is_echoed(api):
    r = api("GET", "/health/live", headers={"X-Request-ID": "req-12345678"})
    assert r.headers["x-request-id"] == "req-12345678"


def test_catalog(api):
    assert [c["category_id"] for c in api("GET", "/catalog/categories").json()] == [
        "washer",
        "air_conditioner",
    ]
    assert api("GET", "/catalog/brands?category_id=air_conditioner").json() == []
    assert [m["model_id"] for m in api("GET", "/catalog/models?q=ww90").json()] == ["samsung:ww90t554daw"]
    assert api("GET", "/catalog/models?brand_id=lg").json() == []
    assert len(api("GET", "/catalog/symptoms?category_id=washer").json()) == 1
    assert api("GET", "/catalog/error-codes?code=SE").json()[0]["error_code_id"] == "samsung:washer:5C"
    api("GET", "/catalog/models?q=w", expect=422)


def test_diagnosis_until_escalation(api, other):
    api.register()
    created = api("POST", "/sessions", json={"message": "Máy giặt Samsung không vắt được"}, expect=201).json()
    sid = {"session_id": created["session"]["session_id"]}
    assert created["turn"]["reply"]["kind"] == "question"
    assert created["session"]["title"] == "Máy giặt Samsung · máy giặt không vắt"

    api("POST", S + "/turns", params=sid, json={"choice_id": "maybe"}, expect=422)
    step = api("POST", S + "/turns", params=sid, json={"choice_id": "yes"}, expect=200).json()
    assert (step["seq"], step["reply"]["kind"], step["reply"]["state"]) == (2, "step", "VERIFY")
    api("GET", S + "/escalation-summary", params=sid, expect=409)
    api("POST", "/work-orders", json={"session_id": sid["session_id"]}, expect=409)

    done = api("POST", S + "/turns", params=sid, json={"choice_id": "not_resolved"}, expect=200).json()
    assert done["reply"]["state"] == "ESCALATED"
    summary = api("GET", S + "/escalation-summary", params=sid, expect=200).json()
    assert summary["reason"] == "causes_exhausted"
    assert summary["steps_tried"][0]["outcome"] == "not_resolved"
    assert "(chưa được)" in summary["text"] and "causes_exhausted" not in summary["text"]
    assert summary["support"]["url"].startswith("https://www.samsung.com")

    detail = api("GET", S, params=sid, expect=200).json()
    assert [t["seq"] for t in detail["turns"]] == [1, 2, 3] and detail["closed_at"]
    page = api("GET", "/sessions?page_size=1", expect=200).json()
    assert page["total"] == 1 and page["items"][0]["state"] == "ESCALATED"

    more = api("POST", S + "/turns", params=sid, json={"message": "còn cách nào không?"}, expect=200).json()
    assert (more["seq"], more["reply"]["state"]) == (4, "VERIFY")  # the same session goes on
    assert api("GET", S, params=sid, expect=200).json().get("closed_at") is None
    api("POST", S + "/turns", params=sid, json={"message": "ổ cắm có tia lửa"}, expect=200)
    r = api("POST", S + "/turns", params=sid, json={"message": "còn đó không?"}, expect=409)
    assert r.json()["code"] == "session_closed"  # but never after a safety stop

    other.register("b@example.com")
    other("GET", S, params=sid, expect=404)  # someone else's session is "not found"
    other("POST", S + "/turns", params=sid, json={"message": "hi"}, expect=404)


def test_work_orders(api):
    api.register()
    sid = api("POST", "/sessions", json={"message": "không vắt"}, expect=201).json()["session"]["session_id"]
    api("POST", S + "/turns", params={"session_id": sid}, json={"choice_id": "yes"}, expect=200)
    api("POST", S + "/turns", params={"session_id": sid}, json={"choice_id": "not_resolved"}, expect=200)

    wo = api("POST", "/work-orders", json={"session_id": sid, "note": "Gọi lại buổi sáng"}, expect=201).json()
    assert wo["status"] == "OPEN" and wo["summary"]["session_id"] == sid
    r = api("POST", "/work-orders", json={"session_id": sid}, expect=409)
    assert r.json()["code"] == "work_order_exists"
    w = "/work-orders/{work_order_id}"
    wid = {"work_order_id": wo["work_order_id"]}
    assert (
        api("PATCH", w, params=wid, json={"status": "IN_PROGRESS"}, expect=200).json()["status"]
        == "IN_PROGRESS"
    )
    r = api("PATCH", w, params=wid, json={"status": "OPEN"}, expect=409)
    assert r.json()["code"] == "invalid_status_transition"
    api("PATCH", w, params=wid, json={}, expect=422)
    assert "note" not in api("PATCH", w, params=wid, json={"note": None}, expect=200).json()
    assert api("GET", w, params=wid, expect=200).json()["status"] == "IN_PROGRESS"
    assert api("GET", "/work-orders", expect=200).json()["total"] == 1


def test_safety_block_is_audited_and_survives_delete(api, app):
    api.register()
    created = api("POST", "/sessions", json={"message": "Ổ cắm máy lạnh có mùi khét"}, expect=201).json()
    sid = {"session_id": created["session"]["session_id"]}
    assert created["session"]["state"] == "BLOCKED" and created["turn"]["reply"]["kind"] == "blocked"
    summary = api("GET", S + "/escalation-summary", params=sid, expect=200).json()
    assert summary["reason"] == "safety_block"
    assert summary["symptoms"] == ["Ổ cắm máy lạnh có mùi khét"]  # no vocabulary match: the user's own words

    api("DELETE", S, params=sid, expect=204)
    api("GET", S, params=sid, expect=404)
    with app.state.sessionmaker() as db:
        rows = db.query(AuditLog).all()
    assert [(r.decision, r.session_id, r.turn_id) for r in rows] == [
        ("BLOCK", None, None)
    ]  # kept, anonymised


def test_upload_then_confirm(api, settings):
    api.register()
    created = api("POST", "/sessions", expect=201).json()
    assert created["turn"] is None and created["session"]["state"] == "IDENTIFY"
    sid = {"session_id": created["session"]["session_id"]}

    api("POST", S + "/uploads", params=sid, files={"file": ("a.png", b"GIF89a....", "image/png")}, expect=415)
    big = PNG + b"\0" * (1024 * 1024)
    api("POST", S + "/uploads", params=sid, files={"file": ("a.png", big, "image/png")}, expect=413)
    up = api(
        "POST", S + "/uploads", params=sid, files={"file": ("x.bin", PNG, "text/plain")}, expect=201
    ).json()
    assert up["ocr"]["needs_user_confirmation"] is True
    assert len(list(settings.upload_dir.iterdir())) == 1

    body = {"confirmed_slots": {"error_code_id": "samsung:washer:5C"}, "upload_id": up["upload_id"]}
    reply = api("POST", S + "/turns", params=sid, json=body, expect=200).json()["reply"]
    assert (
        reply["slots"]["error_code_id"] == "samsung:washer:5C"
        and "error_code_id" in reply["slots"]["confirmed"]
    )

    api("DELETE", "/sessions", expect=204)
    assert list(settings.upload_dir.iterdir()) == []  # photos go with the session (NFR-04)


def test_delete_account(api):
    api.register()
    api("POST", "/sessions", json={"message": "không vắt"}, expect=201)
    api("DELETE", "/auth/me", expect=204)
    api("GET", "/sessions", expect=401)
    api("POST", "/auth/login", json={"email": "a@example.com", "password": "password-123"}, expect=401)
    api.register()  # the email is free again
    assert api("GET", "/sessions", expect=200).json()["total"] == 0


def test_daily_limit_for_each_account_and_for_all(api, other, app):
    app.state.quota = DailyQuota(per_user=2, total=3)
    api.register()
    other.register("b@example.com")
    ask = {"message": "Máy giặt Samsung không vắt"}
    first = api("POST", "/sessions", json=ask, expect=201).json()["session"]["session_id"]
    turns = {"params": {"session_id": first}}
    api("POST", S + "/turns", **turns, json={"choice_id": "yes"}, expect=200)
    api("POST", S + "/turns", **turns, json={"choice_id": "not_resolved"}, expect=200)  # costs nothing
    r = api("POST", S + "/turns", **turns, json={"message": "còn cách nào không?"}, expect=429)
    assert "2 lượt" in r.json()["message"]
    api("DELETE", S, **turns, expect=204)
    api("POST", "/sessions", json=ask, expect=429)  # deleting the session does not give the turns back
    api("POST", "/sessions", expect=201)  # an empty session asks nothing

    other("POST", "/sessions", json=ask, expect=201)
    r = other("POST", "/sessions", json=ask, expect=429)
    assert "mọi người" in r.json()["message"]  # a second account does not get around the total
