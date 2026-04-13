# Web UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a web UI (React frontend + FastAPI backend) to the existing CLI-based AI drama generation pipeline, with auth, theming, i18n, and per-scene parallel workflow.

**Architecture:** FastAPI backend wraps existing Python step1-5 pipeline behind REST endpoints with JWT auth. React SPA consumes the API. Storage abstracted behind interfaces (local JSON/filesystem now, swappable later). Frontend uses CSS variables for theming and React context for i18n.

**Tech Stack:** React 18, Vite, TypeScript, CSS Modules, React Router DOM 6, FastAPI, Pydantic, python-jose, bcrypt, python-multipart

**Spec:** `docs/superpowers/specs/2026-04-12-web-ui-design.md`

---

## File Structure

```
ai-drama-generator/
├── server/                          # NEW - FastAPI backend
│   ├── __init__.py
│   ├── main.py                      # FastAPI app, CORS, mount static files
│   ├── deps.py                      # Dependency injection (storage instances)
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── models.py                # User Pydantic models
│   │   ├── jwt.py                   # JWT create/verify helpers
│   │   └── routes.py                # POST /api/auth/register, /api/auth/login
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── interfaces.py            # ABC: DataStorageInterface, FileStorageInterface
│   │   ├── local_data.py            # JsonDataStorage implementation
│   │   └── local_file.py            # LocalFileStorage implementation
│   ├── projects/
│   │   ├── __init__.py
│   │   ├── models.py                # Project, Scene, Character Pydantic models
│   │   └── routes.py                # Project CRUD, Character CRUD, Scene endpoints
│   └── generation/
│       ├── __init__.py
│       └── routes.py                # Generation trigger endpoints (step1-5)
├── server_tests/                    # NEW - Backend tests
│   ├── conftest.py                  # Shared fixtures
│   ├── test_storage.py
│   ├── test_auth.py
│   ├── test_projects.py
│   └── test_generation.py
├── web/                             # NEW - React frontend
│   ├── package.json
│   ├── tsconfig.json
│   ├── tsconfig.app.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx                 # React entry point
│       ├── App.tsx                  # Router + context providers
│       ├── api/
│       │   └── client.ts            # Fetch wrapper with JWT
│       ├── contexts/
│       │   ├── AuthContext.tsx       # Auth state + login/logout/register
│       │   ├── ThemeContext.tsx      # Theme toggle (dark/light)
│       │   └── I18nContext.tsx       # Language toggle (zh-CN/en)
│       ├── i18n/
│       │   ├── zh-CN.ts             # Chinese translations
│       │   └── en.ts                # English translations
│       ├── styles/
│       │   ├── themes.css           # CSS variables for both themes
│       │   └── global.css           # Base reset + shared styles
│       ├── components/
│       │   ├── Header/
│       │   │   ├── Header.tsx
│       │   │   └── Header.module.css
│       │   ├── ProtectedRoute.tsx
│       │   ├── SceneCard/
│       │   │   ├── SceneCard.tsx
│       │   │   └── SceneCard.module.css
│       │   ├── StepBar/
│       │   │   ├── StepBar.tsx
│       │   │   └── StepBar.module.css
│       │   ├── EditDrawer/
│       │   │   ├── EditDrawer.tsx
│       │   │   └── EditDrawer.module.css
│       │   └── Toast/
│       │       ├── Toast.tsx
│       │       └── Toast.module.css
│       └── pages/
│           ├── Login/
│           │   ├── Login.tsx
│           │   └── Login.module.css
│           ├── Register/
│           │   ├── Register.tsx
│           │   └── Register.module.css
│           ├── Dashboard/
│           │   ├── Dashboard.tsx
│           │   └── Dashboard.module.css
│           ├── Characters/
│           │   ├── Characters.tsx
│           │   └── Characters.module.css
│           └── Workspace/
│               ├── Workspace.tsx
│               └── Workspace.module.css
├── src/                             # EXISTING - CLI pipeline (unchanged)
├── cli.py                           # EXISTING (unchanged)
├── requirements.txt                 # MODIFY - add FastAPI deps
└── .gitignore                       # MODIFY - add web/node_modules, data/
```

---

## Task 1: Backend — Storage Interfaces + Local Implementations

**Files:**
- Create: `server/__init__.py`
- Create: `server/storage/__init__.py`
- Create: `server/storage/interfaces.py`
- Create: `server/storage/local_data.py`
- Create: `server/storage/local_file.py`
- Create: `server_tests/__init__.py` (empty)
- Create: `server_tests/conftest.py`
- Create: `server_tests/test_storage.py`
- Modify: `requirements.txt`
- Modify: `.gitignore`

- [ ] **Step 1: Add backend dependencies to requirements.txt**

```
# AI Drama Generator - Dependencies

# Core (pure Python for Step 1)
# requests>=2.31.0

# Image generation (Step 2)
pillow>=10.0.0

# Google Vertex AI Imagen (Step 2, optional - for real API)
# google-cloud-aiplatform>=1.60.0

# Web backend
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
python-jose[cryptography]>=3.3.0
bcrypt>=4.0.0
python-multipart>=0.0.9
pydantic>=2.0.0

# Testing
pytest>=8.0.0
httpx>=0.27.0
```

- [ ] **Step 2: Add data/ to .gitignore**

Append to `.gitignore`:
```
data/
web/node_modules/
web/dist/
```

- [ ] **Step 3: Write the storage interface tests**

```python
# server_tests/conftest.py
import os
import shutil
import tempfile
import pytest

@pytest.fixture
def temp_dir():
    d = tempfile.mkdtemp()
    yield d
    shutil.rmtree(d)
```

