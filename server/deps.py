"""Dependency injection for FastAPI routes."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from server.auth.jwt import verify_token
from server.llm.interface import LLMProviderInterface
from server.storage.interfaces import DataStorageInterface, FileStorageInterface

security = HTTPBearer()

_data_storage: DataStorageInterface | None = None
_file_storage: FileStorageInterface | None = None
_llm_provider: LLMProviderInterface | None = None


def init_storage(data: DataStorageInterface, files: FileStorageInterface) -> None:
    """Initialize the global storage instances."""
    global _data_storage, _file_storage
    _data_storage = data
    _file_storage = files


def get_data_storage() -> DataStorageInterface:
    """FastAPI dependency that returns the data storage instance."""
    assert _data_storage is not None
    return _data_storage


def get_file_storage() -> FileStorageInterface:
    """FastAPI dependency that returns the file storage instance."""
    assert _file_storage is not None
    return _file_storage


def init_llm(provider: LLMProviderInterface) -> None:
    """Initialize the global LLM provider instance."""
    global _llm_provider
    _llm_provider = provider


def get_llm_provider() -> LLMProviderInterface:
    """FastAPI dependency that returns the LLM provider instance."""
    assert _llm_provider is not None
    return _llm_provider


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    storage: DataStorageInterface = Depends(get_data_storage),
) -> dict:
    """FastAPI dependency that extracts and validates the current user from JWT."""
    payload = verify_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )
    user = storage.get_user(payload.get("username", ""))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found"
        )
    return user
