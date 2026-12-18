"""Provider-neutral interface and OpenAI-compatible chat adapter."""

from typing import Protocol

import httpx

from nova_core.config import settings


class ModelUnavailable(RuntimeError):
    """Raised when the model provider is not configured or unavailable."""


class ChatModel(Protocol):
    async def reply(self, messages: list[dict[str, str]]) -> str: ...


class OpenAICompatibleChat:
    """Adapter for local Ollama and explicitly enabled compatible providers."""

    async def reply(self, messages: list[dict[str, str]]) -> str:
        provider = settings.ai_provider.strip().lower()
        if provider not in {"ollama", "openai_compatible"}:
            raise ModelUnavailable(f"Unsupported AI provider: {provider}")
        if provider != "ollama" and settings.ai_local_only:
            raise ModelUnavailable(
                "NOVA is in local-only mode; external AI providers are disabled."
            )
        if not settings.ai_model:
            raise ModelUnavailable("AI model is not configured")
        if provider == "openai_compatible" and not settings.ai_api_key:
            raise ModelUnavailable("AI API key is not configured")

        url = settings.ai_base_url.rstrip("/") + "/chat/completions"
        headers = (
            {"Authorization": f"Bearer {settings.ai_api_key}"}
            if provider == "openai_compatible"
            else {}
        )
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
