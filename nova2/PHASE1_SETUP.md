# Phase 1 — Foundation setup

## Current state

The NOVA 2.0 repository contains a React + TypeScript web client, a FastAPI backend, authenticated API boundaries, streaming chat, explicit account-scoped memory, task planning, and a guarded tool registry.

The application is **not yet a fully deployed cloud assistant**. A working deployment still requires a verified database, authentication configuration, a hosted model configuration, and an API host. The current local Ollama route requires a separate computer and is not suitable as the user's phone-only production setup.

## Zero-cost rule

NOVA must remain a €0 project. Do not add a payment method, enable a paid plan, or deploy a resource that can create charges. Free-tier eligibility, quotas, model availability, age requirements, and billing behaviour must be checked before selecting a provider. If a service cannot be verified as zero-cost, leave it unconfigured.

No provider credentials belong in the frontend or Git repository.

## AI provider status

The backend supports:
- Ollama for a locally hosted model.
- OpenAI-compatible hosted endpoints when explicitly enabled.
- Cloudflare Workers AI through its OpenAI-compatible endpoint when explicitly enabled and configured with an account ID and server-side token.

The hosted provider adapter is code support only. No Cloudflare account, model, quota, or zero-cost entitlement is assumed to be configured. Verify current model availability and free usage terms before choosing it.

Keep `AI_LOCAL_ONLY=true` until a hosted provider has been deliberately selected and verified. For a hosted provider, set `AI_LOCAL_ONLY=false` only on the server and store credentials in the host's secret manager.

## Required server configuration

Set these only after the relevant services have been selected:
- `DATABASE_URL`: PostgreSQL async connection URL.
- `AUTH_JWKS_URL` and `AUTH_ISSUER`: values from the chosen authentication provider.
- `AUTH_AUDIENCE`: only when the token configuration defines one.
- `AI_PROVIDER`, `AI_MODEL`, and provider-specific endpoint settings.
- `AI_API_KEY`: server-side secret only; never expose it to browser/mobile code.
- `NOVA_ALLOWED_ORIGINS`: exact deployed frontend origin(s).

The backend now treats an absent `DATABASE_URL` as unconfigured. `/health/ready` returns HTTP 503 unless it can successfully query the configured database. `/health/live` only confirms that the process is running.

## Database migrations

Apply these migrations in order:
1. `backend/migrations/001_initial.sql`
2. `backend/migrations/002_memories.sql`

The API does not silently create production tables at startup. Verify the migration result before enabling persistent chat or memory.

## Local development

From `nova2/backend`:
```bash
python -m venv .venv
# Activate the environment, then:
pip install -e ".[dev]"
uvicorn nova_core.main:app --reload
pytest -q
```

Local development without `DATABASE_URL` can start the API and run non-database endpoints, but database-backed routes return HTTP 503 until a database is configured.

## Phase 1 verification checklist

- [ ] Backend CI lint and tests pass on the final branch commit.
- [ ] Database service is verified zero-cost and migrations apply successfully.
- [ ] Authentication is configured and JWT verification is tested.
- [ ] Hosted model is verified zero-cost and responds successfully.
- [ ] API is deployed to a verified zero-cost host.
- [ ] Frontend is configured with the deployed API URL and published.
- [ ] Authenticated streaming chat works from Android.
- [ ] Conversations and explicitly saved memories persist across reloads.
- [ ] No secrets are present in source control or browser bundles.
- [ ] No selected service can incur charges without explicit approval.

## Current limitations

- The local Ollama model requires a separate computer.
- Hosted model support does not mean a hosted model is configured or free.
- The database and hosted authentication still need provisioning and end-to-end verification.
- Persistent background jobs, proactive monitoring, voice, vision, and external integrations are later-stage capabilities.
