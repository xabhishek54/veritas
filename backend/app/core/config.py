"""Application configuration using Pydantic Settings."""

from datetime import UTC, datetime
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the VERITAS backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = (
        "postgresql+psycopg://veritas:veritas_local_dev_password@127.0.0.1:5432/veritas"
    )
    llm_provider: str = "mock"
    llm_api_key: str = ""
    llm_model: str = ""
    dataset_path: str = "./data"
    dataset_version: str = ""
    market_cutoff_at: datetime | None = None
    frontend_origins: str = "http://localhost:5173"
    log_level: str = "INFO"

    @field_validator("market_cutoff_at", mode="before")
    @classmethod
    def _parse_optional_cutoff(cls, value: object) -> object:
        if value is None or value == "":
            return None
        if isinstance(value, str):
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                return parsed.replace(tzinfo=UTC)
            return parsed.astimezone(UTC)
        return value

    @property
    def cors_origins(self) -> list[str]:
        """Return configured CORS origins as a cleaned list."""
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
