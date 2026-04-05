"""
Step 4: Video Prompt Generation (Veo 3.1 Lite format).
Reads storyboard from project.json and generates Veo-compatible video prompts
for each scene based on image_prompt, dialogue, and shot_description.
"""
import random
from datetime import datetime, timezone
from typing import Any

from src.output import project_json


# Camera movement options matched to mood
CAMERA_MOVEMENTS = {
    "mysterious": [
        "slow eerie drift forward",
        "slow pan left to right",
        "subtle handheld shake",
        "slow push-in toward subject",
        "gentle orbital rotation around character",
    ],
    "tense": [
        "fast tracking shot",
        "rapid dolly in",
        "shaky handheld",
        "quick zoom in",
        "cut to tighter frame",
    ],
    "triumphant": [
        "slow zoom out revealing scale",
        "heroic tracking shot forward",
        "smooth crane up",
        "steady push forward with slow motion",
        "expansive pullback",
    ],
    "dark": [
        "slow ominous dolly in",
        "creeping camera advance",
        "low-angle slow push",
        "shadows deepening as camera moves",
        "slow drift into darkness",
    ],
    "dramatic": [
        "dramatic zoom in",
        "slow-motion dramatic reveal",
        "sweeping camera movement",
        "rack focus shift",
        "cinematic tracking shot",
    ],
    "emotional": [
        "gentle slow push",
        "soft tracking alongside character",
        "breathing camera movement",
        "subtle zoom out for emotional weight",
        "tender slow-motion close-up",
    ],
    "lighthearted": [
        "bouncy tracking shot",
        "playful orbit around subject",
        "lively pan and tilt",
        "light dolly with upbeat motion",
        "joyful handheld",
    ],
    "heroic": [
        "heroic tracking shot forward",
        "slow-motion epic reveal",
        "steady crane up and forward",
        "powerful dolly push",
        "wide establishing then push in",
    ],
}

# Duration range by mood (seconds)
DURATION_BY_MOOD = {
    "mysterious": (6, 8),
    "tense": (4, 6),
    "triumphant": (6, 8),
    "dark": (6, 8),
    "dramatic": (5, 7),
    "emotional": (6, 8),
    "lighthearted": (4, 6),
    "heroic": (6, 8),
}


def _get_mood_for_scene(scene: dict) -> str:
    """Get the mood for a scene, defaulting to dramatic."""
    mood_field = scene.get("mood", "dramatic")
    # mood might be "calm, contemplative" or just "dramatic"
    # try to match against known moods
    mood_lower = mood_field.lower()
    for known in CAMERA_MOVEMENTS.keys():
        if known in mood_lower:
            return known
    return "dramatic"


def _get_camera_movement(mood: str) -> str:
    """Get a camera movement suggestion for the given mood."""
    options = CAMERA_MOVEMENTS.get(mood, CAMERA_MOVEMENTS["dramatic"])
    return random.choice(options)


def _get_duration(mood: str) -> int:
    """Get a duration in seconds for the given mood."""
    lo, hi = DURATION_BY_MOOD.get(mood, (5, 7))
    return random.randint(lo, hi)


def _build_veo_prompt(scene: dict, mood: str) -> str:
    """
    Build a Veo 3.1 Lite video prompt from scene data.
    
    Combines: image_prompt (subject/setting) + shot_description + dialogue
    into an English prompt suitable for Veo.
    """
    image_prompt = scene.get("image_prompt", "")
    shot_desc = scene.get("shot_description", "")
    dialogue_lines = scene.get("dialogue", {}).get("lines", [])
    characters_in_shot = scene.get("characters_in_shot", [])
    setting = scene.get("setting", "")
    
    # Extract subject from image_prompt (remove style qualifiers)
    # image_prompt typically ends with style tags like "anime style, ..."
    # Use the first meaningful clause as subject
    subject = image_prompt.split(",")[0] if image_prompt else "a character"
    
    # Camera movement
    camera = _get_camera_movement(mood)
    
    # Build the prompt
    parts = []
    
    # Subject description
    if characters_in_shot:
        chars_str = ", ".join(characters_in_shot)
        parts.append(f"A scene featuring {chars_str}")
    elif subject:
        parts.append(f"Subject: {subject}")
    
    # Setting
    if setting:
        parts.append(f"in {setting}")
    
    # Shot description
    if shot_desc:
        # Remove the "Scene N/M:" prefix if present
        clean_desc = shot_desc
        for prefix in ["Scene %d/%d: " % (scene.get("scene_number", 1), 5), "Scene %d: " % scene.get("scene_number", 1)]:
            clean_desc = clean_desc.replace(prefix, "")
        parts.append(f"-- {clean_desc}")
    
    # Dialogue mood hint
    if dialogue_lines:
        char_lines = [l for l in dialogue_lines if not l.get("character", "").startswith("_")]
        if char_lines:
            # Just hint at the emotional moment
            num_lines = len(char_lines)
            parts.append(f"Characters deliver {num_lines} line(s) of dialogue with emotional weight")
    
    # Camera + duration
    parts.append(f"Camera: {camera}")
    parts.append("Vertical 9:16 aspect ratio, smooth motion, cinematic quality")
    
    prompt = ". ".join(parts)
    
    # Ensure it ends properly
    if not prompt.endswith("."):
        prompt += "."
    
    return prompt


