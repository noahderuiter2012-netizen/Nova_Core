from unittest.mock import AsyncMock

import pytest

from nova_core.config import settings
from nova_core.intelligence import ModelUnavailable, OpenAICompatibleChat


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {"choices": [{"message": {"content": "Hello from local NOVA"}}]}


class FakeClient:
    def __init__(self, **kwargs):
        self.post = AsyncMock(return_value=FakeResponse())

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None


@pytest.mark.asyncio
async def test_ollama_does_not_require_api_key(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr("nova_core.intelligence.httpx.AsyncClient", lambda **kwargs: client)
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ai_base_url", "http://127.0.0.1:11434/v1")
    monkeypatch.setattr(settings, "ai_api_key", "")
    monkeypatch.setattr(settings, "ai_model", "qwen2.5:3b")

    answer = await OpenAICompatibleChat().reply([{"role": "user", "content": "Hello"}])

    assert answer == "Hello from local NOVA"
    call = client.post.await_args
    assert call.args[0] == "http://127.0.0.1:11434/v1/chat/completions"
    assert call.kwargs["headers"] == {}


@pytest.mark.asyncio
async def test_hosted_provider_requires_api_key(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "openai_compatible")
    monkeypatch.setattr(settings, "ai_api_key", "")
    monkeypatch.setattr(settings, "ai_model", "example-model")

    with pytest.raises(ModelUnavailable, match="API key"):
        await OpenAICompatibleChat().reply([{"role": "user", "content": "Hello"}])
