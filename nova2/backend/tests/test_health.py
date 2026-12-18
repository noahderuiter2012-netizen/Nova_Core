from fastapi.testclient import TestClient

from nova_core.main import app

client = TestClient(app)


def test_liveness_returns_alive() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_readiness_returns_ready() -> None:
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_capabilities_reports_configuration_without_secrets() -> None:
    response = client.get("/health/capabilities")
    assert response.status_code == 200
    payload = response.json()
    assert "ai" in payload
    assert "authentication" in payload
    assert "database" in payload
    assert payload["features"] == ["chat", "conversation_history", "task_planning", "tool_registry", "guarded_tool_invocation", "explicit_memory"]
    assert "api_key" not in payload
