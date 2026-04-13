"""Pydantic output schemas for each pipeline step."""
from pydantic import BaseModel


# --- Step 0: Brainstorm → ProjectBrief ---

class CharacterBrief(BaseModel):
    name: str
    type: str
    gender: str
    personality: str
    appearance_notes: str
    voice_direction: str | None = None

class ProjectBrief(BaseModel):
    title: str
    category_id: str
    synopsis: str
    characters: list[CharacterBrief]
    visual_style: str
    mood: str
    target_scene_count: int
    reference_summary: str
    user_notes: str

# --- Step 1: Script → Storyboard ---

class SceneCharacter(BaseModel):
    name: str
    expression: str
    pose: str
    clothing: str | None = None

class StoryboardScene(BaseModel):
    scene_id: int
    description: str
    camera: str
    setting: str
    mood: str
    characters: list[SceneCharacter]
    duration_hint: float
    transition: str | None = None

class Storyboard(BaseModel):
    scenes: list[StoryboardScene]

# --- Step 2: Scene → Image Prompt ---

class ImageComposition(BaseModel):
    camera: str
    angle: str
    focus: str

class ImageCharacterDetail(BaseModel):
    name: str
    head: str
    expression: str
    clothing: str
    pose: str

class ImagePrompt(BaseModel):
    scene_id: int
    prompt: str
    style: str
    composition: ImageComposition
    characters: list[ImageCharacterDetail]
    negative_prompt: str

# --- Step 3: Scene → Dialogue ---

class DialogueLine(BaseModel):
    character: str
    text: str
    emotion: str
    voice_direction: str | None = None

class SceneDialogue(BaseModel):
    scene_id: int
    lines: list[DialogueLine]

# --- Step 4: Scene → Video Prompt ---

class VideoPrompt(BaseModel):
    scene_id: int
    prompt: str
    camera_movement: str
    duration_seconds: float
    aspect_ratio: str = "9:16"
    style_notes: str
