# NOVA Core Backend

FastAPI modular monolith for NOVA 2.0.

## Implemented modules

- `main.py`: application entry point, CORS, routes, health endpoints.
- `config.py`: environment-backed settings.
- `db.py`: async SQLAlchemy engine and request-scoped sessions.
- `models.py`: initial user, conversation, and message models.
- `identity.py`: Clerk-compatible JWT verification using configured issuer and JWKS.
- `intelligence.py`: provider-neutral protocol and OpenAI-compatible chat adapter. Local-only mode is enforced by default; hosted providers are blocked unless explicitly enabled.
- `chat.py`: authenticated conversation endpoint with account ownership checks.
- `guardian.py`: authenticated, account-scoped triage of user-submitted suspicious material. It does not visit URLs or verify external claims.

## API

- `GET /health/live`
- `GET /health/ready`
- `POST /api/v1/guardian/triage` — analyse user-submitted text and an optional public domain; preliminary only.
- `GET /api/v1/guardian/cases` — list the signed-in user's recent triage cases.\n- `DELETE /api/v1/guardian/cases/{case_id}` — delete one of the signed-in user's cases.
- `POST /api/v1/chat` (Bearer token required)

The chat endpoint expects `{"message":"Hello, Nova"}` and optionally a `conversation_id` to continue a conversation.

See [Phase 1 setup](../PHASE1_SETUP.md). `AI_LOCAL_ONLY=true` is the default and prevents external model calls. Configure settings in a local `.env`; never commit credentials. The phone-first model integration plan is in [Android Local AI](../ANDROID_LOCAL_AI.md).


## Conversation API

All conversation endpoints require a valid Clerk-issued bearer token.

- `POST /api/v1/chat` — send a message; optionally include an existing `conversation_id`.
- `GET /api/v1/conversations?limit=20&offset=0` — list the signed-in user's conversations, newest first. Limit is 1–100.
- `GET /api/v1/conversations/{conversation_id}` — retrieve one conversation and its message history. Other users' conversations return 404.
- `GET /health/capabilities` — report which core services are configured, without exposing credentials.

The chat endpoint includes the latest 30 stored messages as model context. Conversation history is kept account-scoped at the API boundary.


## Planning, tools, and explicit memory

- `POST /api/v1/tasks/plan` — create a validated task proposal. Planning does not execute tools.
- `GET /api/v1/tasks/tools` — list the allowlisted tools and their risk/approval policies.
- `POST /api/v1/tasks/tools/{tool_name}/invoke` — invoke a registered tool only when its policy permits automatic use; approval-required tools are denied.
- `GET /api/v1/memories` — list the signed-in user's saved memory items.
- `POST /api/v1/memories` — explicitly save a memory item with `content` and optional `category`.
- `DELETE /api/v1/memories/{memory_id}` — delete one of the signed-in user's memory items.

The first allowlisted tools are a restricted arithmetic calculator and UTC clock. Tool arguments are schema-validated; arbitrary shell or Python execution is not exposed. Tools marked as requiring approval cannot be invoked by the registry without a future approval flow. The chat context may include up to 30 explicitly saved memory items belonging to the signed-in account.

Apply SQL migrations in order: `migrations/001_initial.sql`, `migrations/002_memories.sql`, then `migrations/003_guardian_cases.sql`. Guardian case history requires the third migration to be applied.


## Optional Cloudflare Workers AI provider

The backend supports Cloudflare Workers AI through its OpenAI-compatible Chat Completions endpoint. This keeps inference off the user's phone and keeps the Cloudflare token on the server.

For a zero-spend setup, use the Cloudflare Workers Free plan and monitor the daily 10,000-Neuron allowance. Requests stop when the free allowance or provider capacity is exhausted; NOVA must not silently switch to a paid provider.

Configure these backend environment variables only after the account owner has reviewed the provider's age and account requirements:

- `AI_LOCAL_ONLY=false`
- `AI_PROVIDER=cloudflare_workers_ai`
- `AI_ACCOUNT_ID=<Cloudflare account ID>`
- `AI_API_KEY=<server-side Cloudflare API token>`
- `AI_MODEL=@cf/google/gemma-4-26b-a4b-it`

Never put `AI_API_KEY` in frontend code, a public repository, or a browser request. Keep `AI_LOCAL_ONLY=true` until the backend is deployed with protected secrets and authentication. The model ID is configurable so it can be changed after benchmarking.


## Guardian triage — initial release

The first Guardian capability accepts suspicious-message text and an optional public domain. It analyses only what the user submits, stores a private account-scoped case, and returns a structured preliminary assessment.

**Important limitations:** this version does not visit or resolve domains, fetch reputation feeds, inspect attachments, or verify claims against external sources. Its assessment is not proof and must not be presented as a confirmed finding. It never submits reports or contacts third parties. Review the result carefully and use the relevant platform's official reporting process when appropriate.

Do not submit passwords, authentication codes, payment details, private messages containing sensitive personal information, or illegal material.
