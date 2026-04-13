"""Tests for storage interfaces and local implementations."""

import os

from server.storage.local_data import JsonDataStorage
from server.storage.local_file import LocalFileStorage


class TestJsonDataStorage:
    """Tests for JSON file-based data storage."""

    def test_create_and_get_user(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("alice", "hashed_pw_123")

        assert user["username"] == "alice"
        assert user["hashed_password"] == "hashed_pw_123"
        assert "id" in user
        assert "created_at" in user

        fetched = storage.get_user("alice")
        assert fetched is not None
        assert fetched["id"] == user["id"]
        assert fetched["username"] == "alice"
        assert fetched["hashed_password"] == "hashed_pw_123"

    def test_get_nonexistent_user(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        result = storage.get_user("nobody")
        assert result is None

    def test_create_and_list_projects(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("bob", "pw")

        project1 = storage.create_project(user["id"], "Project A", "Script A content")
        project2 = storage.create_project(user["id"], "Project B", "Script B content")

        assert project1["name"] == "Project A"
        assert project1["original_script"] == "Script A content"
        assert project1["user_id"] == user["id"]
        assert "id" in project1
        assert project1["characters"] == []
        assert project1["scenes"] == []
        assert "metadata" in project1
        assert "created_at" in project1["metadata"]
        assert "updated_at" in project1["metadata"]

        projects = storage.list_projects(user["id"])
        assert len(projects) == 2
        names = {p["name"] for p in projects}
        assert names == {"Project A", "Project B"}

    def test_get_and_save_project(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("carol", "pw")
        project = storage.create_project(user["id"], "My Project", "Original script")

        fetched = storage.get_project(project["id"])
        assert fetched is not None
        assert fetched["name"] == "My Project"

        old_updated = fetched["metadata"]["updated_at"]
        fetched["characters"] = [{"name": "Hero", "description": "The main character"}]
        storage.save_project(fetched)

        updated = storage.get_project(project["id"])
        assert len(updated["characters"]) == 1
        assert updated["characters"][0]["name"] == "Hero"
        assert updated["metadata"]["updated_at"] >= old_updated

    def test_delete_project(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("dave", "pw")
        project = storage.create_project(user["id"], "To Delete", "Script")

        storage.delete_project(project["id"])

        assert storage.get_project(project["id"]) is None
        assert len(storage.list_projects(user["id"])) == 0


class TestLocalFileStorage:
    """Tests for local filesystem file storage."""

    def test_save_and_get_file(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        data = b"hello world"
        url = storage.save_file("proj1", "images", "test.png", data)

        assert url == "/api/files/proj1/images/test.png"

        file_path = storage.get_file_path("proj1", "images", "test.png")
        assert os.path.exists(file_path)
        with open(file_path, "rb") as f:
            assert f.read() == data

    def test_get_file_url(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        url = storage.get_file_url("proj1", "audio", "voice.mp3")
        assert url == "/api/files/proj1/audio/voice.mp3"

    def test_delete_file(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        storage.save_file("proj1", "images", "delete_me.png", b"data")

        file_path = storage.get_file_path("proj1", "images", "delete_me.png")
        assert os.path.exists(file_path)

        storage.delete_file("proj1", "images", "delete_me.png")
        assert not os.path.exists(file_path)

    def test_list_files(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        storage.save_file("proj1", "images", "a.png", b"data1")
        storage.save_file("proj1", "images", "b.png", b"data2")
        storage.save_file("proj1", "audio", "c.mp3", b"data3")

        image_urls = storage.list_files("proj1", "images")
        assert len(image_urls) == 2
        assert "/api/files/proj1/images/a.png" in image_urls
        assert "/api/files/proj1/images/b.png" in image_urls

        audio_urls = storage.list_files("proj1", "audio")
        assert len(audio_urls) == 1
        assert "/api/files/proj1/audio/c.mp3" in audio_urls
