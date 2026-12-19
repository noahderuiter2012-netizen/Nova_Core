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
    monkeypatch.setattr(settings, "ai_local_only", True)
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
async def test_external_provider_is_blocked_in_local_only_mode(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr("nova_core.intelligence.httpx.AsyncClient", lambda **kwargs: client)
    monkeypatch.setattr(settings, "ai_local_only", True)
    monkeypatch.setattr(settings, "ai_provider", "openai_compatible")
    monkeypatch.setattr(settings, "ai_api_key", "test-key")
    monkeypatch.setattr(settings, "ai_model", "example-model")

    with pytest.raises(ModelUnavailable, match="local-only mode"):
        await OpenAICompatibleChat().reply([{"role": "user", "content": "Hello"}])

    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_hosted_provider_requires_api_key_when_explicitly_enabled(monkeypatch):
    monkeypatch.setattr(settings, "ai_local_only", False)
    monkeypatch.setattr(settings, "ai_provider", "openai_compatible")
    monkeypatch.setattr(settings, "ai_api_key", "")
    monkeypatch.setattr(settings, "ai_model", "example-model")

    with pytest.raises(ModelUnavailable, match="API key"):
        await OpenAICompatibleChat().reply([{"role": "user", "content": "Hello"}])


class FakeStreamingResponse:
    def raise_for_status(self):
        return None

    async def aiter_lines(self):
        yield 'data: {"choices":[{"delta":{"content":"Hello "}}]}'
        yield 'data: {"choices":[{"delta":{"content":"from NOVA"}}]}'
        yield "data: [DONE]"


class FakeStreamContext:
    async def __aenter__(self):
        return FakeStreamingResponse()

    async def __aexit__(self, *args):
        return None


class FakeStreamingClient:
    def __init__(self, **kwargs):
        self.call = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    def stream(self, method, url, **kwargs):
        self.call = (method, url, kwargs)
        return FakeStreamContext()


@pytest.mark.asyncio
async def test_ollama_streams_text_chunks_without_api_key(monkeypatch):
    client = FakeStreamingClient()
    monkeypatch.setattr("nova_core.intelligence.httpx.AsyncClient", lambda **kwargs: client)
    monkeypatch.setattr(settings, "ai_local_only", True)
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ai_base_url", "http://127.0.0.1:11434/v1")
    monkeypatch.setattr(settings, "ai_api_key", "")
    monkeypatch.setattr(settings, "ai_model", "qwen2.5:3b")

    chunks = [
        chunk async for chunk in OpenAICompatibleChat().stream_reply(
            [{"role": "user", "content": "Hello"}]
        )
    ]

    assert chunks == ["Hello ", "from NOVA"]
    assert client.call[0] == "POST"
    assert client.call[1] == "http://127.0.0.1:11434/v1/chat/completions"
    assert client.call[2]["headers"] == {}
    assert client.call[2]["json"]["stream"] is True

@pytest.mark.asyncio
async def test_cloudflare_workers_ai_uses_account_scoped_endpoint(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr("nova_core.intelligence.httpx.AsyncClient", lambda **kwargs: client)
    monkeypatch.setattr(settings, "ai_local_only", False)
    monkeypatch.setattr(settings, "ai_provider", "cloudflare_workers_ai")
    monkeypatch.setattr(settings, "ai_account_id", "account-123")
    monkeypatch.setattr(settings, "ai_api_key", "server-secret")
    monkeypatch.setattr(settings, "ai_model", "@cf/google/gemma-4-26b-a4b-it")

    answer = await OpenAICompatibleChat().reply([{"role": "user", "content": "Hello"}])

    assert answer == "Hello from local NOVA"
    call = client.post.await_args
    assert call.args[0] == (
        "https://api.cloudflare.com/client/v4/accounts/"
        "account-123/ai/v1/chat/completions"
    )
    assert call.kwargs["headers"] == {"Authorization": "Bearer server-secret"}


@pytest.mark.asyncio
async def test_cloudflare_workers_ai_requires_account_and_token(monkeypatch):
    monkeypatch.setattr(settings, "ai_local_only", False)
    monkeypatch.setattr(settings, "ai_provider", "cloudflare_workers_ai")
    monkeypatch.setattr(settings, "ai_account_id", "")
    monkeypatch.setattr(settings, "ai_api_key", "server-secret")
    monkeypatch.setattr(settings, "ai_model", "@cf/google/gemma-4-26b-a4b-it")

    with pytest.raises(ModelUnavailable, match="account ID"):
        await OpenAICompatibleChat().reply([{"role": "user", "content": "Hello"}])