```python
# server_tests/test_storage.py
import os
import json
import pytest
from server.storage.local_data import JsonDataStorage
from server.storage.local_file import LocalFileStorage


class TestJsonDataStorage:
    def test_create_and_get_user(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("alice", "hashed_pw_123")
        assert user["username"] == "alice"
        assert "id" in user
        fetched = storage.get_user("alice")
        assert fetched is not None
        assert fetched["username"] == "alice"
        assert fetched["hashed_password"] == "hashed_pw_123"

    def test_get_nonexistent_user(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        assert storage.get_user("nobody") is None

    def test_create_and_list_projects(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("bob", "pw")
        project = storage.create_project(user["id"], "Test Project", "A script about fruit people")
        assert project["name"] == "Test Project"
        assert project["user_id"] == user["id"]
        projects = storage.list_projects(user["id"])
        assert len(projects) == 1
        assert projects[0]["id"] == project["id"]

    def test_get_and_save_project(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("carol", "pw")
        project = storage.create_project(user["id"], "My Drama", "script")
        project["original_script"] = "updated script"
        storage.save_project(project)
        loaded = storage.get_project(project["id"])
        assert loaded["original_script"] == "updated script"

    def test_delete_project(self, temp_dir):
        storage = JsonDataStorage(base_dir=temp_dir)
        user = storage.create_user("dave", "pw")
        project = storage.create_project(user["id"], "To Delete", "script")
        storage.delete_project(project["id"])
        assert storage.get_project(project["id"]) is None
        assert len(storage.list_projects(user["id"])) == 0


class TestLocalFileStorage:
    def test_save_and_get_file(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        url = storage.save_file("proj1", "images", "scene_1.png", b"fake png data")
        assert "scene_1.png" in url
        assert os.path.exists(os.path.join(temp_dir, "proj1", "images", "scene_1.png"))

    def test_get_file_url(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        storage.save_file("proj1", "images", "test.png", b"data")
        url = storage.get_file_url("proj1", "images", "test.png")
        assert "/api/files/proj1/images/test.png" in url

    def test_delete_file(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        storage.save_file("proj1", "images", "del.png", b"data")
        storage.delete_file("proj1", "images", "del.png")
        assert not os.path.exists(os.path.join(temp_dir, "proj1", "images", "del.png"))

    def test_list_files(self, temp_dir):
        storage = LocalFileStorage(base_dir=temp_dir)
        storage.save_file("proj1", "images", "a.png", b"data")
        storage.save_file("proj1", "images", "b.png", b"data")
        files = storage.list_files("proj1", "images")
        assert len(files) == 2
```

- [ ] **Step 4: Run tests to verify they fail**

