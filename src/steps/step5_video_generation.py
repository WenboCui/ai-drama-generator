"""
Step 5: Video Generation (Veo 3.1 Lite).
Reads storyboard from project.json and generates video clips for each scene
using video_prompt (from step4) + scene image as first frame.
"""
import os
from datetime import datetime, timezone
from typing import Any

from src.output import project_json as pj


def run_step5(
    project_name: str,
    scene_number: int | None = None,
    regenerate: bool = False,
) -> dict[str, Any]:
    """
    Execute Step 5: Generate video clips for all storyboard scenes.

    Args:
        project_name: Name of the project
        scene_number: If set, only regenerate this specific scene (1-based)
        regenerate: If True, regenerate all videos even if they exist

    Returns:
        Updated project data dict
    """
    # Load project
    project = pj.load_project(project_name)
    if not project:
        print(f"❌ Project '{project_name}' not found. Run step1 first.")
        return {"error": "Project not found"}

    # Check Step 4 completion
    status = project.get("metadata", {}).get("status", "")
    allowed = (
        "step1_completed", "step2_completed", "step3_completed",
        "step4_completed", "step5_completed", "step4_in_progress"
    )
    if status not in allowed:
        print(f"❌ Step 4 not completed for project '{project_name}'. Run step4 first.")
        return {"error": "Step 4 not completed"}

    storyboard = project.get("storyboard", [])
    if not storyboard:
        print(f"❌ No storyboard scenes found in project '{project_name}'.")
        return {"error": "No storyboard scenes"}

    # Determine which scenes to process
    if scene_number is not None:
        scenes_to_process = [s for s in storyboard if s.get("scene_number") == scene_number]
        if not scenes_to_process:
            print(f"❌ Scene {scene_number} not found in storyboard.")
            return {"error": f"Scene {scene_number} not found"}
        print(f"\n🎬 Generating video for scene {scene_number}...")
    elif regenerate:
        scenes_to_process = storyboard
        print(f"\n🎬 Regenerating all {len(storyboard)} scene videos...")
    else:
        # Filter out already completed scenes (resume support)
        scenes_to_process = [
            s for s in storyboard
            if s.get("video_status") != "completed"
        ]
        skipped = len(storyboard) - len(scenes_to_process)
        if skipped > 0:
            print(f"\nℹ️  Skipping {skipped} already-completed scene(s). Use --regenerate to redo all.")
        print(f"\n🎬 Generating videos for {len(scenes_to_process)} scene(s)...")

    # Ensure videos directory exists
    project_dir = pj.get_project_dir(project_name)
    videos_dir = project_dir / "videos"
    videos_dir.mkdir(parents=True, exist_ok=True)

    # Mock mode notice
    print("\n" + "=" * 60)
    print("⚠️  MOCK MODE - Generating placeholder videos with FFmpeg/PIL")
    print("    Videos are mock color-gradient clips with scene overlays.")
    print("    To use real Veo 3.1 Lite API:")
    print("    1. Get a Google AI API key with Veo access")
    print("    2. Set veo.api_key in config.json")
    print("    3. Videos will be generated via Veo API")
    print("=" * 60 + "\n")

    # Process each scene
    success_count = 0
    failed_count = 0

    for scene in scenes_to_process:
        scene_num = scene.get("scene_number", 0)
        video_prompt_data = scene.get("video_prompt", {})

        if not video_prompt_data:
            print(f"  ⚠️  Scene {scene_num}: No video_prompt found, skipping")
            failed_count += 1
            scene["video_status"] = "failed"
            scene["video_error"] = "No video_prompt from step4"
            continue

        prompt = video_prompt_data.get("prompt", "")
        aspect_ratio = video_prompt_data.get("aspect_ratio", "9:16")
        duration = video_prompt_data.get("duration_seconds", 5)
        camera_movement = video_prompt_data.get("camera_movement", "")

        # Get first frame image path (from step2)
        scene_img_relative = scene.get("image_path", "")
        scene_img_path = None
        if scene_img_relative:
            scene_img_path = str(project_dir / scene_img_relative)

        # Output video path
        video_filename = f"scene_{scene_num}.mp4"
        video_path = str(project_dir / "videos" / video_filename)

        print(f"  🎥 Scene {scene_num} [{aspect_ratio}, {duration}s]")
        print(f"     Camera: {camera_movement}")
        print(f"     Prompt: {prompt[:60]}{'...' if len(prompt) > 60 else ''}")

        # Generate video
        from src.models.veo import generate_video

        result = generate_video(
            prompt=prompt,
            first_frame_path=scene_img_path if os.path.exists(scene_img_path) else None,
            aspect_ratio=aspect_ratio,
            duration_seconds=duration,
            project_name=project_name,
            scene_number=scene_num,
            output_path=video_path,
            camera_movement=camera_movement,
        )

        if result["success"]:
            relative_video_path = f"videos/{video_filename}"
            scene["video_path"] = relative_video_path
            scene["video_status"] = "completed"
            scene["video_prompt_used"] = prompt
            scene["video_mock"] = result.get("mock", True)
            print(f"     ✅ Video saved: {relative_video_path}")
            success_count += 1
        else:
            scene["video_path"] = None
            scene["video_status"] = "failed"
            scene["video_error"] = result.get("error", "Unknown error")
            scene["video_prompt_used"] = prompt
            print(f"     ❌ Failed: {result.get('error', 'Unknown error')}")
            failed_count += 1

    # Check if all scenes have completed videos
    all_completed = all(
        s.get("video_status") == "completed"
        for s in project.get("storyboard", [])
    )

    # Update project status
    if all_completed:
        project["metadata"]["status"] = "step5_completed"
        project["metadata"]["step5_completed_at"] = datetime.now(timezone.utc).isoformat()
    elif success_count > 0:
        project["metadata"]["status"] = "step5_in_progress"

    # Save project
    pj.save_project(project_name, project)

    # Summary
    print(f"\n{'='*60}")
    if all_completed:
        print(f"✅ Step 5 completed!")
    else:
        print(f"⚠️  Step 5 partial ({success_count} ok, {failed_count} failed)")
    print(f"   Videos: {success_count}/{len(storyboard)} generated")
    print(f"   Status: {project['metadata']['status']}")
    print(f"{'='*60}")

    return project
