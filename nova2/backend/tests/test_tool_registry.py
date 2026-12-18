import pytest
from pydantic import ValidationError
from pydantic import BaseModel

from nova_core.tool_registry import (
    CalculatorInput,
    RegisteredTool,
    ToolDefinition,
    ToolPolicy,
    ToolRegistry,
    ToolRisk,
    calculate,
    registry,
)


def test_calculator_handles_basic_arithmetic() -> None:
    assert calculate(CalculatorInput(expression="(12 + 8) * 3")) == {"result": 60.0}


@pytest.mark.parametrize("expression", ["__import__('os')", "2 ** 100", "1 / 0", "open('secret')"])
def test_calculator_rejects_unsupported_expressions(expression: str) -> None:
    with pytest.raises((ValueError, TypeError)):
        calculate(CalculatorInput(expression=expression))


def test_registry_exposes_only_allowlisted_tools() -> None:
    names = {item.name for item in registry.definitions()}
    assert names == {"calculator", "current_time"}


def test_registry_requires_approval_for_side_effect_tools() -> None:
    class EmptyArgs(BaseModel):
        pass

    guarded = ToolRegistry()
    guarded.register(RegisteredTool(
        definition=ToolDefinition(
            name="send_message",
            description="Send a message externally.",
            risk=ToolRisk.EXTERNAL_SIDE_EFFECT,
            policy=ToolPolicy.APPROVAL_REQUIRED,
            parameters={},
        ),
        argument_model=EmptyArgs,
        handler=lambda _: {"sent": True},
    ))
    with pytest.raises(PermissionError, match="approval"):
        guarded.invoke("send_message", {})


def test_registry_invokes_validated_safe_tool() -> None:
    assert registry.invoke("calculator", {"expression": "7 * 6"}) == {"result": 42.0}


def test_registry_rejects_extra_tool_arguments() -> None:
    with pytest.raises(ValidationError):
        registry.invoke("calculator", {"expression": "7 * 6", "extra": "not allowed"})


def test_registry_rejects_automatic_external_side_effect_tools() -> None:
    class EmptyArgs(BaseModel):
        pass

    guarded = ToolRegistry()
    with pytest.raises(ValueError, match="Only read-only tools"):
        guarded.register(RegisteredTool(
            definition=ToolDefinition(
                name="send_email",
                description="Send an email.",
                risk=ToolRisk.EXTERNAL_SIDE_EFFECT,
                policy=ToolPolicy.AUTO,
                parameters={},
            ),
            argument_model=EmptyArgs,
            handler=lambda _: {"sent": True},
        ))
