"""
MiniMax API client (Mock implementation).
"""
import re
from typing import Any

from src.config import load_config, is_mock_mode

# Standard negative prompt for image generation
NEGATIVE_PROMPT = "low quality, blurry, distorted, watermark, text, logo, deformed, bad anatomy, extra fingers, mutated hands, poorly drawn face"

# Style presets
STYLE_PRESETS = [
    "anime style, high quality, cinematic lighting, detailed anime art",
    "cinematic anime, film grain, dramatic lighting, 4K high detail",
    "anime illustration, soft colors, atmospheric lighting, professional anime",
]


def print_mock_warning() -> None:
    """Print a clear mock mode warning."""
    print("\n" + "=" * 50)
    print("⚠️  MOCK MODE - using placeholder data")
    print("=" * 50)
    print("MiniMax API is not configured. To enable real API:")
    print("  1. Copy config.json.example to config.json")
    print("  2. Add your MiniMax API key to config.json")
    print("  3. Remove 'MOCK' placeholder values")
    print("=" * 50 + "\n")


def analyze_script(script: str, characters: list[dict]) -> dict[str, Any]:
    """
    Analyze a script and extract storyboard information.

    In MOCK mode, returns placeholder storyboard data.
    In real mode, calls MiniMax API.
    """
    config = load_config()

    if is_mock_mode(config):
        print_mock_warning()
        return _generate_mock_storyboard(script, characters)

    # Real API implementation would go here
    raise NotImplementedError("Real MiniMax API integration not yet implemented")


# Narrative arc templates for realistic scene splitting
SCENE_TEMPLATES = [
    # Opening
    {"arc": "opening", "description": "Establish protagonist's ordinary world", "style_hints": ["daily life", "urban setting", "quiet morning"]},
    {"arc": "inciting_incident", "description": "Mysterious event disrupts normal life", "style_hints": ["dramatic lighting", "suspenseful", "mysterious atmosphere"]},
    # Rising action
    {"arc": "discovery", "description": "Protagonist discovers extraordinary abilities", "style_hints": ["surreal lighting", "energy effects", "transformation"]},
    {"arc": "first_use", "description": "First test of new powers", "style_hints": ["dynamic action", "power effects", "cinematic"]},
    {"arc": "conflict_emerges", "description": "Antagonist or threat becomes apparent", "style_hints": ["dark atmosphere", "tension", "dramatic"]},
    {"arc": "rising_tension", "description": "Stakes escalate, protagonist faces setbacks", "style_hints": ["high contrast", "dramatic shadows", "intense mood"]},
    # Climax
    {"arc": "confrontation", "description": "Direct confrontation with antagonist", "style_hints": ["explosive action", "maximum intensity", "epic scale"]},
    # Falling action & resolution
    {"arc": "victory_or_defeat", "description": "Turning point in the battle", "style_hints": ["heroic lighting", "triumphant mood", "emotional"]},
    {"arc": "resolution", "description": "World is saved, aftermath and new beginning", "style_hints": ["peaceful", "warm lighting", "hopeful mood"]},
]

# English translations of common Chinese scene keywords
SETTING_KEYWORDS = {
    "city": ["城", "都市", "白领", "办公室", "公司", "职场"],
    "supernatural": ["传承", "上古", "神秘", "能力", "透视", "时间"],
    "action": ["敌人", "步步紧逼", "战斗", "攻击", "危机"],
    "ancient": ["上古", "皇宫", " palace", " castle", "temple"],
}

MOOD_KEYWORDS = {
    "mysterious": ["神秘", "传承", "上古"],
    "tense": ["步步紧逼", "危机", "敌人", "紧逼"],
    "triumphant": ["所向披靡", "揭露", "拯救", "胜利"],
    "dark": ["暗中", "操控", "黑暗"],
}


def _detect_narrative_arcs(script: str) -> list[str]:
    """Detect narrative arc types present in the script."""
    script_lower = script.lower()
    arcs = []
    
    for arc_name, keywords in SETTING_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in script_lower:
                arcs.append(arc_name)
                break
    
    return arcs if arcs else ["city", "supernatural", "action"]


def _determine_scene_count(script: str) -> int:
    """Determine appropriate number of scenes based on script length."""
    # Remove punctuation and count Chinese characters + words
    char_count = len(script.replace(" ", "").replace("\n", ""))
    
    if char_count < 50:
        return 4
    elif char_count < 150:
        return 5
    elif char_count < 300:
        return 6
    elif char_count < 500:
        return 7
    else:
        return min(8, len(SCENE_TEMPLATES))


