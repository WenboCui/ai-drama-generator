import os

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"

import pytest
from httpx import AsyncClient, ASGITransport

from server.main import create_app


@pytest.fixture
def app(temp_dir):
    return create_app(data_dir=temp_dir)


async def setup_project_with_category(client: AsyncClient) -> tuple[str, str]:
    await client.post("/api/auth/register", json={"username": "bsuser", "password": "pass", "invite_code": "test-invite-code"})
    resp = await client.post("/api/auth/login", json={"username": "bsuser", "password": "pass"})
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    resp = await client.post("/api/categories", json={"name": "Test Cat", "description": "test"}, headers=headers)
    cat_id = resp.json()["id"]
    resp = await client.post("/api/projects", json={"name": "BS Test", "script": "A fruit story", "category_id": cat_id}, headers=headers)
    return token, resp.json()["id"]


@pytest.mark.anyio
async def test_brainstorm_flow(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token, pid = await setup_project_with_category(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Start session
        resp = await client.post(f"/api/projects/{pid}/brainstorm/start", json={
            "reference_text": "Apple man: Hey! That's my sandwich!\nBanana man: Finders keepers!",
        }, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "active"
        assert len(data["messages"]) >= 2  # system + user + assistant = at least 3, but system may be excluded from response

        # Reply
        resp = await client.post(f"/api/projects/{pid}/brainstorm/reply", json={"content": "3D Pixar"}, headers=headers)
        assert resp.status_code == 200

        # Get session
        resp = await client.get(f"/api/projects/{pid}/brainstorm", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

        # Generate brief
        resp = await client.post(f"/api/projects/{pid}/brainstorm/generate", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "completed"
        assert data["project_brief"] is not None


@pytest.mark.anyio
async def test_brainstorm_no_session(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token, pid = await setup_project_with_category(client)
        headers = {"Authorization": f"Bearer {token}"}
        resp = await client.get(f"/api/projects/{pid}/brainstorm", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "none"
