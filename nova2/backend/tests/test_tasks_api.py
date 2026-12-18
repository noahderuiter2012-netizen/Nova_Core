from fastapi.testclient import TestClient

from nova_core.identity import Principal, get_current_principal
from nova_core.main import app

client = TestClient(app)


def setup_function() -> None:
    app.dependency_overrides[get_current_principal] = lambda: Principal(user_id="test-user")


def teardown_function() -> None:
    app.dependency_overrides.pop(get_current_principal, None)


def test_authenticated_calculator_tool_invocation() -> None:
    response = client.post(
        "/api/v1/tasks/tools/calculator/invoke",
        json={"arguments": {"expression": "6 * 7"}},
    )
    assert response.status_code == 200
    assert response.json()["result"] == {"result": 42.0}


def test_unknown_tool_cannot_be_invoked() -> None:
    response = client.post(
        "/api/v1/tasks/tools/run_shell/invoke",
        json={"arguments": {}},
    )
    assert response.status_code == 404


def test_invalid_tool_arguments_are_rejected() -> None:
    response = client.post(
        "/api/v1/tasks/tools/calculator/invoke",
        json={"arguments": {"expression": "2 + 2", "extra": "no"}},
    )
    assert response.status_code == 422