def _translate_scene_concept(concept: str, script: str) -> str:
    """Translate a Chinese script concept into English scene description."""
    concept_lower = concept.lower()
    script_lower = script.lower()
    
    translations = {
        "白领": "white-collar worker",
        "李明": "Li Ming",
        "意外": "by accident",
        "得到": "discovers",
        "传承": "ancient inheritance",
        "透视": "X-ray vision",
        "操控时间": "time manipulation",
        "能力": "extraordinary abilities",
        "职场": "corporate world",
        "所向披靡": "unstoppable",
        "神秘组织": "a secret organization",
        "暗中操控": "secretly controlling",
        "世界": "the world",
        "敌人": "the enemy",
        "步步紧逼": "closing in relentlessly",
        "快速成长": "rapid growth",
        "揭露": "uncover the truth",
        "真相": "the hidden truth",
        "拯救": "save",
        "世界": "the world",
    }
    
    # Build English description
    parts = []
    for cn, en in translations.items():
        if cn in script_lower:
            parts.append(en)
    
    if not parts:
        return f"dramatic scene featuring intense narrative moment"
    
    return ", ".join(parts[:5])


def _generate_mock_storyboard(script: str, characters: list[dict]) -> dict[str, Any]:
    """Generate a realistic mock storyboard that simulates AI scene analysis."""
    # Determine scene count based on script length
    num_scenes = _determine_scene_count(script)
    character_names = [c["name"] for c in characters] if characters else ["protagonist"]
    primary_char = character_names[0] if character_names else "protagonist"
    arc_types = _detect_narrative_arcs(script)
    
    # Translate the overall script concept for use in prompts
    script_translation = _translate_scene_concept(script[:50], script)
    
    storyboard = []
    for i in range(num_scenes):
        scene_num = i + 1
        template = SCENE_TEMPLATES[i]
        arc = template["arc"]
        style = STYLE_PRESETS[i % len(STYLE_PRESETS)]
        
        # Determine which characters appear
        if i == 0:
            chars_in_shot = [primary_char]
        elif i == num_scenes - 1:
            chars_in_shot = character_names
        elif len(character_names) > 1:
            chars_in_shot = [character_names[i % len(character_names)], character_names[(i + 1) % len(character_names)]]
        else:
            chars_in_shot = [primary_char]
        
        # Build mood
        mood = _guess_mood(arc, script)
        
        # Build setting
        setting = _guess_setting(arc, script)
        
        # Build English shot_description
        shot_desc = _build_shot_description(scene_num, num_scenes, arc, primary_char)
        
        # Build English image_prompt ( Imagen-compatible)
        image_prompt = _build_image_prompt_en(
            primary_char=primary_char,
            scene_num=scene_num,
            arc=arc,
            setting=setting,
            style=style,
            chars_in_shot=chars_in_shot,
            script_translation=script_translation,
        )
        
        # Build video prompt hint (English, for Veo)
        video_hint = _build_video_prompt_hint(arc, scene_num, num_scenes, chars_in_shot)
        
        scene = {
            "scene_number": scene_num,
            "shot_description": shot_desc,
            "characters_in_shot": chars_in_shot,
            "setting": setting,
            "mood": mood,
            "style": style,
            "image_prompt": image_prompt,
            "negative_prompt": NEGATIVE_PROMPT,
            "video_prompt_hint": video_hint,
        }
        storyboard.append(scene)
    
    return {"storyboard": storyboard}


def _build_shot_description(scene_num: int, total: int, arc: str, primary_char: str) -> str:
    """Build English shot description."""
    arc_descriptions = {
        "opening": f"Scene {scene_num}/{total}: Establishing shot of the protagonist in their daily life before destiny changes everything.",
        "inciting_incident": f"Scene {scene_num}/{total}: A mysterious event occurs that will change {primary_char}'s life forever.",
        "discovery": f"Scene {scene_num}/{total}: {primary_char} discovers they possess extraordinary abilities beyond normal human understanding.",
        "first_use": f"Scene {scene_num}/{total}: First dramatic use of newfound powers in a tense situation.",
        "conflict_emerges": f"Scene {scene_num}/{total}: A shadowy antagonist reveals themselves, raising the stakes.",
        "rising_tension": f"Scene {scene_num}/{total}: The enemy closes in as {primary_char} races against time to prepare.",
        "confrontation": f"Scene {scene_num}/{total}: The ultimate confrontation between {primary_char} and the forces of darkness begins.",
        "victory_or_defeat": f"Scene {scene_num}/{total}: A turning point battle where the outcome hangs in the balance.",
        "resolution": f"Scene {scene_num}/{total}: The crisis is resolved as {primary_char} saves the world and embraces a new destiny.",
    }
    return arc_descriptions.get(arc, f"Scene {scene_num}/{total}: {arc.replace('_', ' ')}")


