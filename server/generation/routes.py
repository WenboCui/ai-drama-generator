"""Generation trigger endpoints: storyboard and per-scene step generation."""

from fastapi import APIRouter, Depends, HTTPException

from server.deps import get_current_user, get_data_storage, get_llm_provider
from server.llm.interface import LLMProviderInterface
from server.llm.schemas import Storyboard
from server.pipeline.context import assemble_context, build_story_bible
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api/projects", tags=["generation"])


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


def _get_knowledge_context(project: dict, storage: DataStorageInterface) -> str:
    """Read the category's knowledge_base.core for a project, return as text."""
    category_id = project.get("category_id")
    if not category_id:
        return ""
    category = storage.get_category(category_id)
    if category is None:
        return ""
    core = category.get("knowledge_base", {}).get("core", {})
    if not core:
        return ""
    # Flatten core dict into readable text
    parts = []
    for key, value in core.items():
        parts.append(f"{key}: {value}")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Step 1 - Generate full storyboard
# ---------------------------------------------------------------------------


@router.post("/{project_id}/generate/step1")
def generate_storyboard(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)

    # Build context for LLM call
    story_bible = build_story_bible(project)
    knowledge_context = _get_knowledge_context(project, storage)
    ctx = assemble_context(
        role="You are a professional storyboard director for short drama videos.",
        story_bible=story_bible,
        knowledge_context=knowledge_context,
        step_input=f"Generate a storyboard from this script:\n\n{project.get('original_script', '')}",
    )

    # Call LLM with structured output
    result: Storyboard = llm.generate(
        system_prompt=ctx["system_prompt"],
        user_prompt=ctx["user_prompt"],
        output_schema=Storyboard,
    )

    # Convert StoryboardScene objects into nested scene format
    scenes = []
    for sb_scene in result.scenes:
        scene = {
            "scene_number": sb_scene.scene_id,
            "step1": {
                "status": "completed",
                "shot_description": sb_scene.description,
                "characters_in_shot": [c.name for c in sb_scene.characters],
                "setting": sb_scene.setting,
                "mood": sb_scene.mood,
                "camera": sb_scene.camera,
                "image_prompt": "",
                "negative_prompt": "",
            },
            "step2": {"status": "not_started"},
            "step3": {"status": "not_started"},
            "step4": {"status": "not_started"},
            "step5": {"status": "not_started"},
        }
        scenes.append(scene)

    project["scenes"] = scenes
    storage.save_project(project)

    return {"scenes": scenes}


# ---------------------------------------------------------------------------
# Per-scene step generation
# ---------------------------------------------------------------------------


@router.post("/{project_id}/scenes/{scene_num}/generate/{step}")
def generate_scene_step(
    project_id: str,
    scene_num: int,
    step: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    if step not in ("step1", "step2", "step3", "step4", "step5"):
        raise HTTPException(status_code=400, detail="Invalid step")

    project = _get_user_project(project_id, user, storage)

    # Find the scene
    scene = None
    for s in project.get("scenes", []):
        if s["scene_number"] == scene_num:
            scene = s
            break
    if scene is None:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Mock generation for each step
    if step == "step1":
        # Re-running step1 is a no-op if already completed
        scene["step1"]["status"] = "completed"

    elif step == "step2":
        scene["step2"] = {
            "status": "completed",
            "image_path": f"/api/files/{project_id}/images/scene_{scene_num}.png",
        }

    elif step == "step3":
        scene["step3"] = {
            "status": "completed",
            "dialogue": [
                {"character": "narrator", "line": "Mock dialogue line 1"},
                {"character": "protagonist", "line": "Mock dialogue line 2"},
            ],
        }

    elif step == "step4":
        scene["step4"] = {
            "status": "completed",
            "video_prompt": f"Cinematic scene {scene_num}, smooth camera movement, dramatic lighting",
            "camera_movement": "slow push-in",
            "duration_seconds": 5,
        }

    elif step == "step5":
        scene["step5"] = {
            "status": "completed",
            "video_path": f"/api/files/{project_id}/videos/scene_{scene_num}.mp4",
        }

    storage.save_project(project)
    return scene
