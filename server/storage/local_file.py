"""Local filesystem implementation of FileStorageInterface."""

import os

from server.storage.interfaces import FileStorageInterface


class LocalFileStorage(FileStorageInterface):
    """Stores files on the local filesystem.

    Files are stored at {base_dir}/{project_id}/{category}/{filename}.
    URLs are returned as /api/files/{project_id}/{category}/{filename}.
    """

    def __init__(self, base_dir: str = "data/files"):
        self.base_dir = base_dir

    def save_file(
        self, project_id: str, category: str, filename: str, data: bytes
    ) -> str:
        file_path = self.get_file_path(project_id, category, filename)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "wb") as f:
            f.write(data)
        return self.get_file_url(project_id, category, filename)

    def get_file_url(self, project_id: str, category: str, filename: str) -> str:
        return f"/api/files/{project_id}/{category}/{filename}"

    def get_file_path(self, project_id: str, category: str, filename: str) -> str:
        return os.path.join(self.base_dir, project_id, category, filename)

    def delete_file(self, project_id: str, category: str, filename: str) -> None:
        file_path = self.get_file_path(project_id, category, filename)
        if os.path.exists(file_path):
            os.remove(file_path)

    def list_files(self, project_id: str, category: str) -> list[str]:
        dir_path = os.path.join(self.base_dir, project_id, category)
        if not os.path.exists(dir_path):
            return []
        urls = []
        for filename in os.listdir(dir_path):
            filepath = os.path.join(dir_path, filename)
            if os.path.isfile(filepath):
                urls.append(self.get_file_url(project_id, category, filename))
        return urls
