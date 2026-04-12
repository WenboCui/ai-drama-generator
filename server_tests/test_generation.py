"""Integration tests for generation trigger endpoints."""

import os

import httpx
import pytest
from httpx import ASGITransport

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"

CHINESE_SCRIPT = (
    "白领李明意外得到上古传承，获得透视和操控时间的能力。"
    "职场所向披靡的同时，发现神秘组织暗中操控世界。"
    "敌人步步紧逼，李明快速成长，最终揭露真相，拯救世界。"
)


@pytest.fixture
def app(temp_dir):
    from server.main import create_app

    return create_app(data_dir=temp_dir)


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def setup_project(client: httpx.AsyncClient) -> tuple[str, str]:
    """Register, log in, create a project. Returns (token, project_id)."""
    await client.post(
        "/api/auth/register",
        json={
            "username": "genuser",
            "password": "genpass123",
            "invite_code": "test-invite-code",
        },
    )
    resp = await client.post(
        "/api/auth/login",
        json={"username": "genuser", "password": "genpass123"},
    )
    token = resp.json()["access_token"]

    resp = await client.post(
        "/api/projects",
        json={"name": "Gen Project", "script": CHINESE_SCRIPT},
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = resp.json()["id"]
    return token, project_id


@pytest.mark.anyio
async def test_generate_storyboard(client):
    token, project_id = await setup_project(client)
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.post(
        f"/api/projects/{project_id}/generate/step1",
        headers=headers,
    )
    assert resp.status_code == 200
    scenes = resp.json()["scenes"]
    assert len(scenes) >= 4  # script is long enough for multiple scenes

    first_scene = scenes[0]
    assert first_scene["scene_number"] == 1
    assert first_scene["step1"]["status"] == "completed"
    assert "shot_description" in first_scene["step1"]
    assert "image_prompt" in first_scene["step1"]
    assert first_scene["step2"]["status"] == "not_started"
    assert first_scene["step3"]["status"] == "not_started"
    assert first_scene["step4"]["status"] == "not_started"
    assert first_scene["step5"]["status"] == "not_started"


@pytest.mark.anyio
async def test_generate_scene_step(client):
    token, project_id = await setup_project(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Generate storyboard first
    resp = await client.post(
        f"/api/projects/{project_id}/generate/step1",
        headers=headers,
    )
    scenes = resp.json()["scenes"]
    scene_num = scenes[0]["scene_number"]

    # Generate step2 for scene 1
    resp = await client.post(
        f"/api/projects/{project_id}/scenes/{scene_num}/generate/step2",
        headers=headers,
    )
    assert resp.status_code == 200
    scene = resp.json()
    assert scene["step2"]["status"] == "completed"
    assert "image_path" in scene["step2"]
    assert f"scene_{scene_num}.png" in scene["step2"]["image_path"]

    # Generate step3
    resp = await client.post(
        f"/api/projects/{project_id}/scenes/{scene_num}/generate/step3",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["step3"]["status"] == "completed"
    assert len(resp.json()["step3"]["dialogue"]) > 0

    # Generate step4
    resp = await client.post(
        f"/api/projects/{project_id}/scenes/{scene_num}/generate/step4",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["step4"]["status"] == "completed"
    assert "video_prompt" in resp.json()["step4"]
    assert "camera_movement" in resp.json()["step4"]
    assert "duration_seconds" in resp.json()["step4"]

    # Generate step5
    resp = await client.post(
        f"/api/projects/{project_id}/scenes/{scene_num}/generate/step5",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["step5"]["status"] == "completed"
    assert f"scene_{scene_num}.mp4" in resp.json()["step5"]["video_path"]
