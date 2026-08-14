from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(
            str(REPO_ROOT / ".env"),
            str(REPO_ROOT / "backend" / ".env"),
            "../.env",
            ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Stock Agent Ops"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite+aiosqlite:///./stock_agent_ops.db"
    redis_url: str = "redis://localhost:6379/0"
    alpha_vantage_api_key: str = Field(default="")
    alpha_vantage_base_url: str = "https://www.alphavantage.co/query"
    alpha_vantage_outputsize: str = "full"
    frontend_origin: str = "http://localhost:5173"
    cache_ttl_seconds: int = 300
    redis_timeout_seconds: float = 0.25
    alpha_vantage_timeout_seconds: float = 15.0
    clerk_jwks_url: str = ""
    clerk_audience: str = ""
    enable_lstm: bool = True
    llm_provider: str = ""  # groq | gemini | openrouter | openai | anthropic | empty disables
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 30.0

    @field_validator("database_url", mode="after")
    @classmethod
    def resolve_relative_sqlite(cls, value: str) -> str:
        """Keep uvicorn and alembic on the same SQLite file regardless of cwd."""
        prefix = "sqlite+aiosqlite:///"
        if not value.startswith(prefix):
            return value
        raw_path = value.removeprefix(prefix)
        path = Path(raw_path)
        if path.is_absolute():
            return value
        resolved = (REPO_ROOT / path).resolve()
        return f"{prefix}{resolved.as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
