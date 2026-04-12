from server.llm.schemas import (
    CharacterBrief, ProjectBrief, SceneCharacter, StoryboardScene, Storyboard,
    ImageComposition, ImageCharacterDetail, ImagePrompt,
    DialogueLine, SceneDialogue, VideoPrompt,
)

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
