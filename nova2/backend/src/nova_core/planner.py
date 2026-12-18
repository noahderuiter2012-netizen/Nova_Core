"""Structured task planning. Plans are proposals, not automatic execution orders."""

import json
from typing import Any, Protocol

from pydantic import BaseModel, Field, ValidationError

from nova_core.tool_registry import ToolPolicy, ToolRegistry


class PlannerModel(Protocol):
    async def reply(self, messages: list[dict[str, str]]) -> str: ...


class PlanStep(BaseModel):
    id: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=600)
    tool_name: str | None = None
    tool_arguments: dict[str, Any] = Field(default_factory=dict)
    requires_approval: bool = False


class TaskPlan(BaseModel):
    goal: str = Field(min_length=1, max_length=500)
    summary: str = Field(min_length=1, max_length=1000)
    steps: list[PlanStep] = Field(min_length=1, max_length=12)
    user_input_needed: list[str] = Field(default_factory=list, max_length=8)


class TaskPlanner:
    def __init__(self, model: PlannerModel, registry: ToolRegistry) -> None:
        self.model = model
        self.registry = registry

    async def create_plan(self, request: str) -> TaskPlan:
        available = self.registry.definitions()
        catalog = []
        for definition in available:
            registered = self.registry.get(definition.name)
            catalog.append({
                "name": definition.name,
                "description": definition.description,
                "risk": definition.risk.value,
                "policy": definition.policy.value,
                "arguments_schema": registered.argument_model.model_json_schema() if registered else {},
            })
        system = (
            "You are NOVA's task planner. Convert the user's request into a concise, "
            "realistic plan. Do not claim actions have been performed. Do not invent "
            "capabilities. Use only tool names from the supplied allowlist and supply "
            "arguments matching each tool schema. Any tool whose policy is "
            "approval_required must have requires_approval=true. Blocked tools must "
            "never be proposed. Return only valid JSON with keys goal, summary, steps, "
            "user_input_needed. Each step has id, title, description, tool_name "
            "(string or null), tool_arguments (object), requires_approval (boolean). "
            "If the task is unsafe, impossible, or needs clarification, explain that "
            "in the summary and user_input_needed rather than inventing a method."
        )
        prompt = (
            f"Available tools: {json.dumps(catalog)}\\n"
            f"User request: {request}\\n"
            "Return a JSON object matching the required schema."
        )
        raw = await self.model.reply([
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ])
        candidate = raw.strip()
        if candidate.startswith("```"):
            candidate = candidate.removeprefix("```json").removeprefix("```").strip()
            candidate = candidate.removesuffix("```").strip()
        try:
            plan = TaskPlan.model_validate_json(candidate)
        except (ValidationError, ValueError) as exc:
            raise ValueError("The planning model returned an invalid task plan") from exc

        for step in plan.steps:
            if step.tool_name is None:
                if step.tool_arguments:
                    raise ValueError("Tool arguments require a registered tool")
                continue
            registered = self.registry.get(step.tool_name)
            if registered is None or registered.definition.policy == ToolPolicy.BLOCKED:
                raise ValueError("The plan referenced a tool that is not available")
            if registered.definition.policy == ToolPolicy.APPROVAL_REQUIRED and not step.requires_approval:
                raise ValueError("The plan omitted a required approval")
            try:
                registered.argument_model.model_validate(step.tool_arguments)
            except ValidationError as exc:
                raise ValueError("The plan supplied invalid tool arguments") from exc
        return plan
