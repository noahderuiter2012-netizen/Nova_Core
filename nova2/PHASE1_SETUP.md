# Phase 1 — Setup checklist

The code is scaffolded, but the service is not live until external services are provisioned and secrets are configured.

## Required services
1. Managed PostgreSQL database.
2. Clerk application for authentication.
3. An AI provider account and API key.
4. A cloud container host for the FastAPI API.

## Environment
Copy `backend/.env.example` to `backend/.env` and set:
- `DATABASE_URL`: PostgreSQL async URL.
- `AUTH_JWKS_URL` and `AUTH_ISSUER`: values from Clerk's JWT configuration.
- `AUTH_AUDIENCE`: only if the selected Clerk JWT template defines an audience.
- `AI_API_KEY` and `AI_MODEL`: server-side provider credentials and model identifier.
- `AI_BASE_URL`: provider's OpenAI-compatible API base URL.

Never commit `.env` or expose provider credentials in browser/mobile code.

## Database
Apply `backend/migrations/001_initial.sql` to the managed PostgreSQL database before enabling chat persistence. The migration is intentionally explicit; the API does not silently create production tables at startup.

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
- Clerk and AI credentials must be provisioned; no credentials are included.
- The SQL migration must be applied before chat requests can persist.
- Streaming, rate limiting, account export/deletion, and provider-specific usage controls remain follow-up work.
- Voice capture and on-device wake-word detection belong in the client apps; no always-on microphone service is included in this backend phase.
