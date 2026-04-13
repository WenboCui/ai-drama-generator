"""Integration tests for auth API routes (register and login)."""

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


@pytest.mark.anyio
async def test_register_and_login(client):
    # Register
    resp = await client.post(
        "/api/auth/register",
        json={
            "username": "alice",
            "password": "secret123",
            "invite_code": "test-invite-code",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "alice"
    assert "id" in data

    # Login
    resp = await client.post(
        "/api/auth/login",
        json={"username": "alice", "password": "secret123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.anyio
async def test_register_wrong_invite_code(client):
    resp = await client.post(
        "/api/auth/register",
        json={
            "username": "bob",
            "password": "secret123",
            "invite_code": "wrong-code",
        },
    )
    assert resp.status_code == 403
    assert resp.json()["detail"] == "Invalid invite code"


@pytest.mark.anyio
async def test_login_wrong_password(client):
    # Register first
    await client.post(
        "/api/auth/register",
        json={
            "username": "carol",
            "password": "correct-password",
            "invite_code": "test-invite-code",
        },
    )

    # Login with wrong password
    resp = await client.post(
        "/api/auth/login",
        json={"username": "carol", "password": "wrong-password"},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Invalid credentials"


@pytest.mark.anyio
async def test_duplicate_username(client):
    # Register first user
    resp = await client.post(
        "/api/auth/register",
        json={
            "username": "dave",
            "password": "secret123",
            "invite_code": "test-invite-code",
        },
    )
    assert resp.status_code == 201

    # Register same username again
    resp = await client.post(
        "/api/auth/register",
        json={
            "username": "dave",
            "password": "other-password",
            "invite_code": "test-invite-code",
        },
    )
    assert resp.status_code == 409
    assert resp.json()["detail"] == "Username already exists"
