from fastapi.testclient import TestClient

from nova_core.main import app

client = TestClient(app)


def test_chat_rejects_missing_bearer_token() -> None:
    response = client.post("/api/v1/chat", json={"message": "Hello"})
    assert response.status_code == 401
