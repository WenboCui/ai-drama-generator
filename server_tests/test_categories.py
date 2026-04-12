"""Integration tests for category CRUD and knowledge summary endpoints."""

import os

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"

import pytest
from httpx import AsyncClient, ASGITransport

from server.main import create_app


@pytest.fixture
def app(temp_dir):
    return create_app(data_dir=temp_dir)


async def get_auth_token(client: AsyncClient) -> str:
    await client.post(
        "/api/auth/register",
        json={
            "username": "catuser",
            "password": "pass",
            "invite_code": "test-invite-code",
        },
    )
    resp = await client.post(
        "/api/auth/login",
        json={"username": "catuser", "password": "pass"},
    )
    return resp.json()["access_token"]


@pytest.mark.anyio
async def test_category_crud(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Create
        resp = await client.post(
            "/api/categories",
            json={"name": "Fruit People", "description": "3D fruit characters"},
            headers=headers,
        )
        assert resp.status_code == 201
        cat = resp.json()
        assert cat["name"] == "Fruit People"
        cat_id = cat["id"]

        # List
        resp = await client.get("/api/categories", headers=headers)
        assert len(resp.json()) == 1

        # Update
        resp = await client.put(
            f"/api/categories/{cat_id}",
            json={"name": "Fruit People v2"},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Fruit People v2"

        # Knowledge summary
        resp = await client.get(
            f"/api/categories/{cat_id}/knowledge", headers=headers
        )
        assert resp.status_code == 200
        assert "core" in resp.json()

        # Delete
        resp = await client.delete(
            f"/api/categories/{cat_id}", headers=headers
        )
        assert resp.status_code == 204

        resp = await client.get("/api/categories", headers=headers)
        assert len(resp.json()) == 0


@pytest.mark.anyio
async def test_project_with_category(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await client.post(
            "/api/categories",
            json={"name": "Test Cat", "description": "test"},
            headers=headers,
        )
        cat_id = resp.json()["id"]

        resp = await client.post(
            "/api/projects",
            json={
                "name": "My Video",
                "script": "A story",
                "category_id": cat_id,
            },
            headers=headers,
        )
        assert resp.status_code == 201
        assert resp.json().get("category_id") == cat_id
