"""Abstract base class interfaces for storage backends."""

from abc import ABC, abstractmethod


class DataStorageInterface(ABC):
    """Interface for structured data storage (users, projects)."""

    @abstractmethod
    def create_user(self, username: str, hashed_password: str) -> dict:
        """Create a new user.

        Returns dict with id, username, hashed_password, created_at.
        """
        ...

    @abstractmethod
    def get_user(self, username: str) -> dict | None:
        """Get a user by username. Returns None if not found."""
        ...

    @abstractmethod
    def create_project(self, user_id: str, name: str, script: str) -> dict:
        """Create a new project.

        Returns full project dict with id, user_id, name, original_script,
        characters=[], scenes=[], metadata (created_at, updated_at).
        """
        ...

    @abstractmethod
    def list_projects(self, user_id: str) -> list[dict]:
        """List all projects for a user."""
        ...

    @abstractmethod
    def get_project(self, project_id: str) -> dict | None:
        """Get a project by ID. Returns None if not found."""
        ...

    @abstractmethod
    def save_project(self, project: dict) -> None:
        """Save/update a project. Updates updated_at in metadata."""
        ...

    @abstractmethod
    def delete_project(self, project_id: str) -> None:
        """Delete a project by ID."""
        ...

    @abstractmethod
    def create_category(self, user_id: str, name: str, description: str) -> dict:
        """Create a new category with empty knowledge base.

        Returns dict with id, user_id, name, description, knowledge_base, created_at.
        """
        ...

    @abstractmethod
    def list_categories(self, user_id: str) -> list[dict]:
        """List all categories for a user."""
        ...

    @abstractmethod
    def get_category(self, category_id: str) -> dict | None:
        """Get a category by ID. Returns None if not found."""
        ...

    @abstractmethod
    def save_category(self, category: dict) -> None:
        """Save/update a category."""
        ...

    @abstractmethod
    def delete_category(self, category_id: str) -> None:
        """Delete a category by ID."""
        ...


class FileStorageInterface(ABC):
    """Interface for file/blob storage (images, audio, video)."""

    @abstractmethod
    def save_file(
        self, project_id: str, category: str, filename: str, data: bytes
    ) -> str:
        """Save a file and return its URL."""
        ...

    @abstractmethod
    def get_file_url(self, project_id: str, category: str, filename: str) -> str:
        """Get the URL for a file."""
        ...

    @abstractmethod
    def get_file_path(self, project_id: str, category: str, filename: str) -> str:
        """Get the local filesystem path for a file."""
        ...

    @abstractmethod
    def delete_file(self, project_id: str, category: str, filename: str) -> None:
        """Delete a file."""
        ...

    @abstractmethod
    def list_files(self, project_id: str, category: str) -> list[str]:
        """List all file URLs in a project/category."""
        ...
