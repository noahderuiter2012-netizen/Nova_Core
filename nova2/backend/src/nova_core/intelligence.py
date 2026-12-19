"""Provider-neutral interface and OpenAI-compatible chat adapter."""

import json
from collections.abc import AsyncIterator
from typing import Protocol

import httpx

from nova_core.config import settings


class ModelUnavailable(RuntimeError):
    """Raised when the model provider is not configured or unavailable."""


class ChatModel(Protocol):
    async def reply(self, messages: list[dict[str, str]]) -> str: ...

    def stream_reply(self, messages: list[dict[str, str]]) -> AsyncIterator[str]: ...


class OpenAICompatibleChat:
    """Adapter for local Ollama and explicitly enabled compatible providers."""

    def _request_settings(self) -> tuple[str, dict[str, str]]:
        provider = settings.ai_provider.strip().lower()
        supported = {"ollama", "openai_compatible", "cloudflare_workers_ai"}
        if provider not in supported:
            raise ModelUnavailable(f"Unsupported AI provider: {provider}")
        if provider != "ollama" and settings.ai_local_only:
            raise ModelUnavailable(
                "NOVA is in local-only mode; external AI providers are disabled."
            )
        if not settings.ai_model:
            raise ModelUnavailable("AI model is not configured")

        if provider == "cloudflare_workers_ai":
            if not settings.ai_api_key:
                raise ModelUnavailable("Cloudflare API token is not configured")
            if not settings.ai_account_id:
                raise ModelUnavailable("Cloudflare account ID is not configured")
            url = (
                "https://api.cloudflare.com/client/v4/accounts/"
                f"{settings.ai_account_id}/ai/v1/chat/completions"
            )
            headers = {"Authorization": f"Bearer {settings.ai_api_key}"}
        elif provider == "openai_compatible":
            if not settings.ai_api_key:
                raise ModelUnavailable("AI API key is not configured")
            url = settings.ai_base_url.rstrip("/") + "/chat/completions"
            headers = {"Authorization": f"Bearer {settings.ai_api_key}"}
        else:
            url = settings.ai_base_url.rstrip("/") + "/chat/completions"
            headers = {}
        return url, headers

    async def reply(self, messages: list[dict[str, str]]) -> str:
        url, headers = self._request_settings()
        provider = settings.ai_provider.strip().lower()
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
            raise ModelUnavailable(
                "Local Ollama is unavailable; start Ollama and check the model name."
                if provider == "ollama"
                else "AI provider request failed"
            ) from exc

    async def stream_reply(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        """Yield text chunks from an OpenAI-compatible streaming response."""
        url, headers = self._request_settings()
        provider = settings.ai_provider.strip().lower()
        payload = {"model": settings.ai_model, "messages": messages, "stream": True}

        try:
            async with (
                httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client,
                client.stream("POST", url, headers=headers, json=payload) as response,
            ):
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        content = chunk["choices"][0]["delta"].get("content")
                    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
                        continue
                    if isinstance(content, str) and content:
                        yield content
        except (httpx.HTTPError, ValueError) as exc:
            raise ModelUnavailable(
                "Local Ollama is unavailable; start Ollama and check the model name."
                if provider == "ollama"
                else "AI provider request failed"
            ) from exc
