"""Provider factory driven by application configuration."""

from app.ai.providers.base import LLMProvider
from app.ai.providers.mock_provider import MockProvider
from app.ai.providers.openai_compat_provider import OpenAICompatibleProvider
from app.core.config import Settings
from app.core.errors import AppError


def create_llm_provider(settings: Settings) -> LLMProvider:
    """Instantiate configured LLMProvider without hardcoding credentials."""
    provider = settings.llm_provider.strip().lower()
    if provider == "mock":
        return MockProvider()
    if provider in {"openai", "openai_compatible"}:
        if not settings.llm_api_key:
            raise AppError(
                code="PROVIDER_UNAVAILABLE",
                message="LLM_API_KEY must be configured when LLM_PROVIDER is not 'mock'.",
                status_code=503,
            )
        if not settings.llm_model:
            raise AppError(
                code="PROVIDER_UNAVAILABLE",
                message="LLM_MODEL must be configured when LLM_PROVIDER is not 'mock'.",
                status_code=503,
            )
        return OpenAICompatibleProvider(
            api_key=settings.llm_api_key,
            default_model=settings.llm_model,
            base_url=settings.llm_base_url,
            timeout_seconds=settings.llm_timeout_seconds,
        )
    raise AppError(
        code="PROVIDER_UNAVAILABLE",
        message=f"Unsupported LLM_PROVIDER '{settings.llm_provider}'.",
        status_code=503,
    )
