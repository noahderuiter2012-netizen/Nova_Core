"""Async SQLAlchemy database lifecycle and request-scoped sessions."""

from collections.abc import AsyncIterator

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from nova_core.config import settings

engine = (
    create_async_engine(settings.database_url, pool_pre_ping=True)
    if settings.database_url.strip()
    else None
)
SessionFactory = (
    async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    if engine is not None
    else None
)


async def get_session() -> AsyncIterator[AsyncSession]:
    if SessionFactory is None:
        raise HTTPException(status_code=503, detail="NOVA database is not configured")
    async with SessionFactory() as session:
        yield session


async def check_database() -> bool:
    """Return true only when a configured database answers a lightweight query."""
    if engine is None:
        return False
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False
