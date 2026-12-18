"""Authenticated task planning and guarded tool API."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ValidationError

from nova_core.identity import Principal, get_current_principal
from nova_core.intelligence import ModelUnavailable, OpenAICompatibleChat
from nova_core.planner import TaskPlanner
from nova_core.tool_registry import registry

router = APIRouter(prefix="/tasks", tags=["tasks"])
planner = TaskPlanner(OpenAICompatibleChat(), registry)


class PlanRequest(BaseModel):
    request: str = Field(min_length=3, max_length=6000)


class ToolInvokeRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


@router.get("/tools")
async def list_available_tools(
    _: Principal = Depends(get_current_principal),  # noqa: B008
) -> list[dict[str, object]]:
    """List the allowlisted tools and their approval policy."""
    return [item.model_dump(mode="json") for item in registry.definitions()]


@router.post("/tools/{tool_name}/invoke")
async def invoke_tool(
    tool_name: str,
    body: ToolInvokeRequest,
    _: Principal = Depends(get_current_principal),  # noqa: B008
) -> dict[str, object]:
    """Invoke an allowlisted tool only when its registry policy permits automatic use."""
    try:
        result = registry.invoke(tool_name, body.arguments)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Tool not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Invalid tool arguments") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"tool": tool_name, "result": result}


@router.post("/plan")
async def create_task_plan(
    body: PlanRequest,
    _: Principal = Depends(get_current_principal),  # noqa: B008
) -> dict[str, object]:
    """Create a validated task proposal. No tool is executed by this endpoint."""
    try:
        plan = await planner.create_plan(body.request)
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"status": "proposed", "plan": plan.model_dump(mode="json")}
