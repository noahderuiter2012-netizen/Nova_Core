"""Typed, allowlisted tool registry with explicit approval policy.

Only tools registered in this module can be exposed to the planner. Tool arguments
are validated before dispatch; arbitrary Python, shell, or browser execution is never
available through this registry.
"""

import ast
import operator
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ToolRisk(StrEnum):
    READ_ONLY = "read_only"
    REVERSIBLE = "reversible"
    EXTERNAL_SIDE_EFFECT = "external_side_effect"
    SENSITIVE = "sensitive"


class ToolPolicy(StrEnum):
    AUTO = "auto"
    APPROVAL_REQUIRED = "approval_required"
    BLOCKED = "blocked"


class ToolDefinition(BaseModel):
    model_config = ConfigDict(frozen=True)
    name: str
    description: str
    risk: ToolRisk
    policy: ToolPolicy
    parameters: dict[str, Any]


@dataclass(frozen=True)
class RegisteredTool:
    definition: ToolDefinition
    argument_model: type[BaseModel]
    handler: Callable[[BaseModel], Any]


class CalculatorInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expression: str = Field(min_length=1, max_length=120)


class EmptyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _evaluate_math(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _evaluate_math(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        value = float(node.value)
        if abs(value) > 1e12:
            raise ValueError("Number is outside the supported range")
        return value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left, right = _evaluate_math(node.left), _evaluate_math(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 8:
            raise ValueError("Exponent is outside the supported range")
        result = _BINARY_OPERATORS[type(node.op)](left, right)
        if abs(result) > 1e15:
            raise ValueError("Result is outside the supported range")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate_math(node.operand))
    raise ValueError("Only basic arithmetic is supported")


def calculate(arguments: CalculatorInput) -> dict[str, float]:
    try:
        tree = ast.parse(arguments.expression, mode="eval")
        return {"result": _evaluate_math(tree)}
    except (SyntaxError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError("Invalid arithmetic expression") from exc


def current_time(_: EmptyInput) -> dict[str, str]:
    return {"utc": datetime.now(UTC).isoformat()}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:
        name = tool.definition.name
        if name in self._tools:
            raise ValueError(f"Tool already registered: {name}")
        risk = tool.definition.risk
        policy = tool.definition.policy
        if risk == ToolRisk.SENSITIVE and policy != ToolPolicy.BLOCKED:
            raise ValueError("Sensitive tools must be blocked by policy")
        if risk != ToolRisk.READ_ONLY and policy == ToolPolicy.AUTO:
            raise ValueError("Only read-only tools may run automatically")
        self._tools[name] = tool

    def definitions(self) -> list[ToolDefinition]:
        return [tool.definition for tool in self._tools.values()]

    def get(self, name: str) -> RegisteredTool | None:
        return self._tools.get(name)

    def invoke(self, name: str, raw_arguments: dict[str, Any]) -> Any:
        tool = self.get(name)
        if tool is None:
            raise KeyError("Unknown tool")
        if tool.definition.policy == ToolPolicy.BLOCKED:
            raise PermissionError("This tool is blocked by policy")
        if tool.definition.policy == ToolPolicy.APPROVAL_REQUIRED:
            raise PermissionError("This tool requires user approval before execution")
        arguments = tool.argument_model.model_validate(raw_arguments)
        return tool.handler(arguments)


registry = ToolRegistry()
registry.register(RegisteredTool(
    definition=ToolDefinition(
        name="calculator",
        description="Evaluate basic arithmetic expressions. No code execution.",
        risk=ToolRisk.READ_ONLY,
        policy=ToolPolicy.AUTO,
        parameters=CalculatorInput.model_json_schema(),
    ),
    argument_model=CalculatorInput,
    handler=calculate,
))
registry.register(RegisteredTool(
    definition=ToolDefinition(
        name="current_time",
        description="Get the current UTC time.",
        risk=ToolRisk.READ_ONLY,
        policy=ToolPolicy.AUTO,
        parameters=EmptyInput.model_json_schema(),
    ),
    argument_model=EmptyInput,
    handler=current_time,
))
