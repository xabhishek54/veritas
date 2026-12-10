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
    llm_base_url: str = "https://api.openai.com/v1"
    llm_timeout_seconds: float = 30.0
    dataset_path: str = "./data"
    dataset_version: str = ""
    market_cutoff_at: datetime | None = None
    frontend_origins: str = "http://localhost:5173"
    log_level: str = "INFO"

    # Provisional forecasting & paper-portfolio defaults (confirm via Phase 0 rules)
    default_horizon_days: int = 28
    benchmark_definition: str = "PROVISIONAL_EQUAL_WEIGHT_UNIVERSE"
    return_convention: str = "SIMPLE_RETURN"
    portfolio_capital: float = 1_000_000.0
    portfolio_max_position_weight: float = 0.25
    portfolio_max_sector_weight: float = 0.40
    portfolio_risk_free_rate_annual: float = 0.0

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
