"""NOVA 2.0 API entry point."""

from fastapi import FastAPI

from nova_core.config import settings

app = FastAPI(
    title="NOVA Core",
    version="2.0.0",
    description="Cloud-first personal AI platform API.",
)


@app.get("/health/live", tags=["health"])
async def liveness() -> dict[str, str]:
    """Confirm that the API process is alive."""
    return {"status": "alive", "service": settings.nova_service_name}


@app.get("/health/ready", tags=["health"])
async def readiness() -> dict[str, str]:
    """Basic readiness endpoint; dependency checks will be added with Phase 1 persistence."""
    return {"status": "ready", "environment": settings.nova_env}
