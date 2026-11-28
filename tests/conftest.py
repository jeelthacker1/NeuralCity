import pytest
from fastapi.testclient import TestClient
from services.api.main import app, rates


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("NEURALCITY_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("NEURALCITY_SETUP_TOKEN", "test-only-setup-token-12345")
    rates.clear()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin(client):
    client.post(
        "/api/auth/setup",
        json=dict(
            username="researcher",
            password="Test-password-12345",
            setup_token="test-only-setup-token-12345",
        ),
    )
    result = client.post(
        "/api/auth/login",
        json=dict(username="researcher", password="Test-password-12345"),
    )
    client.headers["x-csrf-token"] = result.json()["csrf"]
    return client
