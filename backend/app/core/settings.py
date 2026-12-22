"""The only place that reads environment variables (system-design.md §5).

Modules get their config injected (e.g. `settings.llm_config()`); they never read os.environ.
Every variable is listed with a safe default in infra/.env.example.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.modules.llm.providers.anthropic import Effort
from app.modules.llm.service import LlmConfig

# backend/app/core/settings.py -> repository root. The Docker image keeps the same layout
# (/repo/backend, with contracts/, data/, docs/ mounted next to it).
REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES_DIR = REPO_ROOT / "contracts" / "fixtures"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    app_env: Literal["dev", "test", "demo"] = "dev"
    database_url: str = "postgresql+psycopg://ama:ama@localhost:5432/ama"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    vocab_dir: Path = REPO_ROOT / "data" / "vocab"
    upload_dir: Path = REPO_ROOT / "backend" / "var" / "uploads"
    upload_max_mb: int = 8
    upload_retention_days: int = 30

    llm_provider: str = "mock"  # the project runs "anthropic" (infra/.env.example); mock = tests and CI
    llm_model: str = ""  # empty = the provider default (claude-haiku-5-5 for anthropic)
    llm_base_url: str | None = None
    anthropic_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    llm_effort: Effort = "low"
    llm_thinking: bool = False  # off: 45 of 45 answerable dev queries answered, half the latency (G1)
    llm_timeout_s: float = 20.0
    llm_max_retries: int = 2
    llm_cache: Literal["off", "read_write", "read_only"] = "off"
    llm_cache_dir: Path = Path("eval/cache/llm")

    # rag = the measured retrieval system + LLM steps + rule safety gate (needs the `rag` extra, an index in
    # data/indexes and LLM_PROVIDER); mock = scripted replies for tests, CI and frontend work.
    agent_provider: Literal["mock", "rag"] = "mock"
    index_dir: Path = REPO_ROOT / "data" / "indexes"
    system_file: Path = REPO_ROOT / "eval" / "systems" / "current-best.yaml"

    # Turns a day that call the LLM (a message, a device, a photo; not "next step"). 0 = no limit. Set both
    # before the app gets a public address: sign-up is open and every turn is paid for.
    daily_turns_per_user: int = 0
    daily_turns_total: int = 0

    # OCR engine (AMA-12): Claude Haiku 5.5 vision through the anthropic provider, same key and effort.
    ocr_provider: Literal["mock", "anthropic"] = "mock"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _comma_list(cls, v):
        return [s.strip() for s in v.split(",") if s.strip()] if isinstance(v, str) else v

    def llm_config(self) -> LlmConfig:
        key = self.anthropic_api_key if self.llm_provider == "anthropic" else self.groq_api_key
        return LlmConfig(
            provider=self.llm_provider,
            model=self.llm_model,
            api_key=key.get_secret_value(),
            base_url=self.llm_base_url,
            timeout_s=self.llm_timeout_s,
            max_retries=self.llm_max_retries,
            effort=self.llm_effort,
            thinking=self.llm_thinking,
            cache=self.llm_cache,
            cache_dir=self.llm_cache_dir,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
