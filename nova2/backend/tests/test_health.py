from fastapi.testclient import TestClient

import nova_core.main as main_module
from nova_core.main import app

client = TestClient(app)


def test_liveness_returns_alive() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_readiness_returns_ready_when_database_is_available(monkeypatch) -> None:
    async def database_ready() -> bool:
        return True

    monkeypatch.setattr(main_module, "check_database", database_ready)
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_readiness_returns_unavailable_when_database_is_missing(monkeypatch) -> None:
    async def database_unavailable() -> bool:
        return False

    monkeypatch.setattr(main_module, "check_database", database_unavailable)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert "database" in response.json()["detail"].lower()


def test_capabilities_reports_configuration_without_secrets() -> None:
    response = client.get("/health/capabilities")
    assert response.status_code == 200
    payload = response.json()
    assert "ai" in payload
    assert "authentication" in payload
    assert "database" in payload
    assert payload["database"]["configured"] is False
    assert payload["features"] == [
        "chat",
        "conversation_history",
        "task_planning",
        "tool_registry",
        "guarded_tool_invocation",
        "explicit_memory",
        "guardian_user_submitted_triage",
    ]
    assert "api_key" not in payload
