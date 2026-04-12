"""MiniMax LLM provider with mock mode for development."""
from pydantic import BaseModel

from server.llm.interface import LLMProviderInterface
from server.llm.schemas import (
    CharacterBrief,
    DialogueLine,
    ImageCharacterDetail,
    ImageComposition,
    ImagePrompt,
    ProjectBrief,
    SceneCharacter,
    SceneDialogue,
    Storyboard,
    StoryboardScene,
    VideoPrompt,
)

_BRAINSTORM_QUESTIONS = [
    "What visual style would you like?\n[3D Pixar] [2D Anime] [Realistic CG] [Comic/Manga]",
    "What's the overall mood?\n[Funny] [Dramatic] [Romantic] [Action] [Tense]",
    "How many scenes do you want?\n[4-6 scenes] [6-8 scenes] [8-10 scenes]",
    "I have enough information to generate the storyboard. Ready to proceed?",
]


class MiniMaxProvider(LLMProviderInterface):
    """MiniMax LLM provider. When api_key is 'MOCK', returns deterministic mock data."""

    def __init__(
        self,
        api_key: str = "MOCK",
        base_url: str = "https://api.minimax.chat",
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.is_mock: bool = api_key == "MOCK"

    # ---- public API ----

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[BaseModel],
        images: list[bytes] | None = None,
    ) -> BaseModel:
        if self.is_mock:
            return self._mock_generate(output_schema, user_prompt)
        raise NotImplementedError("Real MiniMax API not yet implemented")

    def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        output_schema: type[BaseModel] | None = None,
        images: list[bytes] | None = None,
    ) -> str | BaseModel:
        if self.is_mock:
            if output_schema is not None:
                return self._mock_generate(output_schema, messages[-1].get("content", ""))
            return self._mock_chat_response(messages)
        raise NotImplementedError("Real MiniMax API not yet implemented")

    # ---- mock helpers ----

    def _mock_generate(self, output_schema: type[BaseModel], user_prompt: str) -> BaseModel:
        """Return deterministic mock data matching the requested schema."""
        generators = {
            Storyboard: self._mock_storyboard,
            ImagePrompt: self._mock_image_prompt,
            SceneDialogue: self._mock_scene_dialogue,
            VideoPrompt: self._mock_video_prompt,
            ProjectBrief: self._mock_project_brief,
        }
        generator = generators.get(output_schema)
        if generator is None:
            raise ValueError(f"No mock generator for schema: {output_schema.__name__}")
        return generator()

    def _mock_chat_response(self, messages: list[dict]) -> str:
        """Return a brainstorm question that rotates based on conversation turn count."""
        user_turns = sum(1 for m in messages if m.get("role") == "user")
        idx = (user_turns - 1) % len(_BRAINSTORM_QUESTIONS)
        return _BRAINSTORM_QUESTIONS[idx]

    # ---- per-schema mock generators ----

    @staticmethod
    def _mock_storyboard() -> Storyboard:
        return Storyboard(
            scenes=[
                StoryboardScene(
                    scene_id=1,
                    description="Hero enters the enchanted forest.",
                    camera="wide shot",
                    setting="enchanted forest at dawn",
                    mood="mysterious",
                    characters=[
                        SceneCharacter(name="Hero", expression="curious", pose="walking forward", clothing="blue cloak"),
                    ],
                    duration_hint=4.0,
                    transition="fade",
                ),
                StoryboardScene(
                    scene_id=2,
                    description="Hero encounters the forest guardian.",
                    camera="medium shot",
                    setting="clearing with ancient tree",
                    mood="tense",
                    characters=[
                        SceneCharacter(name="Hero", expression="startled", pose="stepping back", clothing="blue cloak"),
                        SceneCharacter(name="Guardian", expression="stern", pose="arms crossed", clothing="bark armor"),
                    ],
                    duration_hint=5.0,
                    transition="cut",
                ),
                StoryboardScene(
                    scene_id=3,
                    description="Guardian tests the hero with a riddle.",
                    camera="close-up",
                    setting="clearing with ancient tree",
                    mood="contemplative",
                    characters=[
                        SceneCharacter(name="Guardian", expression="inquisitive", pose="leaning forward", clothing="bark armor"),
                    ],
                    duration_hint=6.0,
                    transition="dissolve",
                ),
                StoryboardScene(
                    scene_id=4,
                    description="Hero solves the riddle and earns passage.",
                    camera="over-the-shoulder",
                    setting="path beyond the ancient tree",
                    mood="triumphant",
                    characters=[
                        SceneCharacter(name="Hero", expression="confident", pose="standing tall", clothing="blue cloak"),
                        SceneCharacter(name="Guardian", expression="approving", pose="bowing", clothing="bark armor"),
                    ],
                    duration_hint=4.5,
                    transition="fade",
                ),
            ]
        )

    @staticmethod
    def _mock_image_prompt() -> ImagePrompt:
        return ImagePrompt(
            scene_id=1,
            prompt="A stylized 3D animated hero in a blue cloak walks into an enchanted forest at dawn, magical particles floating in the air.",
            style="3D Pixar-style",
            composition=ImageComposition(
                camera="wide shot",
                angle="low angle",
                focus="hero in foreground, forest depth in background",
            ),
            characters=[
                ImageCharacterDetail(
                    name="Hero",
                    head="brown hair, young face",
                    expression="curious, wide eyes",
                    clothing="flowing blue cloak over leather tunic",
                    pose="mid-stride, looking ahead",
                ),
            ],
            negative_prompt="low quality, blurry, distorted faces, extra limbs",
        )

    @staticmethod
    def _mock_scene_dialogue() -> SceneDialogue:
        return SceneDialogue(
            scene_id=1,
            lines=[
                DialogueLine(
                    character="Hero",
                    text="This forest... it feels alive.",
                    emotion="wonder",
                    voice_direction="soft, breathy whisper",
                ),
                DialogueLine(
                    character="_narration",
                    text="The ancient trees seemed to lean in, listening.",
                    emotion="neutral",
                ),
            ],
        )

    @staticmethod
    def _mock_video_prompt() -> VideoPrompt:
        return VideoPrompt(
            scene_id=1,
            prompt="Hero walks through enchanted forest, magical particles swirl around as camera follows from behind.",
            camera_movement="slow dolly forward, slight upward tilt",
            duration_seconds=4.0,
            aspect_ratio="9:16",
            style_notes="cinematic lighting, volumetric fog, warm dawn colors",
        )

    @staticmethod
    def _mock_project_brief() -> ProjectBrief:
        return ProjectBrief(
            title="The Enchanted Quest",
            category_id="cat-fantasy-001",
            synopsis="A young hero ventures into an enchanted forest to seek the wisdom of an ancient guardian, facing riddles and challenges along the way.",
            characters=[
                CharacterBrief(
                    name="Hero",
                    type="human adventurer",
                    gender="male",
                    personality="brave, curious, kind-hearted",
                    appearance_notes="Young man with brown hair, blue cloak, leather tunic",
                    voice_direction="warm, youthful tenor",
                ),
                CharacterBrief(
                    name="Guardian",
                    type="forest spirit",
                    gender="non-binary",
                    personality="wise, stern but fair",
                    appearance_notes="Tall figure with bark-like armor, glowing green eyes",
                    voice_direction="deep, resonant, echoing",
                ),
            ],
            visual_style="3D Pixar-style",
            mood="adventurous, mysterious",
            target_scene_count=4,
            reference_summary="Classic hero's journey through an enchanted woodland",
            user_notes="Focus on the magical atmosphere and character interactions",
        )