def _generate_video_prompt(scene: dict) -> dict[str, Any]:
    """
    Generate a video_prompt dict for a scene.
    
    Returns dict with: prompt, aspect_ratio, duration_seconds, camera_movement
    """
    mood = _get_mood_for_scene(scene)
    camera_movement = _get_camera_movement(mood)
    duration = _get_duration(mood)
    prompt_text = _build_veo_prompt(scene, mood)
    
    return {
        "prompt": prompt_text,
        "aspect_ratio": "9:16",
        "duration_seconds": duration,
        "camera_movement": camera_movement,
    }


def run_step4(
    project_name: str,
    scene_number: int | None = None,
    regenerate: bool = False,
) -> dict[str, Any]:
    """
    Execute Step 4: Generate Veo video prompts for all storyboard scenes.
    
    Args:
        project_name: Name of the project
        scene_number: If set, only regenerate this specific scene (1-based)
        regenerate: If True, regenerate all video prompts even if they exist
    
    Returns:
        Updated project data dict
    """
    # Load project
    project = project_json.load_project(project_name)
    if not project:
        print(f"❌ Project '{project_name}' not found. Run step1 first.")
        return {"error": "Project not found"}
    
    # Check Step 3 completion (allow from step1/2/3)
    status = project.get("metadata", {}).get("status", "")
    allowed = ("step1_completed", "step2_completed", "step3_completed", "step4_completed")
    if status not in allowed:
        print(f"❌ Step 3 not completed for project '{project_name}'. Run step3 first.")
        return {"error": "Step 3 not completed"}
    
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
        print(f"\n🎬 Generating video prompt for scene {scene_number}...")
    elif regenerate:
        scenes_to_process = storyboard
        print(f"\n🎬 Regenerating all {len(storyboard)} scenes' video prompts...")
    else:
        # Filter out already completed scenes (resume support)
        scenes_to_process = [
            s for s in storyboard
            if "video_prompt" not in s or not s.get("video_prompt")
        ]
        skipped = len(storyboard) - len(scenes_to_process)
        if skipped > 0:
            print(f"\nℹ️  Skipping {skipped} already-completed scene(s). Use --regenerate to redo all.")
        print(f"\n🎬 Generating video prompts for {len(scenes_to_process)} scene(s)...")
    
    # Mock mode notice
    print("\n" + "=" * 60)
    print("⚠️  MOCK MODE - Generating placeholder Veo prompts")
    print("    Video prompts are auto-generated from scene data.")
    print("    To use real AI video generation:")
    print("    1. Integrate with Google Veo 3.1 Lite API")
    print("    2. Set veo.api_key in config.json")
    print("    3. Update step4 to call Veo API for actual video generation")
    print("=" * 60 + "\n")
    
    # Process each scene
    success_count = 0
    
    for scene in scenes_to_process:
        scene_num = scene.get("scene_number", 0)
        mood = _get_mood_for_scene(scene)
        shot_desc = scene.get("shot_description", "Unknown scene")
        
        print(f"  🎥 Scene {scene_num} [{mood}]")
        print(f"     → {shot_desc[:50]}{'...' if len(shot_desc) > 50 else ''}")
        
        # Generate video prompt
        video_prompt = _generate_video_prompt(scene)
        
        print(f"     ✅ {video_prompt['camera_movement']} ({video_prompt['duration_seconds']}s)")
        print(f"     Prompt: {video_prompt['prompt'][:80]}...")
        
        # Update scene in project
        _update_scene_video_prompt(project, scene_num, video_prompt)
        success_count += 1
    
    # Check if all scenes have video_prompt
    all_have_video_prompt = all(
        "video_prompt" in s and s.get("video_prompt")
        for s in project.get("storyboard", [])
    )
    
    # Update project status
    if all_have_video_prompt:
        project["metadata"]["status"] = "step4_completed"
        project["metadata"]["step4_completed_at"] = datetime.now(timezone.utc).isoformat()
    elif success_count > 0:
        project["metadata"]["status"] = "step4_in_progress"
    
    # Save project
    project_json.save_project(project_name, project)
    
    # Summary
    print(f"\n{'='*60}")
    print(f"✅ Step 4 {'completed' if all_have_video_prompt else 'partial'}")
    print(f"   Processed: {success_count}/{len(storyboard)} scenes")
    print(f"   Status: {project['metadata']['status']}")
    print(f"{'='*60}")
    
    return project


def _update_scene_video_prompt(
    project: dict[str, Any],
    scene_number: int,
    video_prompt: dict[str, Any],
) -> None:
    """Update a specific scene's video_prompt in the project data."""
    for scene in project.get("storyboard", []):
        if scene.get("scene_number") == scene_number:
            scene["video_prompt"] = video_prompt
            break