def _build_image_prompt_en(
    primary_char: str,
    scene_num: int,
    arc: str,
    setting: str,
    style: str,
    chars_in_shot: list[str],
    script_translation: str,
) -> str:
    """Build English image prompt for Imagen."""
    arc_prompts = {
        "opening": f"{primary_char} as a normal person in an urban setting, modern office environment, cinematic natural lighting",
        "inciting_incident": f"{primary_char} discovering a mysterious ancient artifact glowing with ethereal light, dramatic lighting, supernatural atmosphere",
        "discovery": f"{primary_char} surrounded by mystical energy with glowing eyes showing X-ray vision ability, dynamic pose, epic composition",
        "first_use": f"{primary_char} using time manipulation powers, frozen clock elements around them, surreal golden light, cinematic action scene",
        "conflict_emerges": f"shadowy villain figure emerging from darkness, {primary_char} standing defiant, ominous atmosphere, dramatic contrast lighting",
        "rising_tension": f"{primary_char} in intense action pose against multiple enemies, dynamic motion lines, dark cityscape background, cinematic battle scene",
        "confrontation": f"epic final battle scene, {primary_char} vs the secret organization leader, explosive energy effects, dramatic sunset lighting",
        "victory_or_defeat": f"{primary_char} triumphant after victory, dramatic heroic lighting, warm golden hour glow, emotional moment",
        "resolution": f"{primary_char} overlooking a peaceful city at dawn, hopeful atmosphere, soft warm lighting, new beginning mood",
    }
    
    base = arc_prompts.get(arc, f"{primary_char} in a dramatic scene, {setting}")
    return f"{base}, {style}, 4K, masterpiece, best quality"


def _build_video_prompt_hint(arc: str, scene_num: int, total: int, chars: list[str]) -> str:
    """Build English video prompt hint for Veo."""
    char_str = ", ".join(chars)
    arc_hints = {
        "opening": f"Slow tracking shot, {char_str} in daily life, natural movement, cinematic atmosphere",
        "inciting_incident": f"Dramatic zoom, mysterious light effect, tension building, cinematic suspense",
        "discovery": f"Heroic reveal moment, energy particles swirling, dynamic camera movement, epic",
        "first_use": f"Action sequence, power effect animation, dynamic camera orbit, intense energy",
        "conflict_emerges": f"Dark atmosphere, ominous shadows, tension rising, slow push-in, suspenseful",
        "rising_tension": f"Fast-paced action, dynamic editing, intense music beat, camera shake, thrilling",
        "confrontation": f"Epic battle, explosive effects, multiple angles, slow-motion key moments, cinematic",
        "victory_or_defeat": f"Dramatic turning point, emotional performance, dynamic lighting shift, pivotal moment",
        "resolution": f"Slow fade to wide shot, peaceful atmosphere, warm colors, emotional closure, cinematic",
    }
    return arc_hints.get(arc, f"cinematic scene {scene_num}/{total}, smooth camera movement, dramatic")


def _guess_setting(arc: str, script: str) -> str:
    """Guess the setting based on arc type and script content."""
    script_lower = script.lower()
    
    # Arc-based defaults (primary)
    arc_settings = {
        "opening": "modern urban city, glass skyscrapers, morning sunlight",
        "inciting_incident": "mysterious ancient temple, hidden underground chamber, ethereal mist",
        "discovery": "modern office at night, supernatural energy filling the room, dramatic shadows",
        "first_use": "urban rooftop at night, city lights below, wind blowing, cinematic",
        "conflict_emerges": "dark shadowy headquarters, ominous atmosphere, dim red lighting",
        "rising_tension": "abandoned building, broken windows, dust particles in moonlight",
        "confrontation": "ancient ruins transformed into battleground, dramatic sky, epic scale",
        "victory_or_defeat": "mountain peak at golden hour, dramatic clouds, heroic backdrop",
        "resolution": "peaceful cityscape at dawn, soft morning light, hopeful atmosphere",
    }
    
    base = arc_settings.get(arc, "cinematic location, dramatic lighting, anime style")
    
    # Only override with script keywords if the arc is generic
    generic_arcs = {"confrontation", "rising_tension", "victory_or_defeat"}
    if arc in generic_arcs:
        if any(kw in script_lower for kw in ["城", "都市", "白领", "职场"]):
            return "busy corporate skyscraper lobby, dramatic interior lighting, tense atmosphere"
        if any(kw in script_lower for kw in ["上古", "传承", "神秘"]):
            return "ancient temple interior, mystical runes glowing, ethereal atmosphere"
        if any(kw in script_lower for kw in ["海", "山", "自然"]):
            return "dramatic natural landscape, epic scale, cinematic"
    
    return base


def _guess_mood(arc: str, script: str) -> str:
    """Guess the mood based on arc type and script content."""
    script_lower = script.lower()
    
    arc_moods = {
        "opening": "calm, contemplative, daily life atmosphere",
        "inciting_incident": "mysterious, suspenseful, dramatic tension",
        "discovery": "wonder, awe, supernatural wonder",
        "first_use": "excitement, dynamic, powerful energy",
        "conflict_emerges": "dark, threatening, ominous",
        "rising_tension": "intense, urgent, high stakes",
        "confrontation": "epic, explosive, maximum intensity",
        "victory_or_defeat": "dramatic, emotional, pivotal",
        "resolution": "peaceful, hopeful, emotional closure",
    }
    
    # Use arc-based mood as primary
    mood = arc_moods.get(arc, "dramatic, cinematic, intense")
    
    # Only override for specific high-stakes arcs if script has clear tone indicators
    if arc in {"rising_tension", "confrontation"}:
        if any(kw in script_lower for kw in ["步步紧逼", "敌人"]):
            mood = "dark, suspenseful, life-threatening tension"
        elif any(kw in script_lower for kw in ["拯救", "胜利"]):
            mood = "triumphant, heroic, inspiring"
    
    return mood
