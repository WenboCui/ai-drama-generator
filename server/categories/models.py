"""Pydantic request models for category endpoints."""

from pydantic import BaseModel


class CreateCategoryRequest(BaseModel):
    name: str
    description: str = ""


class UpdateCategoryRequest(BaseModel):
    name: str | None = None
    description: str | None = None
