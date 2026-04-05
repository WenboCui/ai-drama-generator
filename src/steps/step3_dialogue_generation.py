"""
Step 3: Dialogue Generation.
Reads storyboard from project.json and generates character dialogue lines for each scene.
"""
import sys
import random
from datetime import datetime, timezone
from typing import Any

from src.output import project_json


# Mock dialogue templates per mood
MOOD_DIALOGUE_TEMPLATES = {
    "mysterious": [
        "这...这一切都太不可思议了。",
        "你确定这是真的吗？",
        "我怎么感觉有人在暗中操控一切...",
        "等等，让我理清一下思路。",
        "这不可能是巧合。",
    ],
    "tense": [
        "快走！他们追上来了！",
        "我们没有时间了！",
        "别慌，保持冷静！",
        "这地方不能久留！",
        "先找个地方躲一躲！",
    ],
    "triumphant": [
        "太好了！我们成功了！",
        "这就是力量的感觉吗？",
        "终于...我等这一刻太久了！",
        "看谁还敢小看我们！",
        "这就是真正的实力！",
    ],
    "dark": [
        "你不会得逞的...",
        "总有一天真相会大白。",
        "别高兴得太早。",
        "事情没有那么简单。",
        "你只是还没发现而已。",
    ],
    "dramatic": [
        "不...这不可能！",
        "你到底是谁？！",
        "为什么...为什么要这样对我？",
        "我绝不会让你得逞！",
        "是时候做个了断了！",
    ],
    "emotional": [
        "谢谢你...真的谢谢你。",
        "我终于明白了。",
        "对不起，是我错怪你了。",
        "我会记住这一切的。",
        "你是我最好的朋友。",
    ],
    "lighthearted": [
        "哈哈，太好玩了！",
        "这也太搞笑了吧！",
        "等等，我发现了什么！",
        "这感觉太棒了！",
        "我们一定能行的！",
    ],
    "heroic": [
        "为了守护重要的人，我愿意付出一切！",
        "这一战，我们绝不会输！",
        "相信我，我们一定能赢！",
        "就算再强大的敌人，也休想伤害他们！",
        "这就是我选择的道路！",
    ],
}


def _get_mood_for_scene(scene: dict) -> str:
    """Get the mood for a scene, defaulting to dramatic."""
    return scene.get("mood", "dramatic")


def _generate_mock_dialogue(scene: dict, characters: list[dict]) -> dict[str, Any]:
    """
    Generate mock dialogue for a scene based on mood and characters.
    
    Returns dialogue dict with lines array.
    """
    mood = _get_mood_for_scene(scene)
    characters_in_shot = scene.get("characters_in_shot", [])
    
    # Get available characters
    available_chars = characters or []
    if not available_chars:
        # Fallback if no characters defined
        available_chars = [{"name": " narration"}]
    
    # Pick 1-3 characters to speak (use narration if too few)
    speaking_chars = []
    if len(available_chars) == 1:
        speaking_chars = [available_chars[0]["name"]]
    elif len(available_chars) >= 2:
        # Pick 1-2 random characters for dialogue
        num_speakers = min(random.randint(1, 2), len(available_chars))
        speaking_chars = random.sample(
            [c["name"] for c in available_chars],
            k=num_speakers
        )
    
    # Get mood-appropriate templates
    templates = MOOD_DIALOGUE_TEMPLATES.get(mood, MOOD_DIALOGUE_TEMPLATES["dramatic"])
    
    lines = []
    for char_name in speaking_chars:
        # Pick a random line (or slightly customized version)
        base_line = random.choice(templates)
        
        # Add character name prefix occasionally
        if random.random() > 0.7:
            prefixes = ["", "", f"（对{char_name}）", "（低声）", "（大声）"]
            prefix = random.choice(prefixes)
            text = f"{prefix}{base_line}"
        else:
            text = base_line
        
        lines.append({
            "character": char_name,
            "text": text,
        })
    
    # Add narration if few speakers
    if len(speaking_chars) <= 1 and random.random() > 0.5:
        narration_templates = [
            "镜头缓缓推进，气氛愈发紧张。",
            "画面切换，时间仿佛凝固。",
            "远处传来隐约的雷鸣声。",
            "夜幕降临，一切都笼罩在阴影之中。",
            "角色的表情在光影中若隐若现。",
        ]
        lines.append({
            "character": "_narration",
            "text": random.choice(narration_templates),
        })
    
    return {
        "lines": lines,
    }


