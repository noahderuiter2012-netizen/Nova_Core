# NOVA 2.0

NOVA 2.0 is a cloud-first personal AI platform with optional, explicitly enrolled local compute.

## Phase 1 status

The `nova-2.0-foundation` branch now contains:
- FastAPI backend and health endpoints.
- Async SQLAlchemy database layer and initial PostgreSQL schema.
- Clerk-compatible JWT verification boundary.
- Configurable OpenAI-compatible chat model adapter.
- Authenticated, account-scoped chat and conversation history endpoints.
- Conversation summaries, history retrieval, automatic conversation titles, and capability status endpoint.
- Dockerfile, environment template, CI workflow, and setup documentation.
- Original personality and privacy-aware voice specification.

- Responsive React + TypeScript web client with the minimalist cyan-orb interface, Clerk sign-in, chat, task-planning mode, and memory manager.

This is an early development foundation, not a deployed production assistant. The web client and backend are not yet deployed or connected to provisioned cloud services. Tool execution beyond the restricted internal tool registry is not implemented; task plans are proposals only. Managed services and credentials still need to be provisioned and configured.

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

## Web client quick start

Requirements: Node.js 20+ and a Clerk application.

```bash
cd nova2/frontend
cp .env.example .env.local
npm install
npm run dev
```

Set `VITE_CLERK_PUBLISHABLE_KEY` and `VITE_NOVA_API_URL` in `.env.local`. Configure the backend CORS allowlist to include the web client's origin. Keep all model-provider secrets on the backend.

See the [web client setup](frontend/README.md), [Phase 1 setup](PHASE1_SETUP.md), [architecture](ARCHITECTURE.md), [implementation plan](IMPLEMENTATION_PLAN.md), and [personality guide](PERSONALITY.md).

## Principles

1. Cloud availability does not depend on Noah's personal PC.
2. Local compute is optional, authenticated, revocable, and restricted to explicitly assigned jobs.
3. All user data is tenant-scoped and access-controlled.
4. External side effects require policy checks and user approval where appropriate.
5. Provider integrations sit behind interfaces so models and vendors can be changed without rewriting the core.
