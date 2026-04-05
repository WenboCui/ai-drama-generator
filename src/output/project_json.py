"""
Project JSON file read/write operations.
"""
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import load_config, get_config_value, get_project_root


def get_project_dir(project_name: str) -> Path:
    """Get the directory for a specific project."""
    config = load_config()
    projects_dir = get_config_value("output.projects_dir", "projects")
    root = get_project_root()
    return root / projects_dir / project_name


def ensure_project_dir(project_name: str) -> Path:
    """Ensure project directory exists and return its path."""
    project_dir = get_project_dir(project_name)
    project_dir.mkdir(parents=True, exist_ok=True)
    return project_dir


def init_project(project_name: str) -> dict[str, Any]:
    """Initialize a new project with empty structure."""
    project_dir = ensure_project_dir(project_name)
    project_file = project_dir / "project.json"
    
    project_data = {
        "project_name": project_name,
        "original_script": "",
        "characters": [],
        "storyboard": [],
        "metadata": {
            "total_scenes": 0,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "initialized"
        }
    }
    
    with open(project_file, "w", encoding="utf-8") as f:
        json.dump(project_data, f, ensure_ascii=False, indent=2)
    
    return project_data


def load_project(project_name: str) -> dict[str, Any] | None:
    """Load an existing project from JSON file."""
    project_file = get_project_dir(project_name) / "project.json"
    
    if not project_file.exists():
        return None
    
    with open(project_file, encoding="utf-8") as f:
        return json.load(f)


def save_project(project_name: str, data: dict[str, Any]) -> None:
    """Save project data to JSON file."""
    project_dir = ensure_project_dir(project_name)
    project_file = project_dir / "project.json"
    
    with open(project_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_project_status(project_name: str) -> str | None:
    """Get the current status of a project."""
    project = load_project(project_name)
    if project is None:
        return None
    return project.get("metadata", {}).get("status")


def is_step_completed(project_name: str, step: str) -> bool:
    """Check if a specific step is completed for a project."""
    status = get_project_status(project_name)
    if status is None:
        return False
    return status == f"{step}_completed"
