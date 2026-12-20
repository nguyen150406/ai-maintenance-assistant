from fastapi.testclient import TestClient

from app.core.settings import Settings
from app.main import create_app


def client(**env) -> TestClient:
    return TestClient(create_app(Settings(**env)))


def test_live():
    assert client().get("/api/v1/health/live").json() == {"status": "ok"}


def test_ready_with_database(settings):
    r = TestClient(create_app(settings.model_copy(update={"database_url": "sqlite://"}))).get(
        "/api/v1/health/ready"
    )
    assert r.status_code == 200
    modules = {"db": "ok", "devices": "ok", "agent": "mock", "ocr": "mock", "llm": "mock"}
    assert r.json() == {"status": "ready", "index_version": None, "modules": modules}


def test_degraded_without_vocabulary(settings, tmp_path):
    app = create_app(
        settings.model_copy(update={"database_url": "sqlite://", "vocab_dir": tmp_path / "none"})
    )
    body = TestClient(app).get("/api/v1/health/ready").json()
    # contracts/fixtures/vocab (AMA-11) is served as "mock" when present, else the catalogue is empty
    assert body["modules"]["devices"] in ("mock", "degraded")
    assert body["status"] == ("degraded" if body["modules"]["devices"] == "degraded" else "ready")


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
