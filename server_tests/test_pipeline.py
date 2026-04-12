"""Unit tests for pipeline context assembly (Story Bible)."""

from server.pipeline.context import (
    assemble_context,
    build_story_bible,
    extract_knowledge_updates,
)


class TestStoryBible:
    def test_build_from_project_brief(self):
        project = {
            "brainstorm_session": {
                "project_brief": {
                    "title": "Fruit War",
                    "synopsis": "Apple fights banana",
                    "characters": [
                        {
                            "name": "Apple Man",
                            "type": "apple humanoid",
                            "appearance_notes": "red apple head",
                        }
                    ],
                    "visual_style": "3D Pixar",
                    "mood": "comedy",
                    "user_notes": "",
                },
            },
            "scenes": [],
        }
        bible = build_story_bible(project)
        assert "Fruit War" in bible
        assert "Apple Man" in bible
        assert "3D Pixar" in bible

    def test_build_with_scenes(self):
        project = {
            "brainstorm_session": {
                "project_brief": {
                    "title": "Test",
                    "synopsis": "Test story",
                    "characters": [],
                    "visual_style": "anime",
                    "mood": "drama",
                    "user_notes": "",
                },
            },
            "scenes": [
                {
                    "scene_number": 1,
                    "step1": {
                        "status": "completed",
                        "shot_description": "Opening scene in kitchen",
                    },
                },
                {
                    "scene_number": 2,
                    "step1": {
                        "status": "completed",
                        "shot_description": "Fight begins",
                    },
                },
            ],
        }
        bible = build_story_bible(project)
        assert "Opening scene" in bible
        assert "Fight begins" in bible

    def test_build_empty_project(self):
        project = {"scenes": []}
        bible = build_story_bible(project)
        assert "No project context" in bible


class TestContextAssembly:
    def test_assemble_for_step(self):
        result = assemble_context(
            role="You are an image prompt generator.",
            story_bible="Title: Test\nStyle: anime",
            knowledge_context="Characters: Apple Man",
            step_input="Generate image prompt for scene 1",
        )
        assert "system_prompt" in result
        assert "user_prompt" in result
        assert "image prompt generator" in result["system_prompt"]
        assert "Apple Man" in result["system_prompt"]
        assert "anime" in result["user_prompt"]
        assert "image prompt" in result["user_prompt"]

    def test_assemble_without_knowledge(self):
        result = assemble_context(
            role="Director.",
            story_bible="Story info",
            knowledge_context="",
            step_input="Task here",
        )
        assert "Director" in result["system_prompt"]
        assert "Story info" in result["user_prompt"]


class TestKnowledgeUpdates:
    def test_extract_visual_style(self):
        project = {
            "brainstorm_session": {
                "project_brief": {"visual_style": "3D Pixar-style"},
            },
        }
        updates = extract_knowledge_updates(project)
        assert len(updates) >= 1
        assert any("3D Pixar" in u["content"] for u in updates)

    def test_extract_from_empty(self):
        project = {}
        updates = extract_knowledge_updates(project)
        assert isinstance(updates, list)
