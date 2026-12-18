# Phase 1 — Setup checklist

NOVA is configured local-first and local-only by default. External model providers are blocked unless someone deliberately changes `AI_LOCAL_ONLY=false`. The current Ollama path needs a computer you control; the phone-first LiteRT-LM plan is documented in [ANDROID_LOCAL_AI.md](./ANDROID_LOCAL_AI.md). The app is not publicly live until authentication, database, and hosting are configured.

## Zero-cost local AI

1. Install Ollama from https://ollama.com/download.
2. Start Ollama on the same computer that runs NOVA's backend.
3. Download a model that fits the computer's available memory, for example with `ollama pull qwen2.5:3b`.
4. Set `AI_PROVIDER=ollama`, `AI_BASE_URL=http://127.0.0.1:11434/v1`, and `AI_MODEL=qwen2.5:3b`.
5. Leave `AI_API_KEY` empty and keep `AI_LOCAL_ONLY=true`.
6. Start the NOVA backend and send a chat request.

The Ollama service must be running whenever NOVA needs local inference. A local model does not provide 24/7 cloud availability by itself.

## Optional hosted AI provider

A provider exposing the OpenAI Chat Completions API can be configured only after deliberately setting `AI_LOCAL_ONLY=false`, then setting `AI_PROVIDER=openai_compatible`, its base URL, a model name, and a server-side API key. Hosted providers may charge for usage; this mode stays disabled by default and is not needed for NOVA's zero-cost plan.

## Other required services

For the current authenticated, persistent web app:
1. PostgreSQL database.
2. Clerk application for authentication.
3. A host for the API and frontend.

These services may have free tiers, but their terms and limits can change. Do not enable paid plans or billing for this zero-cost project.

## Environment

Copy `backend/.env.example` to `backend/.env` and set:
- `DATABASE_URL`: PostgreSQL async URL.
- `AUTH_JWKS_URL` and `AUTH_ISSUER`: values from Clerk's JWT configuration.
- `AUTH_AUDIENCE`: only if the selected Clerk JWT template defines an audience.
- `AI_LOCAL_ONLY`: keep `true` to block all external model-provider requests.
- `AI_PROVIDER`, `AI_BASE_URL`, and `AI_MODEL`: local Ollama settings by default.
- `AI_API_KEY`: leave empty for local Ollama; never put a provider key in browser/mobile code.

Never commit `.env` or expose provider credentials in browser/mobile code.

## Database

Apply `backend/migrations/001_initial.sql` and then `backend/migrations/002_memories.sql` before using persistent chat and memory features. The API does not silently create production tables at startup.

## Local development

From `nova2/backend`:
```bash
python -m venv .venv
# Activate the environment, then:
pip install -e ".[dev]"
uvicorn nova_core.main:app --reload
pytest -q
```

The authenticated chat endpoint is `POST /api/v1/chat` with a Clerk-issued bearer token and JSON body:
```json
{"message":"Hello, Nova"}
```

A conversation can be continued by passing its returned `conversation_id`.

## Current limitations

- Local AI requires a compatible computer with Ollama and the selected model installed.
- Clerk and database configuration are still required for the current authenticated, persistent chat API.
- A local Ollama instance is not an internet-hosted 24/7 service.
- Streaming, rate limiting, account export/deletion, and provider-specific usage controls remain follow-up work.
- Voice capture and on-device wake-word detection belong in the client apps; no always-on microphone service is included in this backend phase.
