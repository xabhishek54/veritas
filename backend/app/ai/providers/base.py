"""LLM provider interface and provider error hierarchy."""

from __future__ import annotations

from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ProviderError(Exception):
    """Base error for LLM provider failures."""


class ProviderTimeoutError(ProviderError):
    """Raised when an LLM provider call exceeds its timeout."""


class ProviderSchemaError(ProviderError):
    """Raised when provider output fails Pydantic schema validation."""


class LLMProvider(Protocol):
    """Abstract provider boundary so agents never call vendor SDKs directly."""

    provider_name: str
    default_model: str
    is_mock: bool

    async def generate_structured(
        self,
        *,
        agent_name: str,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[T],
        model: str | None = None,
        temperature: float = 0.0,
    ) -> T:
        """Execute a structured generation call and return a validated Pydantic model."""
        ...
