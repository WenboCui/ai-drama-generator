from server.llm.schemas import (
    CharacterBrief, ProjectBrief, SceneCharacter, StoryboardScene, Storyboard,
    ImageComposition, ImageCharacterDetail, ImagePrompt,
    DialogueLine, SceneDialogue, VideoPrompt,
)
from server.llm.interface import LLMProviderInterface
from server.llm.minimax_provider import MiniMaxProvider

class TestSchemas:
    def test_project_brief(self):
        brief = ProjectBrief(
            title="Fruit War", category_id="cat-123",
            synopsis="Apple man fights banana man over the last sandwich.",
            characters=[CharacterBrief(name="Apple Man", type="apple humanoid", gender="male", personality="hot-headed", appearance_notes="Red apple head, green hoodie", voice_direction="young male")],
            visual_style="3D Pixar-style", mood="comedy, action",
            target_scene_count=6, reference_summary="Two characters arguing in a kitchen", user_notes="Make it funnier",
        )
        assert brief.title == "Fruit War"
        assert len(brief.characters) == 1

    def test_storyboard_scene(self):
        scene = StoryboardScene(
            scene_id=1, description="Apple Man enters the kitchen",
            camera="medium shot", setting="modern kitchen", mood="tense, comedic",
            characters=[SceneCharacter(name="Apple Man", expression="shocked", pose="standing in doorway", clothing="green hoodie")],
            duration_hint=4.0, transition="cut",
        )
        assert scene.scene_id == 1

    def test_image_prompt(self):
        prompt = ImagePrompt(
            scene_id=1, prompt="A stylized 3D animated apple-headed man...",
            style="3D Pixar-style", composition=ImageComposition(camera="medium shot", angle="eye-level", focus="apple man"),
            characters=[ImageCharacterDetail(name="Apple Man", head="red apple", expression="shocked", clothing="green hoodie", pose="standing")],
            negative_prompt="low quality, blurry",
        )
        assert prompt.scene_id == 1

    def test_scene_dialogue(self):
        dialogue = SceneDialogue(
            scene_id=1, lines=[
                DialogueLine(character="Apple Man", text="That sandwich is MINE!", emotion="angry", voice_direction="shouting"),
                DialogueLine(character="_narration", text="The kitchen fell silent.", emotion="neutral"),
            ],
        )
        assert len(dialogue.lines) == 2

    def test_video_prompt(self):
        vp = VideoPrompt(scene_id=1, prompt="Apple man rushes toward sandwich...", camera_movement="slow zoom in", duration_seconds=4.5, aspect_ratio="9:16", style_notes="cinematic")
        assert vp.aspect_ratio == "9:16"


class TestMiniMaxProvider:
    def test_implements_interface(self):
        provider = MiniMaxProvider(api_key="MOCK")
        assert isinstance(provider, LLMProviderInterface)

    def test_mock_mode_enabled(self):
        provider = MiniMaxProvider(api_key="MOCK")
        assert provider.is_mock is True

    def test_real_mode_disabled(self):
        provider = MiniMaxProvider(api_key="sk-real-key")
        assert provider.is_mock is False

    def test_generate_storyboard(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.generate(
            system_prompt="You are a storyboard director.",
            user_prompt="Create a 3-scene storyboard.",
            output_schema=Storyboard,
        )
        assert isinstance(result, Storyboard)
        assert len(result.scenes) > 0
        # Verify scenes have varied data
        cameras = {s.camera for s in result.scenes}
        assert len(cameras) > 1, "Scenes should have varied camera types"

    def test_generate_image_prompt(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.generate(
            system_prompt="You are an image prompt writer.",
            user_prompt="Create an image prompt for scene 1.",
            output_schema=ImagePrompt,
        )
        assert isinstance(result, ImagePrompt)
        assert result.scene_id >= 1
        assert isinstance(result.composition, ImageComposition)
        assert len(result.characters) > 0

    def test_generate_scene_dialogue(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.generate(
            system_prompt="You are a dialogue writer.",
            user_prompt="Write dialogue for scene 1.",
            output_schema=SceneDialogue,
        )
        assert isinstance(result, SceneDialogue)
        assert len(result.lines) == 2
        # One character line and one narration line
        roles = {line.character for line in result.lines}
        assert "_narration" in roles

    def test_generate_video_prompt(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.generate(
            system_prompt="You are a video director.",
            user_prompt="Create a video prompt for scene 1.",
            output_schema=VideoPrompt,
        )
        assert isinstance(result, VideoPrompt)
        assert result.duration_seconds > 0
        assert result.camera_movement != ""

    def test_generate_project_brief(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.generate(
            system_prompt="You are a creative director.",
            user_prompt="Create a project brief.",
            output_schema=ProjectBrief,
        )
        assert isinstance(result, ProjectBrief)
        assert len(result.characters) > 0
        assert result.target_scene_count > 0

    def test_chat_returns_string(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.chat(
            system_prompt="You are a helpful assistant.",
            messages=[{"role": "user", "content": "What style?"}],
        )
        assert isinstance(result, str)
        assert len(result) > 0

    def test_chat_returns_brainstorm_questions(self):
        provider = MiniMaxProvider(api_key="MOCK")
        # First turn should ask about visual style
        result = provider.chat(
            system_prompt="You are a helpful assistant.",
            messages=[{"role": "user", "content": "Let's create a drama"}],
        )
        assert "[" in result, "Chat response should include [Option] formatted choices"

    def test_chat_rotates_questions(self):
        provider = MiniMaxProvider(api_key="MOCK")
        # Simulate multiple turns by passing more messages
        result1 = provider.chat(
            system_prompt="Assistant.",
            messages=[
                {"role": "user", "content": "Let's make a drama"},
            ],
        )
        result2 = provider.chat(
            system_prompt="Assistant.",
            messages=[
                {"role": "user", "content": "Let's make a drama"},
                {"role": "assistant", "content": result1},
                {"role": "user", "content": "3D Pixar"},
            ],
        )
        assert result1 != result2, "Different turns should yield different questions"

    def test_chat_with_schema_returns_model(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.chat(
            system_prompt="Director.",
            messages=[{"role": "user", "content": "Create storyboard."}],
            output_schema=Storyboard,
        )
        assert isinstance(result, Storyboard)

    def test_real_api_generate_raises(self):
        provider = MiniMaxProvider(api_key="sk-real-key")
        import pytest
        with pytest.raises(NotImplementedError):
            provider.generate(
                system_prompt="test",
                user_prompt="test",
                output_schema=Storyboard,
            )

    def test_real_api_chat_raises(self):
        provider = MiniMaxProvider(api_key="sk-real-key")
        import pytest
        with pytest.raises(NotImplementedError):
            provider.chat(
                system_prompt="test",
                messages=[{"role": "user", "content": "test"}],
            )
