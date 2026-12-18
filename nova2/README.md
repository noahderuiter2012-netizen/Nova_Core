# NOVA 2.0

NOVA 2.0 is a cloud-first personal AI platform with optional, explicitly enrolled local compute.

## Phase 1 status

The `nova-2.0-foundation` branch now contains:
- FastAPI backend and health endpoints.
- Async SQLAlchemy database layer and initial PostgreSQL schema.
- Clerk-compatible JWT verification boundary.
- Configurable OpenAI-compatible chat model adapter.
- Authenticated, account-scoped conversation endpoint.
- Dockerfile, environment template, CI workflow, and setup documentation.
- Original personality and privacy-aware voice specification.

This is an early development foundation, not a deployed production assistant. Managed services and credentials still need to be provisioned and configured.

## Backend quick start

Requirements: Python 3.11+ and a PostgreSQL database with the migration applied.

```bash
cd nova2/backend
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -e ".[dev]"
uvicorn nova_core.main:app --reload
```

Copy `.env.example` to `.env` and configure database, Clerk JWT, and AI provider values. Never commit `.env` or expose provider credentials in client apps.

See [Phase 1 setup](PHASE1_SETUP.md), [architecture](ARCHITECTURE.md), [implementation plan](IMPLEMENTATION_PLAN.md), and [personality guide](PERSONALITY.md).

## Principles

1. Cloud availability does not depend on Noah's personal PC.
2. Local compute is optional, authenticated, revocable, and restricted to explicitly assigned jobs.
3. All user data is tenant-scoped and access-controlled.
4. External side effects require policy checks and user approval where appropriate.
5. Provider integrations sit behind interfaces so models and vendors can be changed without rewriting the core.
