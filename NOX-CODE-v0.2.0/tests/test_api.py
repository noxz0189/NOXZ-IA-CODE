import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "projects.sqlite3"))
    monkeypatch.setenv("ADMIN_USERNAME", "test-admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "test-password")
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret-with-more-than-32-characters")
    monkeypatch.setenv("AI_MODE", "demo")
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.delenv("AI_MODEL", raising=False)
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client


def login(client):
    response = client.post(
        "/api/login",
        json={"username": "test-admin", "password": "test-password"},
    )
    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "httponly" in cookie.lower()
    assert "secure" in cookie.lower()
    csrf = client.get("/api/me").json()["csrf"]
    return {"X-CSRF-Token": csrf}


def test_private_project_editing_versions_restore_and_exports(client):
    assert client.get("/api/projects").status_code == 401
    headers = login(client)
    created = client.post(
        "/api/projects",
        headers=headers,
        json={"title": "Mi proyecto", "idea": "Una historia sobre una puerta secreta."},
    )
    assert created.status_code == 201
    project = created.json()
    project_id = project["id"]
    assert project["characters"] == []

    versions = client.get(f"/api/projects/{project_id}/versions")
    assert [item["version"] for item in versions.json()] == [1]
    project["story"] = "La protagonista encuentra la llave."
    project["characters"] = [{"name": "Ada", "personality": "Curiosa"}]
    updated = client.put(f"/api/projects/{project_id}", headers=headers, json=project)
    assert updated.status_code == 200
    assert updated.json()["characters"][0]["name"] == "Ada"
    assert len(client.get(f"/api/projects/{project_id}/versions").json()) == 2

    restored = client.post(
        f"/api/projects/{project_id}/versions/1/restore",
        headers=headers,
        json={},
    )
    assert restored.status_code == 200
    assert restored.json()["story"] == ""
    assert len(client.get(f"/api/projects/{project_id}/versions").json()) == 3

    assert client.get(f"/api/projects/{project_id}/export?format=json").status_code == 200
    markdown = client.get(f"/api/projects/{project_id}/export?format=markdown")
    assert markdown.status_code == 200
    assert "# Mi proyecto" in markdown.text
    assert client.get("/api/media/capabilities").status_code == 200


def test_authentication_csrf_and_demo_are_visible_without_exposing_key(client):
    headers = login(client)
    assert client.post("/api/projects", json={"title": "Sin CSRF"}).status_code == 403
    project = client.post(
        "/api/projects",
        headers=headers,
        json={"title": "Historia demo", "idea": "Un gato encuentra una brújula."},
    ).json()
    generated = client.post(
        f"/api/projects/{project['id']}/ai",
        headers=headers,
        json={"action": "generate"},
    )
    assert generated.status_code == 200
    assert generated.json()["is_demo"] is True
    assert generated.json()["ai_mode"] == "demo"
    assert client.get("/api/status").json()["ai_mode"] == "demo"
    assert "AI_API_KEY" not in client.get("/").text


def test_demo_does_not_pretend_to_continue_with_real_ai(client):
    headers = login(client)
    project = client.post(
        "/api/projects",
        headers=headers,
        json={"title": "Proyecto", "idea": "Una historia sobre una isla remota."},
    ).json()
    response = client.post(
        f"/api/projects/{project['id']}/ai",
        headers=headers,
        json={"action": "continue"},
    )
    assert response.status_code == 503
    assert "modo demo" in response.json()["detail"]


def test_configured_origin_is_checked_for_mutations(client, monkeypatch):
    headers = login(client)
    monkeypatch.setenv("APP_ORIGIN", "https://studio.example")
    response = client.post(
        "/api/projects",
        headers={**headers, "Origin": "https://attacker.example"},
        json={"title": "Blocked"},
    )
    assert response.status_code == 403
    response = client.post(
        "/api/projects",
        headers={**headers, "Origin": "https://studio.example"},
        json={"title": "Allowed"},
    )
    assert response.status_code == 201


def test_weak_session_secret_rejects_login(client, monkeypatch):
    monkeypatch.setenv("SESSION_SECRET", "unsafe")
    response = client.post(
        "/api/login",
        json={"username": "test-admin", "password": "test-password"},
    )
    assert response.status_code == 503
