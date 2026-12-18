"""Explicit, user-controlled long-term memory API."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nova_core.db import get_session
from nova_core.identity import Principal, get_current_principal
from nova_core.models import Memory, User

router = APIRouter(prefix="/memories", tags=["memory"])


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    category: str = Field(default="general", min_length=1, max_length=80)


class MemoryItem(BaseModel):
    id: UUID
    content: str
    category: str
    created_at: datetime
    updated_at: datetime


@router.get("", response_model=list[MemoryItem])
async def list_memories(
    limit: int = Query(default=50, ge=1, le=100),
    principal: Principal = Depends(get_current_principal),  # noqa: B008
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> list[MemoryItem]:
    result = await session.execute(
        select(Memory)
        .where(Memory.user_id == principal.user_id)
        .order_by(Memory.updated_at.desc(), Memory.id.desc())
        .limit(limit)
    )
    return [
        MemoryItem(
            id=item.id,
            content=item.content,
            category=item.category,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
        for item in result.scalars().all()
    ]


@router.post("", response_model=MemoryItem, status_code=201)
async def save_memory(
    body: MemoryCreate,
    principal: Principal = Depends(get_current_principal),  # noqa: B008
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> MemoryItem:
    user = await session.get(User, principal.user_id)
    if user is None:
        session.add(User(id=principal.user_id))
        await session.flush()
    item = Memory(user_id=principal.user_id, content=body.content.strip(), category=body.category.strip())
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return MemoryItem(
        id=item.id,
        content=item.content,
        category=item.category,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(
    memory_id: UUID,
    principal: Principal = Depends(get_current_principal),  # noqa: B008
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> None:
    result = await session.execute(
        select(Memory).where(Memory.id == memory_id, Memory.user_id == principal.user_id)
    )
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    await session.delete(item)
    await session.commit()
