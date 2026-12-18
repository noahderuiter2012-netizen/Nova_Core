"""Provider-neutral interface and OpenAI-compatible chat adapter."""

from typing import Protocol

import httpx

from nova_core.config import settings


class ModelUnavailable(RuntimeError):
    """Raised when the model provider is not configured or unavailable."""


class ChatModel(Protocol):
    async def reply(self, messages: list[dict[str, str]]) -> str: ...


class OpenAICompatibleChat:
    """Small adapter for providers exposing the OpenAI Chat Completions API."""

    async def reply(self, messages: list[dict[str, str]]) -> str:
        if not settings.ai_api_key or not settings.ai_model:
            raise ModelUnavailable("AI provider is not configured")

        url = settings.ai_base_url.rstrip("/") + "/chat/completions"
        headers = {"Authorization": f"Bearer {settings.ai_api_key}"}
        payload = {"model": settings.ai_model, "messages": messages}

        try:
            async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                answer = data["choices"][0]["message"]["content"]
                if not isinstance(answer, str) or not answer.strip():
                    raise ModelUnavailable("Model returned an empty response")
                return answer.strip()
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelUnavailable("AI provider request failed") from exc
