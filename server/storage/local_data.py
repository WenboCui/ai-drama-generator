"""JSON file-based implementation of DataStorageInterface."""

import json
import os
import uuid
from datetime import datetime, timezone

from server.storage.interfaces import DataStorageInterface


class JsonDataStorage(DataStorageInterface):
    """Stores users and projects as JSON files on the local filesystem.

    Users are stored in {base_dir}/users.json as a list.
    Projects are stored as individual files {base_dir}/projects/{id}.json.
    """

    def __init__(self, base_dir: str = "data"):
        self.base_dir = base_dir
        self.users_file = os.path.join(base_dir, "users.json")
        self.projects_dir = os.path.join(base_dir, "projects")
        self.categories_dir = os.path.join(base_dir, "categories")
        os.makedirs(self.projects_dir, exist_ok=True)
        os.makedirs(self.categories_dir, exist_ok=True)

    def _load_users(self) -> list[dict]:
        if not os.path.exists(self.users_file):
            return []
        with open(self.users_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_users(self, users: list[dict]) -> None:
        with open(self.users_file, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)

    def create_user(self, username: str, hashed_password: str) -> dict:
        users = self._load_users()
        user = {
            "id": str(uuid.uuid4()),
            "username": username,
            "hashed_password": hashed_password,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        users.append(user)
        self._save_users(users)
        return user

    def get_user(self, username: str) -> dict | None:
        users = self._load_users()
        for user in users:
            if user["username"] == username:
                return user
        return None

    def create_project(self, user_id: str, name: str, script: str) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        project = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "name": name,
            "original_script": script,
            "characters": [],
            "scenes": [],
            "metadata": {
                "created_at": now,
                "updated_at": now,
            },
        }
        self._save_project_file(project)
        return project

    def list_projects(self, user_id: str) -> list[dict]:
        projects = []
        if not os.path.exists(self.projects_dir):
            return projects
        for filename in os.listdir(self.projects_dir):
            if not filename.endswith(".json"):
                continue
            filepath = os.path.join(self.projects_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                project = json.load(f)
            if project.get("user_id") == user_id:
                projects.append(project)
        return projects

    def get_project(self, project_id: str) -> dict | None:
        filepath = os.path.join(self.projects_dir, f"{project_id}.json")
        if not os.path.exists(filepath):
            return None
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_project(self, project: dict) -> None:
        project["metadata"]["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._save_project_file(project)

    def delete_project(self, project_id: str) -> None:
        filepath = os.path.join(self.projects_dir, f"{project_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)

    def _save_project_file(self, project: dict) -> None:
        filepath = os.path.join(self.projects_dir, f"{project['id']}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(project, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------

    def create_category(self, user_id: str, name: str, description: str) -> dict:
        category = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "name": name,
            "description": description,
            "knowledge_base": {
                "core": {
                    "characters": [],
                    "visual_style": "",
                    "rules": [],
                    "token_estimate": 0,
                },
                "experience": [],
                "last_review": None,
                "projects_since_review": 0,
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._save_category_file(category)
        return category

    def list_categories(self, user_id: str) -> list[dict]:
        categories: list[dict] = []
        if not os.path.exists(self.categories_dir):
            return categories
        for filename in os.listdir(self.categories_dir):
            if not filename.endswith(".json"):
                continue
            filepath = os.path.join(self.categories_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                category = json.load(f)
            if category.get("user_id") == user_id:
                categories.append(category)
        return categories

    def get_category(self, category_id: str) -> dict | None:
        filepath = os.path.join(self.categories_dir, f"{category_id}.json")
        if not os.path.exists(filepath):
            return None
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_category(self, category: dict) -> None:
        self._save_category_file(category)

    def delete_category(self, category_id: str) -> None:
        filepath = os.path.join(self.categories_dir, f"{category_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)

    def _save_category_file(self, category: dict) -> None:
        filepath = os.path.join(self.categories_dir, f"{category['id']}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(category, f, ensure_ascii=False, indent=2)
