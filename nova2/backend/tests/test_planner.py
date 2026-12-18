import pytest

from nova_core.planner import TaskPlanner
from nova_core.tool_registry import registry


class FakeModel:
    def __init__(self, response: str) -> None:
        self.response = response

    async def reply(self, messages: list[dict[str, str]]) -> str:
        return self.response


@pytest.mark.asyncio
async def test_planner_validates_and_returns_plan() -> None:
    model = FakeModel(
        '{"goal":"Calculate a total","summary":"Use the calculator.",'
        '"steps":[{"id":1,"title":"Calculate","description":"Add the values.",'
        '"tool_name":"calculator","tool_arguments":{"expression":"12 + 8"},"requires_approval":false}],"user_input_needed":[]}'
    )
    plan = await TaskPlanner(model, registry).create_plan("Add 12 and 8")
    assert plan.goal == "Calculate a total"
    assert plan.steps[0].tool_name == "calculator"


@pytest.mark.asyncio
async def test_planner_rejects_unknown_tool() -> None:
    model = FakeModel(
        '{"goal":"Do something","summary":"Run a made-up tool.",'
        '"steps":[{"id":1,"title":"Run","description":"Run it.",'
        '"tool_name":"run_shell","requires_approval":false}],"user_input_needed":[]}'
    )
    with pytest.raises(ValueError, match="not available"):
        await TaskPlanner(model, registry).create_plan("Run a command")


@pytest.mark.asyncio
async def test_planner_rejects_invalid_tool_arguments() -> None:
    model = FakeModel(
        '{"goal":"Calculate","summary":"Use the calculator.",'
        '"steps":[{"id":1,"title":"Calculate","description":"Evaluate the expression.",'
        '"tool_name":"calculator","tool_arguments":{"expression":"2 + 2","unexpected":true},'
        '"requires_approval":false}],"user_input_needed":[]}'
    )
    with pytest.raises(ValueError, match="invalid tool arguments"):
        await TaskPlanner(model, registry).create_plan("Calculate safely")
