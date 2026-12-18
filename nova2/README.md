# NOVA 2.0

NOVA 2.0 is a cloud-first personal AI platform with optional, explicitly enrolled local compute.

## Phase 1 status

This branch establishes the initial backend service skeleton and architecture documentation. It is not yet a production assistant: authentication, database persistence, model routing, tools, memory, and user interfaces are planned subsequent milestones.

## Backend quick start

Requirements: Python 3.11+

```bash
cd nova2/backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -e ".[dev]"
uvicorn nova_core.main:app --reload
```

Open `http://127.0.0.1:8000/health/live` to verify the service is running.

## Repository layout

- `backend/`: FastAPI service and tests.
- `ARCHITECTURE.md`: target infrastructure, trust boundaries, data flow, and deployment design.
- `IMPLEMENTATION_PLAN.md`: phased delivery plan and acceptance criteria.

## Principles

1. Cloud availability does not depend on Noah's personal PC.
2. Local compute is optional, authenticated, revocable, and restricted to explicitly assigned jobs.
3. All user data is tenant-scoped and access-controlled.
4. External side effects require policy checks and, where configured, user approval.
5. Provider integrations sit behind interfaces so models and vendors can be changed without rewriting the core.
