"""Brainstorm session API endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from server.brainstorm.models import BrainstormReplyRequest, StartBrainstormRequest
from server.brainstorm.service import add_reply, create_session, generate_brief
from server.deps import get_current_user, get_data_storage, get_llm_provider
from server.llm.interface import LLMProviderInterface
from server.storage.interfaces import DataStorageInterface

router = APIRouter(
    prefix="/api/projects/{project_id}/brainstorm",
    tags=["brainstorm"],
)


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


def _get_knowledge_context(
    project: dict,
    storage: DataStorageInterface,
) -> dict:
    """Read the category's knowledge_base.core for a project."""
    category_id = project.get("category_id")
    if not category_id:
        return {}
    category = storage.get_category(category_id)
    if category is None:
        return {}
    return category.get("knowledge_base", {}).get("core", {})


@router.post("/start")
def start_brainstorm(
    project_id: str,
    req: StartBrainstormRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)
    knowledge_context = _get_knowledge_context(project, storage)

    session = create_session(
        project=project,
        reference_text=req.reference_text,
        adaptation_notes=req.adaptation_notes,
        llm=llm,
        knowledge_context=knowledge_context,
    )

    project["brainstorm_session"] = session
    storage.save_project(project)
    return session


@router.post("/reply")
def reply_brainstorm(
    project_id: str,
    req: BrainstormReplyRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)
    session = project.get("brainstorm_session")
    if session is None or session["status"] != "active":
        raise HTTPException(status_code=400, detail="No active brainstorm session")

    session = add_reply(session, req.content, llm)
    project["brainstorm_session"] = session
    storage.save_project(project)
    return session


@router.post("/generate")
def generate_brainstorm(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)
    session = project.get("brainstorm_session")
    if session is None or session["status"] != "active":
        raise HTTPException(status_code=400, detail="No active brainstorm session")

    category_id = project.get("category_id", "")
    session = generate_brief(session, llm, category_id)
    project["brainstorm_session"] = session
    storage.save_project(project)
    return session


@router.get("")
def get_brainstorm(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    session = project.get("brainstorm_session")
    if session is None:
        return {"status": "none", "messages": [], "project_brief": None}
    return session
