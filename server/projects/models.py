"""Pydantic request models for project, character, and scene endpoints."""

from pydantic import BaseModel


class CreateProjectRequest(BaseModel):
    name: str
    script: str
    category_id: str = ""


class CreateCharacterRequest(BaseModel):
    name: str
    description: str = ""


class UpdateCharacterRequest(BaseModel):
    name: str | None = None
    description: str | None = None


class UpdateProjectRequest(BaseModel):
    name: str | None = None
    original_script: str | None = None


class UpdateSceneRequest(BaseModel):
    step1: dict | None = None
    step2: dict | None = None
    step3: dict | None = None
    step4: dict | None = None
    step5: dict | None = None
