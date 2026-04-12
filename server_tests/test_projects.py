"""Integration tests for project CRUD, character CRUD, and scene endpoints."""

import os

import httpx
import pytest
from httpx import ASGITransport

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"


@pytest.fixture
def app(temp_dir):
    from server.main import create_app

    return create_app(data_dir=temp_dir)


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def get_auth_token(client: httpx.AsyncClient) -> str:
    """Register a user and log in, returning the bearer token."""
    await client.post(
        "/api/auth/register",
        json={
            "username": "testuser",
            "password": "testpass123",
            "invite_code": "test-invite-code",
        },
    )
    resp = await client.post(
        "/api/auth/login",
        json={"username": "testuser", "password": "testpass123"},
    )
    return resp.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.anyio
async def test_create_and_list_projects(client):
    token = await get_auth_token(client)
    headers = auth_headers(token)

    # Create two projects
    resp1 = await client.post(
        "/api/projects",
        json={"name": "Project A", "script": "Script A content"},
        headers=headers,
    )
    assert resp1.status_code == 201
    assert resp1.json()["name"] == "Project A"

    resp2 = await client.post(
        "/api/projects",
        json={"name": "Project B", "script": "Script B content"},
        headers=headers,
    )
    assert resp2.status_code == 201

    # List projects
    resp = await client.get("/api/projects", headers=headers)
    assert resp.status_code == 200
    projects = resp.json()["projects"]
    assert len(projects) == 2
    names = {p["name"] for p in projects}
    assert names == {"Project A", "Project B"}


@pytest.mark.anyio
async def test_project_crud(client):
    token = await get_auth_token(client)
    headers = auth_headers(token)

    # Create
    resp = await client.post(
        "/api/projects",
        json={"name": "To Delete", "script": "Some script"},
        headers=headers,
    )
    assert resp.status_code == 201
    project_id = resp.json()["id"]

    # Get
    resp = await client.get(f"/api/projects/{project_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "To Delete"

    # Delete
    resp = await client.delete(f"/api/projects/{project_id}", headers=headers)
    assert resp.status_code == 204

    # Verify 404
    resp = await client.get(f"/api/projects/{project_id}", headers=headers)
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_character_crud(client):
    token = await get_auth_token(client)
    headers = auth_headers(token)

    # Create project
    resp = await client.post(
        "/api/projects",
        json={"name": "Char Project", "script": "Script with chars"},
        headers=headers,
    )
    project_id = resp.json()["id"]

    # Add character
    resp = await client.post(
        f"/api/projects/{project_id}/characters",
        json={"name": "Alice", "description": "Main protagonist"},
        headers=headers,
    )
    assert resp.status_code == 201
    char = resp.json()
    assert char["name"] == "Alice"
    assert char["reference_images"] == []
    char_id = char["id"]

    # List characters
    resp = await client.get(
        f"/api/projects/{project_id}/characters", headers=headers
    )
    assert resp.status_code == 200
    assert len(resp.json()["characters"]) == 1

    # Update character
    resp = await client.put(
        f"/api/projects/{project_id}/characters/{char_id}",
        json={"name": "Alice Updated"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Alice Updated"
    assert resp.json()["description"] == "Main protagonist"  # unchanged

    # Delete character
    resp = await client.delete(
        f"/api/projects/{project_id}/characters/{char_id}",
        headers=headers,
    )
    assert resp.status_code == 204

    # Verify deleted
    resp = await client.get(
        f"/api/projects/{project_id}/characters", headers=headers
    )
    assert len(resp.json()["characters"]) == 0


@pytest.mark.anyio
async def test_update_scene(client):
    token = await get_auth_token(client)
    headers = auth_headers(token)

    # Create project
    resp = await client.post(
        "/api/projects",
        json={
            "name": "Scene Test",
            "script": "白领李明意外得到上古传承，获得透视和操控时间的能力。",
        },
        headers=headers,
    )
    project_id = resp.json()["id"]

    # Generate storyboard to populate scenes
    resp = await client.post(
        f"/api/projects/{project_id}/generate/step1",
        headers=headers,
    )
    assert resp.status_code == 200
    scenes = resp.json()["scenes"]
    assert len(scenes) > 0
    scene_num = scenes[0]["scene_number"]

    # Update scene step2
    resp = await client.put(
        f"/api/projects/{project_id}/scenes/{scene_num}",
        json={"step2": {"status": "completed", "image_path": "/custom/path.png"}},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["step2"]["status"] == "completed"
    assert resp.json()["step2"]["image_path"] == "/custom/path.png"


@pytest.mark.anyio
async def test_requires_auth(client):
    resp = await client.get("/api/projects")
    assert resp.status_code == 401