def run_step3(
    project_name: str,
    scene_number: int | None = None,
    regenerate: bool = False,
) -> dict[str, Any]:
    """
    Execute Step 3: Generate dialogue for all storyboard scenes.
    
    Args:
        project_name: Name of the project
        scene_number: If set, only regenerate this specific scene (1-based)
        regenerate: If True, regenerate all dialogue even if they exist
    
    Returns:
        Updated project data dict
    """
    # Load project
    project = project_json.load_project(project_name)
    if not project:
        print(f"❌ Project '{project_name}' not found. Run step1 first.")
        return {"error": "Project not found"}
    
    # Check Step 1 completion (allow from step1 or step2)
    status = project.get("metadata", {}).get("status", "")
    if status not in ("step1_completed", "step2_completed", "step3_completed"):
        print(f"❌ Step 1 not completed for project '{project_name}'. Run step1 first.")
        return {"error": "Step 1 not completed"}
    
    storyboard = project.get("storyboard", [])
    if not storyboard:
        print(f"❌ No storyboard scenes found in project '{project_name}'.")
        return {"error": "No storyboard scenes"}
    
    characters = project.get("characters", [])
    
    # Determine which scenes to process
    if scene_number is not None:
        scenes_to_process = [s for s in storyboard if s.get("scene_number") == scene_number]
        if not scenes_to_process:
            print(f"❌ Scene {scene_number} not found in storyboard.")
            return {"error": f"Scene {scene_number} not found"}
        print(f"\n🎬 Regenerating dialogue for scene {scene_number}...")
    elif regenerate:
        scenes_to_process = storyboard
        print(f"\n🎬 Regenerating all {len(storyboard)} scenes' dialogue...")
    else:
        # Filter out already completed scenes (resume support)
        scenes_to_process = [
            s for s in storyboard
            if "dialogue" not in s or not s.get("dialogue")
        ]
        skipped = len(storyboard) - len(scenes_to_process)
        if skipped > 0:
            print(f"\nℹ️  Skipping {skipped} already-completed scene(s). Use --regenerate to redo all.")
        print(f"\n🎬 Generating dialogue for {len(scenes_to_process)} scene(s)...")
    
    # Show mock mode notice
    print("\n" + "=" * 60)
    print("⚠️  MOCK MODE - Generating placeholder dialogue")
    print("    Dialogue is auto-generated based on scene mood.")
    print("    To use real MiniMax M2 API for dialogue:")
    print("    1. Set minimax.api_key in config.json")
    print("    2. Implement real API call in step3_dialogue_generation.py")
    print("=" * 60 + "\n")
    
    # Process each scene
    success_count = 0
    
    for scene in scenes_to_process:
        scene_num = scene.get("scene_number", 0)
        scene_desc = scene.get("shot_description", "Unknown scene")
        mood = scene.get("mood", "dramatic")
        chars_in_shot = scene.get("characters_in_shot", [])
        
        print(f"  🎭 Scene {scene_num}: {mood} mood, chars: {chars_in_shot or 'none'}")
        print(f"     → {scene_desc[:50]}{'...' if len(scene_desc) > 50 else ''}")
        
        # Generate dialogue
        dialogue = _generate_mock_dialogue(scene, characters)
        num_lines = len(dialogue.get("lines", []))
        print(f"     ✅ {num_lines} line(s) generated")
        
        # Update scene in project
        _update_scene_dialogue(project, scene_num, dialogue)
        success_count += 1
    
    # Check if all scenes have dialogue
    all_have_dialogue = all(
        "dialogue" in s and s.get("dialogue")
        for s in project.get("storyboard", [])
    )
    
    # Update project status
    if all_have_dialogue:
        project["metadata"]["status"] = "step3_completed"
        project["metadata"]["step3_completed_at"] = datetime.now(timezone.utc).isoformat()
    elif success_count > 0:
        project["metadata"]["status"] = "step3_in_progress"
    
    # Save project
    project_json.save_project(project_name, project)
    
    # Summary
    print(f"\n{'='*60}")
    print(f"✅ Step 3 {'completed' if all_have_dialogue else 'partial'}")
    print(f"   Processed: {success_count}/{len(storyboard)} scenes")
    print(f"   Status: {project['metadata']['status']}")
    print(f"{'='*60}")
    
    return project


def _update_scene_dialogue(
    project: dict[str, Any],
    scene_number: int,
    dialogue: dict[str, Any],
) -> None:
    """Update a specific scene's dialogue in the project data."""
    for scene in project.get("storyboard", []):
        if scene.get("scene_number") == scene_number:
            scene["dialogue"] = dialogue
            break
