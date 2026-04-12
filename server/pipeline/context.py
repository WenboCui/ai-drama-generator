"""Story Bible builder and context assembly for the generation pipeline."""


def build_story_bible(project: dict) -> str:
    """Build a compact text summary from project state.

    Extracts key information from the project brief and completed scenes
    to create a concise context string for LLM prompts.
    """
    parts: list[str] = []

    # Extract from brainstorm session's project brief
    brief = (
        project.get("brainstorm_session", {}).get("project_brief")
        if project.get("brainstorm_session")
        else None
    )
    if brief:
        if brief.get("title"):
            parts.append(f"Title: {brief['title']}")
        if brief.get("synopsis"):
            parts.append(f"Synopsis: {brief['synopsis']}")
        if brief.get("visual_style"):
            parts.append(f"Visual Style: {brief['visual_style']}")
        if brief.get("mood"):
            parts.append(f"Mood: {brief['mood']}")
        if brief.get("user_notes"):
            parts.append(f"User Notes: {brief['user_notes']}")

        characters = brief.get("characters", [])
        if characters:
            char_lines = []
            for c in characters:
                name = c.get("name", "Unknown")
                ctype = c.get("type", "")
                appearance = c.get("appearance_notes", "")
                char_lines.append(f"  - {name} ({ctype}): {appearance}")
            parts.append("Characters:\n" + "\n".join(char_lines))

    # Extract completed scene summaries
    scenes = project.get("scenes", [])
    scene_lines = []
    for scene in scenes:
        step1 = scene.get("step1", {})
        if step1.get("status") == "completed" and step1.get("shot_description"):
            desc = step1["shot_description"][:100]
            scene_lines.append(f"  Scene {scene.get('scene_number', '?')}: {desc}")
    if scene_lines:
        parts.append("Scenes:\n" + "\n".join(scene_lines))

    if not parts:
        return "No project context yet."

    return "\n".join(parts)


def assemble_context(
    role: str,
    story_bible: str,
    knowledge_context: str,
    step_input: str,
) -> dict:
    """Assemble system and user prompts for an LLM call.

    Returns a dict with ``system_prompt`` and ``user_prompt`` keys.
    """
    # System prompt: role + optional knowledge context
    system_parts = [role]
    if knowledge_context:
        system_parts.append(f"\nKnowledge Context:\n{knowledge_context}")
    system_prompt = "\n".join(system_parts)

    # User prompt: story bible + step input
    user_parts = []
    if story_bible and story_bible != "No project context yet.":
        user_parts.append(f"Story Bible:\n{story_bible}")
    user_parts.append(step_input)
    user_prompt = "\n\n".join(user_parts)

    return {"system_prompt": system_prompt, "user_prompt": user_prompt}


def extract_knowledge_updates(project: dict) -> list[dict]:
    """Extract reusable insights from a completed project for knowledge base Layer 2.

    Returns a list of experience entries with ``content`` and ``relevance_tags``.
    For now, extracts visual_style from the project brief if present.
    """
    updates: list[dict] = []

    brief = (
        project.get("brainstorm_session", {}).get("project_brief")
        if project.get("brainstorm_session")
        else None
    )
    if brief:
        visual_style = brief.get("visual_style")
        if visual_style:
            updates.append(
                {
                    "content": f"Visual style used: {visual_style}",
                    "relevance_tags": ["style", "visual"],
                }
            )

    return updates
