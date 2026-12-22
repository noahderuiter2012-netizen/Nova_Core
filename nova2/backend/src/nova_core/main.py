"""NOVA 2.0 API entry point."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from nova_core.chat import router as chat_router
from nova_core.config import settings
from nova_core.conversations import router as conversations_router
from nova_core.db import check_database
from nova_core.memories import router as memories_router
from nova_core.guardian import router as guardian_router
from nova_core.tasks import router as tasks_router

app = FastAPI(
    title="NOVA Core",
    version="2.0.0",
    description="Cloud-first personal AI platform API.",
)

origins = [origin.strip() for origin in settings.nova_allowed_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(chat_router, prefix=settings.nova_api_prefix)
app.include_router(conversations_router, prefix=settings.nova_api_prefix)
app.include_router(tasks_router, prefix=settings.nova_api_prefix)
app.include_router(memories_router, prefix=settings.nova_api_prefix)
app.include_router(guardian_router, prefix=settings.nova_api_prefix)


@app.get("/health/live", tags=["health"])
async def liveness() -> dict[str, str]:
    return {"status": "alive", "service": settings.nova_service_name}


@app.get("/health/capabilities", tags=["health"])
async def capabilities() -> dict[str, object]:
    """Expose configured capabilities without leaking credentials or secret values."""
    provider = settings.ai_provider.strip().lower()
    credentials_ready = (
        provider == "ollama"
        or (provider == "openai_compatible" and bool(settings.ai_api_key))
        or (
            provider == "cloudflare_workers_ai"
            and bool(settings.ai_api_key and settings.ai_account_id)
        )
    )
    provider_allowed = provider == "ollama" or (
        provider in {"openai_compatible", "cloudflare_workers_ai"}
        and not settings.ai_local_only
    )
    return {
        "service": settings.nova_service_name,
        "ai": {
            "provider": provider,
            "local_only": settings.ai_local_only,
            "configured": provider_allowed and credentials_ready and bool(settings.ai_model),
        },
        "authentication": {"configured": bool(settings.auth_jwks_url and settings.auth_issuer)},
        "database": {"configured": bool(settings.database_url.strip())},
        "features": [
            "chat",
            "conversation_history",
            "task_planning",
            "tool_registry",
            "guarded_tool_invocation",
            "explicit_memory",
            "guardian_user_submitted_triage",
        ],
    }


@app.get("/health/ready", tags=["health"])
async def readiness() -> dict[str, str]:
    """Report ready only when the persistent database is reachable."""
    if not await check_database():
        raise HTTPException(status_code=503, detail="NOVA database is not configured or unavailable")
    return {"status": "ready", "environment": settings.nova_env}
