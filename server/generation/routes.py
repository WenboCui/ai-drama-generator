"""Generation trigger endpoints: storyboard and per-scene step generation."""

from fastapi import APIRouter, Depends, HTTPException

from server.deps import get_current_user, get_data_storage
from server.storage.interfaces import DataStorageInterface
from src.models.minimax import analyze_script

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


# ---------------------------------------------------------------------------
# Step 1 - Generate full storyboard
# ---------------------------------------------------------------------------


@router.post("/{project_id}/generate/step1")
def generate_storyboard(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)

    # Call the analysis pipeline
    result = analyze_script(project["original_script"], project.get("characters", []))
    storyboard = result.get("storyboard", [])

    # Convert flat storyboard items into nested scene format
    scenes = []
    for item in storyboard:
        scene = {
            "scene_number": item["scene_number"],
            "step1": {
                "status": "completed",
                "shot_description": item["shot_description"],
                "characters_in_shot": item["characters_in_shot"],
                "setting": item["setting"],
                "mood": item["mood"],
                "image_prompt": item["image_prompt"],
                "negative_prompt": item["negative_prompt"],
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
