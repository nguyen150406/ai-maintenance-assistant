from fastapi.testclient import TestClient

from app.core.settings import Settings
from app.main import create_app


def client(**env) -> TestClient:
    return TestClient(create_app(Settings(**env)))


def test_live():
    assert client().get("/api/v1/health/live").json() == {"status": "ok"}


def test_ready_with_database():
    r = client(database_url="sqlite://").get("/api/v1/health/ready")
    assert r.status_code == 200
    assert r.json() == {"status": "ready", "index_version": None, "modules": {"db": "ok", "llm": "mock"}}


def test_not_ready_without_database():
    r = client(database_url="postgresql+psycopg://x:x@127.0.0.1:1/x").get("/api/v1/health/ready")
    assert r.status_code == 503
    assert r.json()["code"] == "service_unavailable" and r.json()["request_id"]


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "http://a:3000, http://b:3000")
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("LLM_MODEL", "pinned")
    monkeypatch.setenv("GROQ_API_KEY", "sk-test-secret")
    s = Settings()
    assert s.cors_origins == ["http://a:3000", "http://b:3000"]
    cfg = s.llm_config()
    assert (cfg.provider, cfg.model, cfg.api_key) == ("groq", "pinned", "sk-test-secret")
    assert "sk-test-secret" not in repr(s)  # the key never shows up in logs or tracebacks


def test_settings_anthropic_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("GROQ_API_KEY", "sk-groq-test")
    cfg = Settings().llm_config()
    assert (cfg.provider, cfg.api_key, cfg.effort) == ("anthropic", "sk-ant-test", "low")
