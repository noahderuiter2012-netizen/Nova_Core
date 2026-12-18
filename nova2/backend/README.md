# NOVA Core Backend

FastAPI modular monolith for NOVA 2.0.

## Implemented modules

- `main.py`: application entry point, CORS, routes, health endpoints.
- `config.py`: environment-backed settings.
- `db.py`: async SQLAlchemy engine and request-scoped sessions.
- `models.py`: initial user, conversation, and message models.
- `identity.py`: Clerk-compatible JWT verification using configured issuer and JWKS.
- `intelligence.py`: provider-neutral protocol and OpenAI-compatible chat adapter.
- `chat.py`: authenticated conversation endpoint with account ownership checks.

## API

- `GET /health/live`
- `GET /health/ready`
- `POST /api/v1/chat` (Bearer token required)

The chat endpoint expects `{"message":"Hello, Nova"}` and optionally a `conversation_id` to continue a conversation.

See [Phase 1 setup](../PHASE1_SETUP.md). Configure secrets in a local `.env`; never commit credentials.


## Conversation API

All conversation endpoints require a valid Clerk-issued bearer token.

- `POST /api/v1/chat` — send a message; optionally include an existing `conversation_id`.
- `GET /api/v1/conversations?limit=20&offset=0` — list the signed-in user's conversations, newest first. Limit is 1–100.
- `GET /api/v1/conversations/{conversation_id}` — retrieve one conversation and its message history. Other users' conversations return 404.
- `GET /health/capabilities` — report which core services are configured, without exposing credentials.

The chat endpoint includes the latest 30 stored messages as model context. Conversation history is kept account-scoped at the API boundary.
