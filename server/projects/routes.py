"""Project CRUD, character CRUD, and scene endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status

from server.deps import get_current_user, get_data_storage, get_file_storage
from server.projects.models import (
    CreateCharacterRequest,
    CreateProjectRequest,
    UpdateCharacterRequest,
    UpdateProjectRequest,
    UpdateSceneRequest,
)
from server.storage.interfaces import DataStorageInterface, FileStorageInterface

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _get_user_project(
    project_id: str,
    user: dict,
    storage: DataStorageInterface,
) -> dict:
    """Return the project if it exists and belongs to the user, else raise 404."""
    project = storage.get_project(project_id)
    if project is None or project["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# ---------------------------------------------------------------------------
# Project CRUD
# ---------------------------------------------------------------------------


@router.get("")
def list_projects(
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return storage.list_projects(user["id"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    req: CreateProjectRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = storage.create_project(user["id"], req.name, req.script)
    project["category_id"] = req.category_id
    storage.save_project(project)
    return project


@router.get("/{project_id}")
def get_project(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return _get_user_project(project_id, user, storage)


@router.patch("/{project_id}")
def update_project(
    project_id: str,
    req: UpdateProjectRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    if req.name is not None:
        project["name"] = req.name
    if req.original_script is not None:
        project["original_script"] = req.original_script
    storage.save_project(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    _get_user_project(project_id, user, storage)
    storage.delete_project(project_id)


# ---------------------------------------------------------------------------
# Character CRUD
# ---------------------------------------------------------------------------


@router.get("/{project_id}/characters")
def list_characters(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    return {"characters": project.get("characters", [])}


@router.post("/{project_id}/characters", status_code=status.HTTP_201_CREATED)
def add_character(
    project_id: str,
    req: CreateCharacterRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    character = {
        "id": str(uuid.uuid4()),
        "name": req.name,
        "description": req.description,
        "reference_images": [],
    }
    project.setdefault("characters", []).append(character)
    storage.save_project(project)
    return character


@router.put("/{project_id}/characters/{char_id}")
def update_character(
    project_id: str,
    char_id: str,
    req: UpdateCharacterRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    for char in project.get("characters", []):
        if char["id"] == char_id:
            if req.name is not None:
                char["name"] = req.name
            if req.description is not None:
                char["description"] = req.description
            storage.save_project(project)
            return char
    raise HTTPException(status_code=404, detail="Character not found")


@router.delete(
    "/{project_id}/characters/{char_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_character(
    project_id: str,
    char_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    original_len = len(project.get("characters", []))
    project["characters"] = [
        c for c in project.get("characters", []) if c["id"] != char_id
    ]
    if len(project["characters"]) == original_len:
        raise HTTPException(status_code=404, detail="Character not found")
    storage.save_project(project)


@router.post(
    "/{project_id}/characters/{char_id}/images",
    status_code=status.HTTP_201_CREATED,
)
async def upload_character_image(
    project_id: str,
    char_id: str,
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    file_storage: FileStorageInterface = Depends(get_file_storage),
):
    project = _get_user_project(project_id, user, storage)
    for char in project.get("characters", []):
        if char["id"] == char_id:
            data = await file.read()
            ext = ""
            if file.filename and "." in file.filename:
                ext = "." + file.filename.rsplit(".", 1)[1].lower()
            else:
                ext = ".png"
            filename = f"{char_id}_{len(char['reference_images'])}{ext}"
            url = file_storage.save_file(project_id, "characters", filename, data)
            char["reference_images"].append(url)
            storage.save_project(project)
            return {"url": url}
    raise HTTPException(status_code=404, detail="Character not found")


# ---------------------------------------------------------------------------
# Scene endpoints
# ---------------------------------------------------------------------------


@router.get("/{project_id}/scenes")
def list_scenes(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    return {"scenes": project.get("scenes", [])}


@router.put("/{project_id}/scenes/{scene_num}")
def update_scene(
    project_id: str,
    scene_num: int,
    req: UpdateSceneRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    for scene in project.get("scenes", []):
        if scene["scene_number"] == scene_num:
            # Merge each step dict if provided
            for step_key in ("step1", "step2", "step3", "step4", "step5"):
                update_data = getattr(req, step_key)
                if update_data is not None:
                    scene.setdefault(step_key, {}).update(update_data)
            storage.save_project(project)
            return scene
    raise HTTPException(status_code=404, detail="Scene not found")
