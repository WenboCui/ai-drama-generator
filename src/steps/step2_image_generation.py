"""
Step 2: Image Generation.
Reads storyboard from project.json and generates scene images using Google Imagen.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.models import imagen
from src.output import project_json


# Image dimensions: 720x1280 (9:16 portrait)
DEFAULT_WIDTH = 720
DEFAULT_HEIGHT = 1280


def run_step2(
    project_name: str,
    scene_number: int | None = None,
    regenerate: bool = False,
) -> dict[str, Any]:
    """
    Execute Step 2: Generate images for all storyboard scenes.
    
    Args:
        project_name: Name of the project
        scene_number: If set, only regenerate this specific scene (1-based)
        regenerate: If True, regenerate all images even if they exist
    
    Returns:
        Updated project data dict
    """
    # Load project
    project = project_json.load_project(project_name)
    if not project:
        print(f"❌ Project '{project_name}' not found. Run step1 first.")
        return {"error": "Project not found"}
    
    # Check Step 1 completion
    status = project.get("metadata", {}).get("status", "")
    if status not in ("step1_completed", "step2_completed"):
        print(f"❌ Step 1 not completed for project '{project_name}'. Run step1 first.")
        return {"error": "Step 1 not completed"}
    
    storyboard = project.get("storyboard", [])
    if not storyboard:
        print(f"❌ No storyboard scenes found in project '{project_name}'.")
        return {"error": "No storyboard scenes"}
    
    # Ensure scenes directory exists
    scenes_dir = project_json.get_project_dir(project_name) / "scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine which scenes to process
    if scene_number is not None:
        scenes_to_process = [s for s in storyboard if s.get("scene_number") == scene_number]
        if not scenes_to_process:
            print(f"❌ Scene {scene_number} not found in storyboard.")
            return {"error": f"Scene {scene_number} not found"}
        print(f"\n🎨 Regenerating scene {scene_number}...")
    elif regenerate:
        scenes_to_process = storyboard
        print(f"\n🎨 Regenerating all {len(storyboard)} scenes...")
    else:
        # Filter out already completed scenes (resume support)
        scenes_to_process = [
            s for s in storyboard
            if s.get("image_status") != "completed"
        ]
        skipped = len(storyboard) - len(scenes_to_process)
        if skipped > 0:
            print(f"\nℹ️  Skipping {skipped} already-completed scene(s). Use --regenerate to redo all.")
        print(f"\n🎨 Generating images for {len(scenes_to_process)} scene(s)...")
    
    # Print mode notice for mock
    if imagen.is_mock_mode():
        print("=" * 60)
        print("⚠️  MOCK MODE - Using placeholder images (PIL generated)")
        print("    To use real Google Imagen API:")
        print("    1. Set imagen.api_key in config.json (your GCP project ID)")
        print("    2. Install: pip install google-cloud-aiplatform")
        print("    3. Configure Google Application Credentials")
        print("=" * 60 + "\n")
    
    # Process each scene
    success_count = 0
    failed_count = 0
    
    for scene in scenes_to_process:
        scene_num = scene.get("scene_number", 0)
        scene_prompt = scene.get("image_prompt", "")
        negative_prompt = scene.get("negative_prompt", "")
        output_filename = f"scene_{scene_num}.png"
        output_path = scenes_dir / output_filename
        
        print(f"\n  📸 Scene {scene_num}/{len(storyboard)}")
        
        if not scene_prompt:
            print(f"  ⚠️  No image prompt for scene {scene_num}, skipping...")
            _update_scene_status(project, scene_num, image_path=None, status="failed", prompt_used="")
            failed_count += 1
            continue
        
        # Generate image
        result = imagen.generate_image(
            prompt=scene_prompt,
            negative_prompt=negative_prompt,
            width=DEFAULT_WIDTH,
            height=DEFAULT_HEIGHT,
            project_name=project_name,
            scene_number=scene_num,
            output_path=str(output_path),
        )
        
        if result.get("success"):
            relative_path = f"scenes/{output_filename}"
            _update_scene_status(
                project, scene_num,
                image_path=relative_path,
                status="completed",
                prompt_used=scene_prompt
            )
            success_count += 1
            print(f"  ✅ Scene {scene_num} → {relative_path}")
        else:
            _update_scene_status(
                project, scene_num,
                image_path=None,
                status="failed",
                prompt_used=scene_prompt
            )
            failed_count += 1
            print(f"  ❌ Scene {scene_num} failed: {result.get('error', 'Unknown error')}")
    
    # Check if all scenes completed
    all_completed = all(
        s.get("image_status") == "completed"
        for s in project.get("storyboard", [])
    )
    
    # Update project status
    if all_completed:
        project["metadata"]["status"] = "step2_completed"
        project["metadata"]["step2_completed_at"] = datetime.now(timezone.utc).isoformat()
    elif success_count > 0:
        project["metadata"]["status"] = "step2_in_progress"
    
    # Save project
    project_json.save_project(project_name, project)
    
    # Summary
    print(f"\n{'='*60}")
    print(f"✅ Step 2 {'completed' if all_completed else 'partial'}")
    print(f"   Success: {success_count}, Failed: {failed_count}, Total: {len(storyboard)}")
    print(f"   Output: projects/{project_name}/scenes/")
    print(f"{'='*60}")
    
    return project


def _update_scene_status(
    project: dict[str, Any],
    scene_number: int,
    image_path: str | None,
    status: str,
    prompt_used: str,
) -> None:
    """Update a specific scene's image status in the project data."""
    for scene in project.get("storyboard", []):
        if scene.get("scene_number") == scene_number:
            scene["image_path"] = image_path
            scene["image_status"] = status
            scene["image_prompt_used"] = prompt_used
            break
