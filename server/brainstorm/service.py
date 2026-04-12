"""Brainstorm session service: create, reply, and generate brief."""

import uuid
from datetime import datetime, timezone

from server.llm.interface import LLMProviderInterface
from server.llm.schemas import ProjectBrief


def create_session(
    project: dict,
    reference_text: str,
    adaptation_notes: str,
    llm: LLMProviderInterface,
    knowledge_context: dict,
) -> dict:
    """Start a new brainstorm session and get the first assistant question."""
    system_prompt = _build_system_prompt(project, knowledge_context)
    user_message = _build_initial_user_message(reference_text, adaptation_notes)

    messages = [{"role": "user", "content": user_message}]

    assistant_reply = llm.chat(
        system_prompt=system_prompt,
        messages=messages,
    )

    messages.append({"role": "assistant", "content": assistant_reply})

    return {
        "id": str(uuid.uuid4()),
        "project_id": project["id"],
        "system_prompt": system_prompt,
        "messages": messages,
        "status": "active",
        "project_brief": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def add_reply(
    session: dict,
    user_content: str,
    llm: LLMProviderInterface,
) -> dict:
    """Append a user reply and get the next assistant question."""
    session["messages"].append({"role": "user", "content": user_content})

    assistant_reply = llm.chat(
        system_prompt=session["system_prompt"],
        messages=session["messages"],
    )

    session["messages"].append({"role": "assistant", "content": assistant_reply})
    return session


def generate_brief(
    session: dict,
    llm: LLMProviderInterface,
    category_id: str,
) -> dict:
    """End the session and generate a structured ProjectBrief."""
    session["messages"].append({
        "role": "user",
        "content": "Please generate the final ProjectBrief based on our conversation.",
    })

    brief: ProjectBrief = llm.chat(
        system_prompt=session["system_prompt"],
        messages=session["messages"],
        output_schema=ProjectBrief,
    )

    brief_dict = brief.model_dump()
    brief_dict["category_id"] = category_id

    session["project_brief"] = brief_dict
    session["status"] = "completed"
    return session


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _build_system_prompt(project: dict, knowledge_context: dict) -> str:
    """Build the system prompt for the brainstorm conversation."""
    script_snippet = (project.get("original_script") or "")[:500]
    kb_summary = ""
    if knowledge_context:
        parts = []
        for key, value in knowledge_context.items():
            if value:
                parts.append(f"- {key}: {value}")
        if parts:
            kb_summary = "Knowledge base context:\n" + "\n".join(parts)

    return (
        "You are a creative director helping plan a short AI-generated drama.\n"
        "Ask clarifying questions ONE AT A TIME to understand the user's vision.\n"
        "Present options using [Option] format, e.g. [3D Pixar] [2D Anime].\n"
        "Skip questions already answered by the knowledge base context.\n"
        "\n"
        f"Project script snippet:\n{script_snippet}\n"
        "\n"
        f"{kb_summary}"
    ).strip()


def _build_initial_user_message(reference_text: str, adaptation_notes: str) -> str:
    """Combine reference material and adaptation notes into the first user message."""
    parts = []
    if reference_text:
        parts.append(f"Reference material:\n{reference_text}")
    if adaptation_notes:
        parts.append(f"Adaptation notes:\n{adaptation_notes}")
    if not parts:
        parts.append("I'd like to create a short drama. Please help me brainstorm.")
    return "\n\n".join(parts)
