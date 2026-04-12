"""Category CRUD and knowledge summary endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from server.categories.models import CreateCategoryRequest, UpdateCategoryRequest
from server.deps import get_current_user, get_data_storage
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api/categories", tags=["categories"])


def _get_user_category(
    category_id: str,
    user: dict,
    storage: DataStorageInterface,
) -> dict:
    """Return the category if it exists and belongs to the user, else raise 404."""
    category = storage.get_category(category_id)
    if category is None or category["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.get("")
def list_categories(
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return storage.list_categories(user["id"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_category(
    req: CreateCategoryRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return storage.create_category(user["id"], req.name, req.description)


@router.put("/{category_id}")
def update_category(
    category_id: str,
    req: UpdateCategoryRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    category = _get_user_category(category_id, user, storage)
    if req.name is not None:
        category["name"] = req.name
    if req.description is not None:
        category["description"] = req.description
    storage.save_category(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    _get_user_category(category_id, user, storage)
    storage.delete_category(category_id)


@router.get("/{category_id}/knowledge")
def get_knowledge_summary(
    category_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    category = _get_user_category(category_id, user, storage)
    kb = category.get("knowledge_base", {})
    return {
        "core": kb.get("core", {}),
        "experience_count": len(kb.get("experience", [])),
        "last_review": kb.get("last_review"),
        "projects_since_review": kb.get("projects_since_review", 0),
    }
