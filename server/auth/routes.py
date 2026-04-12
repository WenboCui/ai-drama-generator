"""Auth API routes: register and login."""

import os

from fastapi import APIRouter, Depends, HTTPException, status

from server.auth.jwt import create_access_token
from server.auth.models import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    hash_password,
    verify_password,
)
from server.deps import get_data_storage
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api/auth", tags=["auth"])

ADMIN_INVITE_CODE = os.environ.get("ADMIN_INVITE_CODE", "default-invite-code")


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    req: RegisterRequest,
    storage: DataStorageInterface = Depends(get_data_storage),
):
    if req.invite_code != ADMIN_INVITE_CODE:
        raise HTTPException(status_code=403, detail="Invalid invite code")
    if storage.get_user(req.username) is not None:
        raise HTTPException(status_code=409, detail="Username already exists")
    hashed = hash_password(req.password)
    user = storage.create_user(req.username, hashed)
    return {"id": user["id"], "username": user["username"]}


@router.post("/login", response_model=TokenResponse)
def login(
    req: LoginRequest,
    storage: DataStorageInterface = Depends(get_data_storage),
):
    user = storage.get_user(req.username)
    if user is None or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"sub": user["id"], "username": user["username"]})
    return TokenResponse(access_token=token)
