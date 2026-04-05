"""
Step 1: Script to Storyboard conversion.
Converts a script + character references → AI storyboard with image prompts.
"""
from datetime import datetime, timezone
from typing import Any

from src.models import minimax
from src.output import project_json


def parse_characters(characters_arg: str) -> list[dict[str, str]]:
    """
    Parse character input string.
    
    Format: "name1:/path/to/image1,name2:/path/to/image2"
    Returns list of dicts with name and reference_image.
    """
    if not characters_arg:
        return []
    
    characters = []
    pairs = characters_arg.split(",")
    
    for pair in pairs:
        if ":" in pair:
            name, image_path = pair.split(":", 1)
            characters.append({
                "name": name.strip(),
                "reference_image": image_path.strip(),
                "description": f"character {name.strip()}",
                "appearance_prompts": []
            })
    
    return characters


def _build_appearance_prompts(char: dict, storyboard: list[dict]) -> list[str]:
    """
    Build appearance_prompts for a character based on how they appear in scenes.
    Each prompt is a short English description of the character's appearance/action in that scene.
    """
    prompts = []
    for scene in storyboard:
        if char["name"] in scene.get("characters_in_shot", []):
            mood = scene.get("mood", "dramatic")
            setting = scene.get("setting", "cinematic location")
            prompts.append(
                f"{char['name']} ({mood} mood, {setting}), anime style"
            )
    return prompts


def run_step1(
    project_name: str,
    script: str,
    characters_arg: str,
    project_file: str | None = None
) -> dict[str, Any]:
    """
    Execute Step 1: Convert script to storyboard.
    
    Args:
        project_name: Name of the project
        script: The script text
        characters_arg: Character string "name:/path,name:/path"
        project_file: Optional path to existing project file
    
    Returns:
        The updated project data dict
    """
    # Check if step already completed (resume support)
    existing_project = project_json.load_project(project_name)
    if existing_project:
        status = existing_project.get("metadata", {}).get("status")
        if status == "step1_completed":
            print(f"ℹ️  Step 1 already completed for project '{project_name}'. Skipping...")
            return existing_project
    
    print(f"\n🎬 Starting Step 1: Script → Storyboard")
    print(f"   Project: {project_name}")
    print(f"   Script length: {len(script)} chars")
    
    # Parse characters from argument
    characters = parse_characters(characters_arg)
    print(f"   Characters found: {len(characters)}")
    for char in characters:
        print(f"     - {char['name']}: {char['reference_image']}")
    
    # Generate storyboard using MiniMax (or mock)
    print("\n🔄 Generating storyboard...")
    result = minimax.analyze_script(script, characters)
    storyboard = result.get("storyboard", [])
    
    # Build appearance_prompts for each character based on their scenes
    for char in characters:
        char["appearance_prompts"] = _build_appearance_prompts(char, storyboard)
    
    # Build final project data
    if existing_project:
        project_data = existing_project
    else:
        project_data = {
            "project_name": project_name,
            "original_script": script,
            "characters": characters,
            "storyboard": [],
            "metadata": {
                "total_scenes": 0,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "status": ""
            }
        }
    
    # Update project data
    project_data["original_script"] = script
    project_data["characters"] = characters
    project_data["storyboard"] = storyboard
    project_data["metadata"]["total_scenes"] = len(storyboard)
    project_data["metadata"]["status"] = "step1_completed"
    project_data["metadata"]["step1_completed_at"] = datetime.now(timezone.utc).isoformat()
    
    # Save to file
    project_json.save_project(project_name, project_data)
    
    print(f"\n✅ Step 1 completed!")
    print(f"   Total scenes: {len(storyboard)}")
    print(f"   Output: projects/{project_name}/project.json")
    
    return project_data
