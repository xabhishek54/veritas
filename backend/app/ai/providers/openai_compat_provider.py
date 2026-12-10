"""OpenAI-compatible structured JSON LLM provider using httpx."""

from __future__ import annotations

import asyncio
import json
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.ai.providers.base import ProviderError, ProviderSchemaError, ProviderTimeoutError

T = TypeVar("T", bound=BaseModel)


class OpenAICompatibleProvider:
    """Async structured-output provider for OpenAI-compatible chat/completions APIs."""

    provider_name = "openai_compatible"
    is_mock = False

    def __init__(
        self,
        *,
        api_key: str,
        default_model: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: float = 30.0,
    ) -> None:
        self._api_key = api_key
        self.default_model = default_model
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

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
        schema_json = json.dumps(output_schema.model_json_schema(), indent=2)
        augmented_system = (
            f"{system_prompt}\n\n"
            f"Respond ONLY with valid JSON conforming to this JSON Schema:\n{schema_json}"
        )
        payload = {
            "model": model or self.default_model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": augmented_system},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
                response = await asyncio.wait_for(
                    client.post(
                        f"{self._base_url}/chat/completions", json=payload, headers=headers
                    ),
                    timeout=self._timeout_seconds,
                )
        except TimeoutError as exc:
            raise ProviderTimeoutError(
                f"Provider timed out after {self._timeout_seconds}s for agent '{agent_name}'."
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"Provider transport error for '{agent_name}': {exc}") from exc

        if response.status_code >= 400:
            raise ProviderError(
                f"Provider HTTP {response.status_code} for '{agent_name}': {response.text[:300]}"
            )

        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            return output_schema.model_validate_json(content)
        except (KeyError, IndexError, TypeError, ValidationError, ValueError) as exc:
            raise ProviderSchemaError(
                f"Provider output failed schema validation for '{agent_name}': {exc}"
            ) from exc