Run: `cd /Users/wilburcui/Documents/wilburcui/myrepos/ai-drama-generator && python -m pytest server_tests/test_storage.py -v`
Expected: FAIL — ModuleNotFoundError (server package doesn't exist yet)

- [ ] **Step 5: Write storage interfaces**

```python
# server/__init__.py
```

```python
# server/storage/__init__.py
```

```python
# server/storage/interfaces.py
from abc import ABC, abstractmethod


class DataStorageInterface(ABC):
    @abstractmethod
    def create_user(self, username: str, hashed_password: str) -> dict:
        """Create a user. Returns user dict with id, username, hashed_password, created_at."""
        ...

    @abstractmethod
    def get_user(self, username: str) -> dict | None:
        """Get user by username. Returns None if not found."""
        ...

    @abstractmethod
    def create_project(self, user_id: str, name: str, script: str) -> dict:
        """Create a project. Returns full project dict."""
        ...

    @abstractmethod
    def list_projects(self, user_id: str) -> list[dict]:
        """List all projects for a user."""
        ...

    @abstractmethod
    def get_project(self, project_id: str) -> dict | None:
        """Get project by ID. Returns None if not found."""
        ...

    @abstractmethod
    def save_project(self, project: dict) -> None:
        """Save/update a project."""
        ...

    @abstractmethod
    def delete_project(self, project_id: str) -> None:
        """Delete a project and its data."""
        ...


class FileStorageInterface(ABC):
    @abstractmethod
    def save_file(self, project_id: str, category: str, filename: str, data: bytes) -> str:
        """Save file, return URL/path."""
        ...

    @abstractmethod
    def get_file_url(self, project_id: str, category: str, filename: str) -> str:
        """Get accessible URL for file."""
        ...

    @abstractmethod
    def get_file_path(self, project_id: str, category: str, filename: str) -> str:
        """Get local filesystem path for file."""
        ...

    @abstractmethod
    def delete_file(self, project_id: str, category: str, filename: str) -> None:
        """Delete a file."""
        ...

    @abstractmethod
    def list_files(self, project_id: str, category: str) -> list[str]:
        """List file URLs in a category."""
        ...
```

- [ ] **Step 6: Write JsonDataStorage implementation**

```python
# server/storage/local_data.py
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from server.storage.interfaces import DataStorageInterface


class JsonDataStorage(DataStorageInterface):
    def __init__(self, base_dir: str = "data"):
        self.base_dir = Path(base_dir)
        self.users_file = self.base_dir / "users.json"
        self.projects_dir = self.base_dir / "projects"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.projects_dir.mkdir(parents=True, exist_ok=True)

    def _load_users(self) -> list[dict]:
        if not self.users_file.exists():
            return []
        with open(self.users_file) as f:
            return json.load(f)

    def _save_users(self, users: list[dict]) -> None:
        with open(self.users_file, "w") as f:
            json.dump(users, f, indent=2)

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
        for u in users:
            if u["username"] == username:
                return u
        return None

    def create_project(self, user_id: str, name: str, script: str) -> dict:
        project = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "name": name,
            "original_script": script,
            "characters": [],
            "scenes": [],
            "metadata": {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        }
        self.save_project(project)
        return project

    def list_projects(self, user_id: str) -> list[dict]:
        results = []
        if not self.projects_dir.exists():
            return results
        for f in self.projects_dir.glob("*.json"):
            with open(f) as fp:
                project = json.load(fp)
            if project.get("user_id") == user_id:
                results.append(project)
        return results

    def get_project(self, project_id: str) -> dict | None:
        path = self.projects_dir / f"{project_id}.json"
        if not path.exists():
            return None
        with open(path) as f:
            return json.load(f)

    def save_project(self, project: dict) -> None:
        project["metadata"]["updated_at"] = datetime.now(timezone.utc).isoformat()
        path = self.projects_dir / f"{project['id']}.json"
        with open(path, "w") as f:
            json.dump(project, f, indent=2)

    def delete_project(self, project_id: str) -> None:
        path = self.projects_dir / f"{project_id}.json"
        if path.exists():
            path.unlink()
```

- [ ] **Step 7: Write LocalFileStorage implementation**

```python
# server/storage/local_file.py
import os
from pathlib import Path

from server.storage.interfaces import FileStorageInterface


class LocalFileStorage(FileStorageInterface):
    def __init__(self, base_dir: str = "data/files"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save_file(self, project_id: str, category: str, filename: str, data: bytes) -> str:
        dir_path = self.base_dir / project_id / category
        dir_path.mkdir(parents=True, exist_ok=True)
        file_path = dir_path / filename
        with open(file_path, "wb") as f:
            f.write(data)
        return self.get_file_url(project_id, category, filename)

    def get_file_url(self, project_id: str, category: str, filename: str) -> str:
        return f"/api/files/{project_id}/{category}/{filename}"

    def get_file_path(self, project_id: str, category: str, filename: str) -> str:
        return str(self.base_dir / project_id / category / filename)

    def delete_file(self, project_id: str, category: str, filename: str) -> None:
        file_path = self.base_dir / project_id / category / filename
        if file_path.exists():
            file_path.unlink()

    def list_files(self, project_id: str, category: str) -> list[str]:
        dir_path = self.base_dir / project_id / category
        if not dir_path.exists():
            return []
        return [
            self.get_file_url(project_id, category, f.name)
            for f in sorted(dir_path.iterdir())
            if f.is_file()
        ]
```

- [ ] **Step 8: Create empty __init__ for server_tests**

```python
# server_tests/__init__.py
```

- [ ] **Step 9: Run tests to verify they pass**

Run: `cd /Users/wilburcui/Documents/wilburcui/myrepos/ai-drama-generator && python -m pytest server_tests/test_storage.py -v`
Expected: All 9 tests PASS

- [ ] **Step 10: Commit**

```bash
git add server/ server_tests/ requirements.txt .gitignore
git commit -m "feat: add storage interfaces and local implementations with tests"
```

---

## Task 2: Backend — Auth System (JWT + bcrypt)

**Files:**
- Create: `server/auth/__init__.py`
- Create: `server/auth/models.py`
- Create: `server/auth/jwt.py`
- Create: `server_tests/test_auth.py`

- [ ] **Step 1: Write auth unit tests**

```python
# server_tests/test_auth.py
import pytest
from server.auth.jwt import create_access_token, verify_token
from server.auth.models import hash_password, verify_password


class TestPasswordHashing:
    def test_hash_and_verify(self):
        hashed = hash_password("mypassword")
        assert hashed != "mypassword"
        assert verify_password("mypassword", hashed)

    def test_wrong_password(self):
        hashed = hash_password("correct")
        assert not verify_password("wrong", hashed)


class TestJWT:
    def test_create_and_verify_token(self):
        token = create_access_token({"sub": "user123", "username": "alice"})
        payload = verify_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["username"] == "alice"

    def test_invalid_token(self):
        payload = verify_token("invalid.token.here")
        assert payload is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest server_tests/test_auth.py -v`
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: Write auth models (password hashing)**

```python
# server/auth/__init__.py
```

```python
# server/auth/models.py
from pydantic import BaseModel
import bcrypt


class RegisterRequest(BaseModel):
    username: str
    password: str
    invite_code: str


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())
```

- [ ] **Step 4: Write JWT helpers**

```python
# server/auth/jwt.py
import os
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode["exp"] = expire
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest server_tests/test_auth.py -v`
Expected: All 4 tests PASS

- [ ] **Step 6: Commit**

```bash
git add server/auth/
git commit -m "feat: add auth models, password hashing, and JWT helpers"
```

---

## Task 3: Backend — FastAPI App + Auth Routes

**Files:**
- Create: `server/main.py`
- Create: `server/deps.py`
- Create: `server/auth/routes.py`
- Create: `server_tests/test_auth_routes.py`

- [ ] **Step 1: Write auth route integration tests**

```python
# server_tests/test_auth_routes.py
import os
import pytest
from httpx import AsyncClient, ASGITransport
from server.main import create_app

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"


@pytest.fixture
def app(temp_dir):
    return create_app(data_dir=temp_dir)


@pytest.mark.anyio
async def test_register_and_login(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Register
        resp = await client.post("/api/auth/register", json={
            "username": "testuser",
            "password": "testpass123",
            "invite_code": "test-invite-code",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "testuser"

        # Login
        resp = await client.post("/api/auth/login", json={
            "username": "testuser",
            "password": "testpass123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data


@pytest.mark.anyio
async def test_register_wrong_invite_code(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/auth/register", json={
            "username": "hacker",
            "password": "pass",
            "invite_code": "wrong-code",
        })
        assert resp.status_code == 403


@pytest.mark.anyio
async def test_login_wrong_password(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/api/auth/register", json={
            "username": "user2",
            "password": "correct",
            "invite_code": "test-invite-code",
        })
        resp = await client.post("/api/auth/login", json={
            "username": "user2",
            "password": "wrong",
        })
        assert resp.status_code == 401


@pytest.mark.anyio
async def test_duplicate_username(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/api/auth/register", json={
            "username": "dupe",
            "password": "pass",
            "invite_code": "test-invite-code",
        })
        resp = await client.post("/api/auth/register", json={
            "username": "dupe",
            "password": "pass2",
            "invite_code": "test-invite-code",
        })
        assert resp.status_code == 409
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest server_tests/test_auth_routes.py -v`
Expected: FAIL — ImportError (create_app doesn't exist)

- [ ] **Step 3: Add anyio and pytest-anyio to requirements.txt**

Append to the Testing section in `requirements.txt`:
```
pytest-anyio>=0.0.0
anyio>=4.0.0
```

- [ ] **Step 4: Install new dependencies**

Run: `pip install -r requirements.txt`

- [ ] **Step 5: Write deps.py (dependency injection)**

```python
# server/deps.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from server.auth.jwt import verify_token
from server.storage.interfaces import DataStorageInterface, FileStorageInterface

security = HTTPBearer()

# These get set by create_app()
_data_storage: DataStorageInterface | None = None
_file_storage: FileStorageInterface | None = None


def init_storage(data: DataStorageInterface, files: FileStorageInterface) -> None:
    global _data_storage, _file_storage
    _data_storage = data
    _file_storage = files


def get_data_storage() -> DataStorageInterface:
    assert _data_storage is not None
    return _data_storage


def get_file_storage() -> FileStorageInterface:
    assert _file_storage is not None
    return _file_storage


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    storage: DataStorageInterface = Depends(get_data_storage),
) -> dict:
    payload = verify_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = storage.get_user(payload.get("username", ""))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user
```

- [ ] **Step 6: Write auth routes**

```python
# server/auth/routes.py
import os

from fastapi import APIRouter, Depends, HTTPException, status

from server.auth.jwt import create_access_token
from server.auth.models import RegisterRequest, LoginRequest, TokenResponse, hash_password, verify_password
from server.deps import get_data_storage
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api/auth", tags=["auth"])

ADMIN_INVITE_CODE = os.environ.get("ADMIN_INVITE_CODE", "default-invite-code")


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    req: RegisterRequest,
    storage: DataStorageInterface = Depends(get_data_storage),
):
    if req.invite_code != ADMIN_INVITE_CODE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid invite code")
    if storage.get_user(req.username) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")
    hashed = hash_password(req.password)
    user = storage.create_user(req.username, hashed)
    return {"id": user["id"], "username": user["username"]}


@router.post("/login", response_model=TokenResponse)
def login(
    req: LoginRequest,
    storage: DataStorageInterface = Depends(get_data_storage),
):
    user = storage.get_user(req.username)
    if user is None or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token({"sub": user["id"], "username": user["username"]})
    return TokenResponse(access_token=token)
```

- [ ] **Step 7: Write main.py (FastAPI app factory)**

```python
# server/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.auth.routes import router as auth_router
from server.deps import init_storage
from server.storage.local_data import JsonDataStorage
from server.storage.local_file import LocalFileStorage


def create_app(data_dir: str = "data") -> FastAPI:
    app = FastAPI(title="AI Drama Generator API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    data_storage = JsonDataStorage(base_dir=data_dir)
    file_storage = LocalFileStorage(base_dir=f"{data_dir}/files")
    init_storage(data_storage, file_storage)

    app.include_router(auth_router)

    return app


app = create_app()
```

- [ ] **Step 8: Update conftest.py with anyio marker**

```python
# server_tests/conftest.py
import os
import shutil
import tempfile
import pytest

@pytest.fixture
def temp_dir():
    d = tempfile.mkdtemp()
    yield d
    shutil.rmtree(d)

@pytest.fixture
def anyio_backend():
    return "asyncio"
```

- [ ] **Step 9: Run tests to verify they pass**

Run: `python -m pytest server_tests/test_auth_routes.py -v`
Expected: All 4 tests PASS

- [ ] **Step 10: Manual smoke test**

Run: `cd /Users/wilburcui/Documents/wilburcui/myrepos/ai-drama-generator && ADMIN_INVITE_CODE=test123 python -m uvicorn server.main:app --port 8000`
Open: `http://localhost:8000/docs` — should see Swagger UI with auth endpoints
Stop the server.

- [ ] **Step 11: Commit**

```bash
git add server/main.py server/deps.py server/auth/routes.py server_tests/
git commit -m "feat: add FastAPI app with auth routes (register/login)"
```

---

## Task 4: Backend — Project + Character + Scene + Generation Routes

**Files:**
- Create: `server/projects/__init__.py`
- Create: `server/projects/models.py`
- Create: `server/projects/routes.py`
- Create: `server/generation/__init__.py`
- Create: `server/generation/routes.py`
- Modify: `server/main.py`
- Create: `server_tests/test_projects.py`
- Create: `server_tests/test_generation.py`

- [ ] **Step 1: Write project route tests**

```python
# server_tests/test_projects.py
import os
import pytest
from httpx import AsyncClient, ASGITransport
from server.main import create_app

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"


@pytest.fixture
def app(temp_dir):
    return create_app(data_dir=temp_dir)


async def get_auth_token(client: AsyncClient) -> str:
    await client.post("/api/auth/register", json={
        "username": "testuser", "password": "pass", "invite_code": "test-invite-code",
    })
    resp = await client.post("/api/auth/login", json={
        "username": "testuser", "password": "pass",
    })
    return resp.json()["access_token"]


@pytest.mark.anyio
async def test_create_and_list_projects(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await client.post("/api/projects", json={
            "name": "Fruit War", "script": "Apple fights banana",
        }, headers=headers)
        assert resp.status_code == 201
        project = resp.json()
        assert project["name"] == "Fruit War"

        resp = await client.get("/api/projects", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 1


@pytest.mark.anyio
async def test_project_crud(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await client.post("/api/projects", json={
            "name": "Test", "script": "script",
        }, headers=headers)
        pid = resp.json()["id"]

        resp = await client.get(f"/api/projects/{pid}", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Test"

        resp = await client.delete(f"/api/projects/{pid}", headers=headers)
        assert resp.status_code == 204

        resp = await client.get(f"/api/projects/{pid}", headers=headers)
        assert resp.status_code == 404


@pytest.mark.anyio
async def test_character_crud(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await client.post("/api/projects", json={
            "name": "CharTest", "script": "script",
        }, headers=headers)
        pid = resp.json()["id"]

        # Add character
        resp = await client.post(f"/api/projects/{pid}/characters", json={
            "name": "Apple Man", "description": "A red apple character",
        }, headers=headers)
        assert resp.status_code == 201
        char_id = resp.json()["id"]

        # List characters
        resp = await client.get(f"/api/projects/{pid}/characters", headers=headers)
        assert len(resp.json()) == 1

        # Update character
        resp = await client.put(f"/api/projects/{pid}/characters/{char_id}", json={
            "name": "Apple Man V2", "description": "Updated",
        }, headers=headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Apple Man V2"

        # Delete character
        resp = await client.delete(f"/api/projects/{pid}/characters/{char_id}", headers=headers)
        assert resp.status_code == 204


@pytest.mark.anyio
async def test_update_scene(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await client.post("/api/projects", json={
            "name": "SceneTest", "script": "script",
        }, headers=headers)
        pid = resp.json()["id"]

        # Generate storyboard first (creates scenes)
        await client.post(f"/api/projects/{pid}/generate/step1", headers=headers)

        # Get scenes
        resp = await client.get(f"/api/projects/{pid}/scenes", headers=headers)
        assert resp.status_code == 200
        scenes = resp.json()
        assert len(scenes) > 0

        # Update scene description
        scene_num = scenes[0]["scene_number"]
        resp = await client.put(f"/api/projects/{pid}/scenes/{scene_num}", json={
            "step1": {"shot_description": "Custom description"},
        }, headers=headers)
        assert resp.status_code == 200


@pytest.mark.anyio
async def test_requires_auth(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/projects")
        assert resp.status_code == 403
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest server_tests/test_projects.py -v`
Expected: FAIL

- [ ] **Step 3: Write project/character Pydantic models**

```python
# server/projects/__init__.py
```

```python
# server/projects/models.py
from pydantic import BaseModel


class CreateProjectRequest(BaseModel):
    name: str
    script: str


class CreateCharacterRequest(BaseModel):
    name: str
    description: str = ""


class UpdateCharacterRequest(BaseModel):
    name: str | None = None
    description: str | None = None


class UpdateSceneRequest(BaseModel):
    step1: dict | None = None
    step2: dict | None = None
    step3: dict | None = None
    step4: dict | None = None
    step5: dict | None = None
```

- [ ] **Step 4: Write project routes**

```python
# server/projects/routes.py
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from server.deps import get_current_user, get_data_storage
from server.projects.models import (
    CreateProjectRequest,
    CreateCharacterRequest,
    UpdateCharacterRequest,
    UpdateSceneRequest,
)
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api", tags=["projects"])


def _get_user_project(project_id: str, user: dict, storage: DataStorageInterface) -> dict:
    project = storage.get_project(project_id)
    if project is None or project.get("user_id") != user["id"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


# ── Projects ──

@router.get("/projects")
def list_projects(
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return storage.list_projects(user["id"])


@router.post("/projects", status_code=status.HTTP_201_CREATED)
def create_project(
    req: CreateProjectRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return storage.create_project(user["id"], req.name, req.script)


@router.get("/projects/{project_id}")
def get_project(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return _get_user_project(project_id, user, storage)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    _get_user_project(project_id, user, storage)  # verify ownership
    storage.delete_project(project_id)


# ── Characters ──

@router.get("/projects/{project_id}/characters")
def list_characters(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    return project.get("characters", [])


@router.post("/projects/{project_id}/characters", status_code=status.HTTP_201_CREATED)
def add_character(
    project_id: str,
    req: CreateCharacterRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    character = {
        "id": str(uuid.uuid4()),
        "name": req.name,
        "description": req.description,
        "reference_images": [],
    }
    project.setdefault("characters", []).append(character)
    storage.save_project(project)
    return character


@router.put("/projects/{project_id}/characters/{char_id}")
def update_character(
    project_id: str,
    char_id: str,
    req: UpdateCharacterRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    for char in project.get("characters", []):
        if char["id"] == char_id:
            if req.name is not None:
                char["name"] = req.name
            if req.description is not None:
                char["description"] = req.description
            storage.save_project(project)
            return char
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")


@router.delete("/projects/{project_id}/characters/{char_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_character(
    project_id: str,
    char_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    project["characters"] = [c for c in project.get("characters", []) if c["id"] != char_id]
    storage.save_project(project)


# ── Scenes ──

@router.get("/projects/{project_id}/scenes")
def list_scenes(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    return project.get("scenes", [])


@router.put("/projects/{project_id}/scenes/{scene_num}")
def update_scene(
    project_id: str,
    scene_num: int,
    req: UpdateSceneRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    for scene in project.get("scenes", []):
        if scene["scene_number"] == scene_num:
            for step_key in ["step1", "step2", "step3", "step4", "step5"]:
                update = getattr(req, step_key, None)
                if update is not None:
                    scene.setdefault(step_key, {}).update(update)
            storage.save_project(project)
            return scene
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scene not found")
```

- [ ] **Step 5: Write generation routes**

```python
# server/generation/__init__.py
```

```python
# server/generation/routes.py
from fastapi import APIRouter, Depends, HTTPException, status

from server.deps import get_current_user, get_data_storage
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api", tags=["generation"])


def _get_user_project(project_id: str, user: dict, storage: DataStorageInterface) -> dict:
    project = storage.get_project(project_id)
    if project is None or project.get("user_id") != user["id"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.post("/projects/{project_id}/generate/step1")
def generate_storyboard(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    script = project.get("original_script", "")
    characters = project.get("characters", [])

    from src.models.minimax import analyze_script
    result = analyze_script(script, characters)

    scenes = []
    for sb in result.get("storyboard", []):
        scene = {
            "scene_number": sb["scene_number"],
            "step1": {
                "status": "completed",
                "shot_description": sb.get("shot_description", ""),
                "characters_in_shot": sb.get("characters_in_shot", []),
                "setting": sb.get("setting", ""),
                "mood": sb.get("mood", ""),
                "image_prompt": sb.get("image_prompt", ""),
                "negative_prompt": sb.get("negative_prompt", ""),
            },
            "step2": {"status": "not_started"},
            "step3": {"status": "not_started"},
            "step4": {"status": "not_started"},
            "step5": {"status": "not_started"},
        }
        scenes.append(scene)

    project["scenes"] = scenes
    storage.save_project(project)
    return {"scenes": scenes}


@router.post("/projects/{project_id}/scenes/{scene_num}/generate/{step}")
def generate_scene_step(
    project_id: str,
    scene_num: int,
    step: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    if step not in ("step1", "step2", "step3", "step4", "step5"):
        raise HTTPException(status_code=400, detail=f"Invalid step: {step}")

    project = _get_user_project(project_id, user, storage)
    scene = None
    for s in project.get("scenes", []):
        if s["scene_number"] == scene_num:
            scene = s
            break
    if scene is None:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Mock generation: set status to completed with placeholder data
    if step == "step1":
        scene["step1"]["status"] = "completed"
    elif step == "step2":
        scene["step2"] = {
            "status": "completed",
            "image_path": f"/api/files/{project_id}/images/scene_{scene_num}.png",
        }
    elif step == "step3":
        characters = scene.get("step1", {}).get("characters_in_shot", ["character"])
        scene["step3"] = {
            "status": "completed",
            "dialogue": {
                "lines": [
                    {"character": characters[0] if characters else "narrator", "text": "Mock dialogue line."},
                    {"character": "_narration", "text": "The scene unfolds dramatically."},
                ],
            },
        }
    elif step == "step4":
        scene["step4"] = {
            "status": "completed",
            "video_prompt": f"Cinematic scene {scene_num}, dramatic lighting, smooth camera movement",
            "camera_movement": "slow zoom",
            "duration_seconds": 5,
        }
    elif step == "step5":
        scene["step5"] = {
            "status": "completed",
            "video_path": f"/api/files/{project_id}/videos/scene_{scene_num}.mp4",
        }

    storage.save_project(project)
    return scene
```

- [ ] **Step 6: Register new routers in main.py**

Replace `server/main.py`:

```python
# server/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.auth.routes import router as auth_router
from server.projects.routes import router as projects_router
from server.generation.routes import router as generation_router
from server.deps import init_storage
from server.storage.local_data import JsonDataStorage
from server.storage.local_file import LocalFileStorage


def create_app(data_dir: str = "data") -> FastAPI:
    app = FastAPI(title="AI Drama Generator API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    data_storage = JsonDataStorage(base_dir=data_dir)
    file_storage = LocalFileStorage(base_dir=f"{data_dir}/files")
    init_storage(data_storage, file_storage)

    app.include_router(auth_router)
    app.include_router(projects_router)
    app.include_router(generation_router)

    return app


app = create_app()
```

- [ ] **Step 7: Write generation route test**

```python
# server_tests/test_generation.py
import os
import pytest
from httpx import AsyncClient, ASGITransport
from server.main import create_app

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"


@pytest.fixture
def app(temp_dir):
    return create_app(data_dir=temp_dir)


async def setup_project(client: AsyncClient) -> tuple[str, str]:
    """Register, login, create project. Returns (token, project_id)."""
    await client.post("/api/auth/register", json={
        "username": "genuser", "password": "pass", "invite_code": "test-invite-code",
    })
    resp = await client.post("/api/auth/login", json={
        "username": "genuser", "password": "pass",
    })
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.post("/api/projects", json={
        "name": "GenTest",
        "script": "一个白领李明意外得到上古传承，获得透视和操控时间的能力。",
    }, headers=headers)
    return token, resp.json()["id"]


@pytest.mark.anyio
async def test_generate_storyboard(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token, pid = await setup_project(client)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await client.post(f"/api/projects/{pid}/generate/step1", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["scenes"]) > 0
        assert data["scenes"][0]["step1"]["status"] == "completed"


@pytest.mark.anyio
async def test_generate_scene_step(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token, pid = await setup_project(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Generate storyboard first
        await client.post(f"/api/projects/{pid}/generate/step1", headers=headers)

        # Generate step2 for scene 1
        resp = await client.post(f"/api/projects/{pid}/scenes/1/generate/step2", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["step2"]["status"] == "completed"
```

- [ ] **Step 8: Run all tests**

Run: `python -m pytest server_tests/ -v`
Expected: All tests PASS

- [ ] **Step 9: Commit**

```bash
git add server/projects/ server/generation/ server/main.py server_tests/test_projects.py server_tests/test_generation.py
git commit -m "feat: add project CRUD, character CRUD, scene edit, and generation endpoints"
```

---

## Task 5: Frontend — Project Scaffold + Theme + i18n

**Files:**
- Create: `web/` (entire Vite project)
- Key files: `package.json`, `vite.config.ts`, `tsconfig.json`, `tsconfig.app.json`, `index.html`
- Create: `web/src/main.tsx`, `web/src/App.tsx`
- Create: `web/src/styles/themes.css`, `web/src/styles/global.css`
- Create: `web/src/contexts/ThemeContext.tsx`, `web/src/contexts/I18nContext.tsx`
- Create: `web/src/i18n/zh-CN.ts`, `web/src/i18n/en.ts`

- [ ] **Step 1: Scaffold Vite + React + TS project**

Run:
```bash
cd /Users/wilburcui/Documents/wilburcui/myrepos/ai-drama-generator
npm create vite@latest web -- --template react-ts
cd web
npm install
npm install react-router-dom
```

- [ ] **Step 2: Create theme CSS variables**

Write `web/src/styles/themes.css` with both themes' full color systems as CSS variables under `[data-theme="dark"]` and `[data-theme="light"]`. Include Cyberpunk Violet (dark) and Warm Neutral (light) values.

Key variables:
- `--bg-primary`, `--bg-secondary`, `--bg-card`
- `--text-primary`, `--text-secondary`, `--text-muted`
- `--accent-primary`, `--accent-highlight`, `--accent-selection`
- `--border-primary`, `--border-subtle`
- `--status-done`, `--status-progress`, `--status-failed`, `--status-locked`
- `--font-heading`, `--font-body`

- [ ] **Step 3: Create global CSS**

Write `web/src/styles/global.css` with base reset, import `themes.css`, apply `var()` references for body background/color/font.

- [ ] **Step 4: Create ThemeContext**

Write `web/src/contexts/ThemeContext.tsx`:
- `ThemeProvider` reads from `localStorage("theme")`, defaults to `"dark"`
- Sets `document.documentElement.dataset.theme`
- Exposes `{ theme, toggleTheme }` via context

- [ ] **Step 5: Create i18n translation files**

Write `web/src/i18n/zh-CN.ts` and `web/src/i18n/en.ts` as flat key-value objects. Cover all UI text:
- Auth: login, register, username, password, invite_code, submit
- Dashboard: projects, create, delete, confirm_delete, no_projects
- Characters: name, description, reference_images, add, edit, delete, enter_workspace
- Workspace: all step names, statuses (not_started, in_progress, completed, failed, locked), generate, regenerate, reset, description, characters, reference_images, drop_files
- Common: save, cancel, loading, error

- [ ] **Step 6: Create I18nContext**

Write `web/src/contexts/I18nContext.tsx`:
- `I18nProvider` reads from `localStorage("lang")`, defaults to `"zh-CN"`
- Exposes `{ lang, setLang, t }` where `t(key)` looks up the current language's translation object

- [ ] **Step 7: Wire up App.tsx with providers**

Write `web/src/App.tsx`:
- Wraps `<ThemeProvider>` → `<I18nProvider>` → `<RouterProvider>`
- Placeholder routes for `/login`, `/register`, `/`, `/project/:id/characters`, `/project/:id/workspace`
- Each route renders a placeholder `<div>Page Name</div>` for now

Update `web/src/main.tsx` to import `global.css` and render `<App />`.

- [ ] **Step 8: Configure Vite proxy to backend**

Update `web/vite.config.ts`:
```ts
server: {
  proxy: {
    '/api': 'http://localhost:8000',
  }
}
```

- [ ] **Step 9: Verify dev server starts**

Run: `cd web && npm run dev`
Open: `http://localhost:5173` — should see placeholder text with Cyberpunk Violet theme applied
Stop the server.

- [ ] **Step 10: Commit**

```bash
git add web/
git commit -m "feat: scaffold frontend with React + Vite + TS, theme system, and i18n"
```

---

## Task 6: Frontend — API Client + Auth Context + Auth Pages

**Files:**
- Create: `web/src/api/client.ts`
- Create: `web/src/contexts/AuthContext.tsx`
- Create: `web/src/components/ProtectedRoute.tsx`
- Create: `web/src/pages/Login/Login.tsx`, `Login.module.css`
- Create: `web/src/pages/Register/Register.tsx`, `Register.module.css`
- Modify: `web/src/App.tsx`

- [ ] **Step 1: Write API client**

Write `web/src/api/client.ts`:
- `apiClient` object with `get`, `post`, `put`, `delete` methods
- Each wraps `fetch()` with `Authorization: Bearer <token>` from `localStorage("token")`
- Returns `response.json()` or throws on non-ok status
- Base URL: `""` (uses Vite proxy)

- [ ] **Step 2: Write AuthContext**

Write `web/src/contexts/AuthContext.tsx`:
- `AuthProvider` reads token from `localStorage("token")`
- On mount, validates token (optional — just check existence for now)
- Exposes `{ user, token, login, register, logout, isAuthenticated }`
- `login(username, password)` calls `POST /api/auth/login`, stores token
- `register(username, password, inviteCode)` calls `POST /api/auth/register`
- `logout()` clears token from localStorage

- [ ] **Step 3: Write ProtectedRoute component**

Write `web/src/components/ProtectedRoute.tsx`:
- If `isAuthenticated`, render `<Outlet />`
- Otherwise, `<Navigate to="/login" />`

- [ ] **Step 4: Write Login page**

Write `web/src/pages/Login/Login.tsx`:
- Form: username, password, submit button
- On submit: call `login()` from AuthContext, navigate to `/`
- Link to `/register`
- Use i18n `t()` for all text
- CSS Module for styling using theme CSS variables

- [ ] **Step 5: Write Register page**

Write `web/src/pages/Register/Register.tsx`:
- Form: username, password, invite code, submit button
- On submit: call `register()`, then navigate to `/login`
- Link to `/login`
- Use i18n `t()` for all text

- [ ] **Step 6: Wire auth into App.tsx router**

Update `web/src/App.tsx`:
- Add `<AuthProvider>` wrapping router
- Use `<ProtectedRoute>` for `/`, `/project/:id/*` routes
- `/login` and `/register` are public

- [ ] **Step 7: Test login flow end-to-end**

Run backend: `ADMIN_INVITE_CODE=test123 python -m uvicorn server.main:app --port 8000`
Run frontend: `cd web && npm run dev`
- Go to `http://localhost:5173/register` — register with invite code `test123`
- Go to `/login` — login with credentials
- Should redirect to `/` (dashboard placeholder)
Stop both servers.

- [ ] **Step 8: Commit**

```bash
git add web/src/
git commit -m "feat: add API client, auth context, login and register pages"
```

---

## Task 7: Frontend — Header + Dashboard Page

**Files:**
- Create: `web/src/components/Header/Header.tsx`, `Header.module.css`
- Create: `web/src/pages/Dashboard/Dashboard.tsx`, `Dashboard.module.css`
- Modify: `web/src/App.tsx`

- [ ] **Step 1: Write Header component**

Write `web/src/components/Header/Header.tsx`:
- Logo ("AI Drama // Generator")
- Theme toggle button (dark/light icon)
- Language toggle button (中/EN)
- Username display
- Logout button
- Uses `useTheme()`, `useI18n()`, `useAuth()` contexts
- CSS Module with theme variables

- [ ] **Step 2: Write Dashboard page**

Write `web/src/pages/Dashboard/Dashboard.tsx`:
- Calls `GET /api/projects` on mount
- Renders card grid of projects
- Each card: project name, created_at date, scene count/progress summary
- Click card → `navigate(/project/${id}/characters)`
- "Create Project" button → modal/form (project name + script textarea)
- Delete button on each card with confirmation `window.confirm()`
- Uses i18n `t()` for all text

- [ ] **Step 3: Add Header to layout**

Update `web/src/App.tsx`:
- Create a `Layout` component that renders `<Header />` + `<Outlet />`
- Protected routes use this layout

- [ ] **Step 4: Test dashboard**

Run backend + frontend, login, verify:
- Dashboard shows empty state with create button
- Create a project → card appears
- Delete project → card removed

- [ ] **Step 5: Commit**

```bash
git add web/src/
git commit -m "feat: add header component and project dashboard page"
```

---

## Task 8: Frontend — Character Management Page

**Files:**
- Create: `web/src/pages/Characters/Characters.tsx`, `Characters.module.css`

- [ ] **Step 1: Write Characters page**

Write `web/src/pages/Characters/Characters.tsx`:
- Reads `projectId` from URL params
- Calls `GET /api/projects/:id/characters` on mount
- Card grid of characters — each shows name, description, image count
- "Add Character" button → inline form (name input, description textarea)
- Edit/delete buttons on each card
- Image upload area on each card: calls `POST /api/projects/:id/characters/:charId/images` (for now, just store the reference — actual upload in a future task)
- "Enter Workspace" button → `navigate(/project/${id}/workspace)`
- Uses i18n `t()` for all text

- [ ] **Step 2: Add character image upload endpoint to backend**

Add to `server/projects/routes.py`:

```python
from fastapi import UploadFile, File

@router.post("/projects/{project_id}/characters/{char_id}/images", status_code=status.HTTP_201_CREATED)
async def upload_character_image(
    project_id: str,
    char_id: str,
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    file_storage: FileStorageInterface = Depends(get_file_storage),
):
    project = _get_user_project(project_id, user, storage)
    for char in project.get("characters", []):
        if char["id"] == char_id:
            data = await file.read()
            filename = f"{char_id}_{len(char['reference_images'])}{_get_ext(file.filename)}"
            url = file_storage.save_file(project_id, "characters", filename, data)
            char["reference_images"].append(url)
            storage.save_project(project)
            return {"url": url}
    raise HTTPException(status_code=404, detail="Character not found")


def _get_ext(filename: str | None) -> str:
    if filename and "." in filename:
        return "." + filename.rsplit(".", 1)[1].lower()
    return ".png"
```

Also add `get_file_storage` import at top of the file:
```python
from server.deps import get_current_user, get_data_storage, get_file_storage
```

- [ ] **Step 3: Add static file serving to main.py**

Add to `create_app()` in `server/main.py`, after including routers:

```python
from fastapi import Request
from fastapi.responses import FileResponse

@app.get("/api/files/{project_id}/{category}/{filename}")
def serve_file(
    project_id: str,
    category: str,
    filename: str,
):
    path = file_storage.get_file_path(project_id, category, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path)
```

Add `import os` and `from fastapi import HTTPException` at top.

- [ ] **Step 4: Test character management**

Run backend + frontend, login, create project, navigate to characters page:
- Add a character with name "Apple Man"
- Upload a reference image
- Edit the character name
- Delete the character
- Click "Enter Workspace" → navigates to workspace

- [ ] **Step 5: Commit**

```bash
git add web/src/ server/projects/routes.py server/main.py
git commit -m "feat: add character management page with image upload"
```

---

## Task 9: Frontend — Workspace (StepBar + SceneCard Grid)

**Files:**
- Create: `web/src/components/StepBar/StepBar.tsx`, `StepBar.module.css`
- Create: `web/src/components/SceneCard/SceneCard.tsx`, `SceneCard.module.css`
- Create: `web/src/pages/Workspace/Workspace.tsx`, `Workspace.module.css`

- [ ] **Step 1: Write StepBar component**

Write `web/src/components/StepBar/StepBar.tsx`:
- Props: `activeStep: number`, `onStepClick: (step: number) => void`, `sceneCounts: Record<number, {total: number, completed: number}>`
- Renders 5 steps with labels and connectors
- Active step highlighted with neon glow (dark) or amber (light) via CSS variables
- Shows completion count badge (e.g., "4/9") on each step
- Uses i18n for step labels

- [ ] **Step 2: Write SceneCard component**

Write `web/src/components/SceneCard/SceneCard.tsx`:
- Props: `scene: Scene`, `currentStep: number`, `onClick: () => void`
- Renders card with scene number, status badge, and content preview
- Content varies by `currentStep`:
  - Step 1: text snippet from `scene.step1.shot_description`
  - Step 2: `<img>` thumbnail or placeholder
  - Step 3: dialogue preview text
  - Step 4: video prompt preview text
  - Step 5: video thumbnail or placeholder
- Status badge color/text from `scene[stepKey].status`
- Locked state: greyed out with "Complete Step X first" overlay
- Corner bracket decorations (dark theme), clean borders (light theme)
- Uses i18n for status labels

- [ ] **Step 3: Write Workspace page**

Write `web/src/pages/Workspace/Workspace.tsx`:
- Reads `projectId` from URL params
- State: `currentStep` (1-5), `scenes` array, `selectedScene` (for drawer)
- Calls `GET /api/projects/:id` on mount to load project + scenes
- Renders `<StepBar>` + grid of `<SceneCard>` components
- Card click → sets `selectedScene` (drawer opens in next task)
- If no scenes: show "Generate Storyboard" button that calls `POST /api/projects/:id/generate/step1`
- Polling: `setInterval` every 3 seconds calls `GET /api/projects/:id/scenes` to refresh statuses

- [ ] **Step 4: Test workspace**

Run backend + frontend:
- Create project, add characters, enter workspace
- See empty state, click "Generate Storyboard"
- Scene cards appear with Step 1 data
- Click step bar to switch views
- Locked cards appear greyed out for steps not yet reached

- [ ] **Step 5: Commit**

```bash
git add web/src/
git commit -m "feat: add workspace page with step bar and scene card grid"
```

---

## Task 10: Frontend — Edit Drawer + Generation Triggers + Toast

**Files:**
- Create: `web/src/components/EditDrawer/EditDrawer.tsx`, `EditDrawer.module.css`
- Create: `web/src/components/Toast/Toast.tsx`, `Toast.module.css`
- Modify: `web/src/pages/Workspace/Workspace.tsx`

- [ ] **Step 1: Write EditDrawer component**

Write `web/src/components/EditDrawer/EditDrawer.tsx`:
- Props: `scene: Scene`, `currentStep: number`, `characters: Character[]`, `projectId: string`, `onClose: () => void`, `onUpdate: () => void`
- Slide-in from right, 390px width
- Content switches by `currentStep`:
  - **Step 1**: editable textarea for `shot_description`, character multi-select checkboxes, "Regenerate" button
  - **Step 2**: description textarea (editable), reference image upload drop zone, character pills (selected ones highlighted), "Generate Image" button, image preview `<img>`
  - **Step 3**: editable textarea for dialogue lines, "Regenerate" button
  - **Step 4**: editable textarea for video prompt, "Regenerate" button
  - **Step 5**: `<video>` player, "Regenerate" button
- "Save" calls `PUT /api/projects/:id/scenes/:num` with edited fields
- "Generate"/"Regenerate" calls `POST /api/projects/:id/scenes/:num/generate/:step`
- Calls `onUpdate()` after any mutation to trigger refresh

- [ ] **Step 2: Write Toast component**

Write `web/src/components/Toast/Toast.tsx`:
- Props: `message: string`, `type: 'success' | 'error'`, `sceneNum?: number`, `onClick?: () => void`, `onDismiss: () => void`
- Fixed bottom-right position
- Auto-dismiss after 5 seconds
- Clickable if `onClick` provided
- Pulsing dot animation (dark theme)

- [ ] **Step 3: Integrate drawer and toast into Workspace**

Update `web/src/pages/Workspace/Workspace.tsx`:
- When `selectedScene` is set, render `<EditDrawer>`
- Track `toasts: {id, message, type, sceneNum}[]` state
- When polling detects a scene status changed to `completed` or `failed`, add a toast
- Render toast stack at bottom-right

- [ ] **Step 4: Test full workflow**

Run backend + frontend:
1. Create project with script text
2. Add characters (Apple Man, Banana Man)
3. Enter workspace → Generate storyboard
4. Switch to Step 1 view → click scene card → drawer opens
5. Edit description, select characters, save
6. Switch to Step 2 → click a scene → click Generate Image
7. Toast appears when generation "completes" (mock)
8. Continue through Steps 3-5
9. Verify locked cards show correctly
10. Verify parallel operations (generate multiple scenes)

- [ ] **Step 5: Commit**

```bash
git add web/src/
git commit -m "feat: add edit drawer, generation triggers, and toast notifications"
```

---

## Task 11: Polish — Theme Refinement + Cleanup

**Files:**
- Modify: `web/src/styles/themes.css`
- Modify: various `.module.css` files

- [ ] **Step 1: Refine Cyberpunk Violet theme**

Ensure all CSS Modules use `var()` references consistently. Add cyberpunk effects to dark theme:
- Dot-grid background on body (`::before` pseudo-element)
- Noise grain texture overlay
- Ambient glow blobs (purple, cyan, pink) as fixed positioned blurred divs
- Corner bracket decorations on cards
- Neon glow on active/hover states
- Orbitron font for headings, JetBrains Mono for body

These effects only apply when `[data-theme="dark"]` is active.

- [ ] **Step 2: Refine Warm Neutral theme**

Ensure light theme is clean:
- Off-white backgrounds
- Warm gray borders
- Amber accent
- System font stack
- No special effects

- [ ] **Step 3: Test both themes**

Switch between themes using header toggle. Verify all pages look correct in both themes:
- Login/Register
- Dashboard
- Characters
- Workspace (all 5 step views)
- Edit drawer
- Toast notifications

- [ ] **Step 4: Test both languages**

Switch between zh-CN and EN using header toggle. Verify all text updates:
- All buttons, labels, placeholders
- Status badges
- Error messages
- Empty states

- [ ] **Step 5: Commit**

```bash
git add web/src/
git commit -m "feat: refine cyberpunk and warm themes, verify i18n coverage"
```

---

## Task 12: Final Integration Test + README Update

**Files:**
- Modify: `README.md`
- Modify: `.gitignore`

- [ ] **Step 1: Run all backend tests**

Run: `python -m pytest server_tests/ -v`
Expected: All tests PASS

- [ ] **Step 2: Full end-to-end manual test**

Start backend: `ADMIN_INVITE_CODE=mysecret python -m uvicorn server.main:app --port 8000`
Start frontend: `cd web && npm run dev`

Full flow:
1. Register at `/register` with invite code
2. Login at `/login`
3. Dashboard: create project with Chinese script
4. Characters: add 2 characters with images
5. Workspace: generate storyboard (Step 1)
6. Edit scene descriptions, select characters
7. Generate scene images (Step 2) for multiple scenes in parallel
8. Continue through Steps 3-5
9. Switch themes, switch languages
10. Verify all statuses update correctly
11. Verify locked cards work
12. Verify toast notifications appear

- [ ] **Step 3: Update README.md**

Add a "Web UI" section to README with:
- Quick start instructions (install deps, run backend, run frontend)
- Environment variables (`ADMIN_INVITE_CODE`, `JWT_SECRET_KEY`)
- Available features
- Screenshots placeholder

- [ ] **Step 4: Commit**

```bash
git add README.md .gitignore
git commit -m "docs: update README with web UI setup instructions"
```
