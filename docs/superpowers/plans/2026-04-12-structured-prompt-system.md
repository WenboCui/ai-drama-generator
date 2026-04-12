# Structured Prompt System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the flat-text prompt pipeline with structured JSON outputs, add category-based knowledge management, interactive brainstorm sessions, and a provider-agnostic LLM abstraction layer.

**Architecture:** LLM Provider interface wraps MiniMax (and future providers). Each pipeline step uses Pydantic schemas to define expected output. Categories own knowledge bases that accumulate across projects. Brainstorm sessions use multi-turn LLM chat to gather project requirements before generation. Story Bible carries project-specific context through the pipeline.

**Tech Stack:** FastAPI, Pydantic v2, Instructor library (or manual schema enforcement for MiniMax), React, TypeScript

**Spec:** `docs/superpowers/specs/2026-04-12-structured-prompt-system-design.md`

---

## File Structure

```
server/
├── llm/                                # NEW - LLM abstraction layer
│   ├── __init__.py
│   ├── interface.py                    # LLMProviderInterface ABC
│   ├── minimax_provider.py             # MiniMax M2.7 implementation (mock first)
│   └── schemas.py                      # All Pydantic output schemas
├── categories/                         # NEW - Category management
│   ├── __init__.py
│   ├── models.py                       # Category + KnowledgeBase Pydantic models
│   └── routes.py                       # Category CRUD + knowledge endpoints
├── brainstorm/                         # NEW - Brainstorm session
│   ├── __init__.py
│   ├── models.py                       # BrainstormSession + BrainstormMessage models
│   ├── service.py                      # Session logic (start, reply, generate brief)
│   └── routes.py                       # Brainstorm API endpoints
├── pipeline/                           # NEW - Context assembly
│   ├── __init__.py
│   └── context.py                      # Story Bible + knowledge base context assembly
├── storage/
│   ├── interfaces.py                   # MODIFY - add category methods
│   └── local_data.py                   # MODIFY - implement category storage
├── projects/
│   ├── models.py                       # MODIFY - add category_id to project creation
│   └── routes.py                       # MODIFY - require category_id on create
├── generation/
│   └── routes.py                       # MODIFY - use LLM provider + schemas
├── main.py                             # MODIFY - register new routers
└── deps.py                             # MODIFY - add LLM provider dependency

server_tests/
├── test_llm.py                         # NEW
├── test_categories.py                  # NEW
├── test_brainstorm.py                  # NEW
├── test_pipeline.py                    # NEW

web/src/
├── pages/
│   ├── Categories/                     # NEW - Category management page
│   │   ├── Categories.tsx
│   │   └── Categories.module.css
│   ├── Brainstorm/                     # NEW - Interactive brainstorm page
│   │   ├── Brainstorm.tsx
│   │   └── Brainstorm.module.css
│   └── Dashboard/
│       └── Dashboard.tsx               # MODIFY - category selection on create
├── i18n/
│   ├── zh-CN.ts                        # MODIFY - add new keys
│   └── en.ts                           # MODIFY - add new keys
└── App.tsx                             # MODIFY - add new routes
```

---

## Task 1: Pydantic Output Schemas

**Files:**
- Create: `server/llm/__init__.py`
- Create: `server/llm/schemas.py`
- Test: `server_tests/test_llm.py`

- [ ] **Step 1: Write tests for schema validation**

```python
# server_tests/test_llm.py
from server.llm.schemas import (
    CharacterBrief, ProjectBrief, SceneCharacter, StoryboardScene, Storyboard,
    ImageComposition, ImageCharacterDetail, ImagePrompt,
    DialogueLine, SceneDialogue, VideoPrompt,
)


class TestSchemas:
    def test_project_brief(self):
        brief = ProjectBrief(
            title="Fruit War",
            category_id="cat-123",
            synopsis="Apple man fights banana man over the last sandwich.",
            characters=[CharacterBrief(
                name="Apple Man",
                type="apple humanoid",
                gender="male",
                personality="hot-headed, competitive",
                appearance_notes="Red apple head, green hoodie, sneakers",
                voice_direction="young male, energetic",
            )],
            visual_style="3D Pixar-style, cinematic lighting",
            mood="comedy, action",
            target_scene_count=6,
            reference_summary="Reference shows two characters arguing in a kitchen",
            user_notes="Make it funnier than the original",
        )
        assert brief.title == "Fruit War"
        assert len(brief.characters) == 1
        assert brief.characters[0].name == "Apple Man"

    def test_storyboard_scene(self):
        scene = StoryboardScene(
            scene_id=1,
            description="Apple Man enters the kitchen and sees the last sandwich",
            camera="medium shot, eye level",
            setting="modern kitchen, bright lighting",
            mood="tense, comedic",
            characters=[SceneCharacter(
                name="Apple Man",
                expression="shocked, hungry",
                pose="standing in doorway, pointing at sandwich",
                clothing="green hoodie",
            )],
            duration_hint=4.0,
            transition="cut",
        )
        assert scene.scene_id == 1
        assert len(scene.characters) == 1

    def test_image_prompt(self):
        prompt = ImagePrompt(
            scene_id=1,
            prompt="A stylized 3D animated apple-headed man in a modern kitchen...",
            style="3D Pixar-style, cinematic lighting",
            composition=ImageComposition(
                camera="medium shot",
                angle="eye-level",
                focus="apple man and sandwich",
            ),
            characters=[ImageCharacterDetail(
                name="Apple Man",
                head="red apple",
                expression="shocked",
                clothing="green hoodie",
                pose="standing, pointing",
            )],
            negative_prompt="low quality, blurry, distorted",
        )
        assert prompt.scene_id == 1

    def test_scene_dialogue(self):
        dialogue = SceneDialogue(
            scene_id=1,
            lines=[
                DialogueLine(character="Apple Man", text="That sandwich is MINE!", emotion="angry", voice_direction="shouting"),
                DialogueLine(character="_narration", text="The kitchen fell silent.", emotion="neutral", voice_direction=None),
            ],
        )
        assert len(dialogue.lines) == 2

    def test_video_prompt(self):
        vp = VideoPrompt(
            scene_id=1,
            prompt="A 3D animated apple-headed man rushes toward a sandwich...",
            camera_movement="slow zoom in",
            duration_seconds=4.5,
            aspect_ratio="9:16",
            style_notes="cinematic lighting, smooth motion",
        )
        assert vp.aspect_ratio == "9:16"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `source .venv/bin/activate && python -m pytest server_tests/test_llm.py -v`
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: Implement schemas**

```python
# server/llm/__init__.py
```

```python
# server/llm/schemas.py
"""Pydantic output schemas for each pipeline step."""
from pydantic import BaseModel


# --- Step 0: Brainstorm → ProjectBrief ---

class CharacterBrief(BaseModel):
    name: str
    type: str
    gender: str
    personality: str
    appearance_notes: str
    voice_direction: str | None = None


class ProjectBrief(BaseModel):
    title: str
    category_id: str
    synopsis: str
    characters: list[CharacterBrief]
    visual_style: str
    mood: str
    target_scene_count: int
    reference_summary: str
    user_notes: str


# --- Step 1: Script → Storyboard ---

class SceneCharacter(BaseModel):
    name: str
    expression: str
    pose: str
    clothing: str | None = None


class StoryboardScene(BaseModel):
    scene_id: int
    description: str
    camera: str
    setting: str
    mood: str
    characters: list[SceneCharacter]
    duration_hint: float
    transition: str | None = None


class Storyboard(BaseModel):
    scenes: list[StoryboardScene]


# --- Step 2: Scene → Image Prompt ---

class ImageComposition(BaseModel):
    camera: str
    angle: str
    focus: str


class ImageCharacterDetail(BaseModel):
    name: str
    head: str
    expression: str
    clothing: str
    pose: str


class ImagePrompt(BaseModel):
    scene_id: int
    prompt: str
    style: str
    composition: ImageComposition
    characters: list[ImageCharacterDetail]
    negative_prompt: str


# --- Step 3: Scene → Dialogue ---

class DialogueLine(BaseModel):
    character: str
    text: str
    emotion: str
    voice_direction: str | None = None


class SceneDialogue(BaseModel):
    scene_id: int
    lines: list[DialogueLine]


# --- Step 4: Scene → Video Prompt ---

class VideoPrompt(BaseModel):
    scene_id: int
    prompt: str
    camera_movement: str
    duration_seconds: float
    aspect_ratio: str = "9:16"
    style_notes: str
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest server_tests/test_llm.py -v`
Expected: All 5 PASS

- [ ] **Step 5: Commit**

```bash
git add server/llm/ server_tests/test_llm.py
git commit -m "feat: add Pydantic output schemas for all pipeline steps"
```

---

## Task 2: LLM Provider Interface + MiniMax Mock Provider

**Files:**
- Create: `server/llm/interface.py`
- Create: `server/llm/minimax_provider.py`
- Test: `server_tests/test_llm.py` (append)

- [ ] **Step 1: Write tests for LLM provider**

Append to `server_tests/test_llm.py`:

```python
from server.llm.interface import LLMProviderInterface
from server.llm.minimax_provider import MiniMaxProvider
from server.llm.schemas import Storyboard, StoryboardScene, SceneCharacter


class TestMiniMaxProvider:
    def test_implements_interface(self):
        provider = MiniMaxProvider(api_key="MOCK")
        assert isinstance(provider, LLMProviderInterface)

    def test_generate_returns_schema(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.generate(
            system_prompt="You are a storyboard director.",
            user_prompt="Create a 3-scene storyboard about fruit people fighting.",
            output_schema=Storyboard,
        )
        assert isinstance(result, Storyboard)
        assert len(result.scenes) > 0
        assert isinstance(result.scenes[0], StoryboardScene)

    def test_chat_returns_string(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.chat(
            system_prompt="You are a helpful assistant.",
            messages=[{"role": "user", "content": "What style should I use?"}],
        )
        assert isinstance(result, str)
        assert len(result) > 0

    def test_chat_with_schema_returns_model(self):
        provider = MiniMaxProvider(api_key="MOCK")
        result = provider.chat(
            system_prompt="You are a storyboard director.",
            messages=[{"role": "user", "content": "Create a storyboard."}],
            output_schema=Storyboard,
        )
        assert isinstance(result, Storyboard)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest server_tests/test_llm.py::TestMiniMaxProvider -v`
Expected: FAIL

- [ ] **Step 3: Write LLM provider interface**

```python
# server/llm/interface.py
from abc import ABC, abstractmethod
from pydantic import BaseModel


class LLMProviderInterface(ABC):
    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[BaseModel],
        images: list[bytes] | None = None,
    ) -> BaseModel:
        """Call LLM and return structured output conforming to output_schema."""
        ...

    @abstractmethod
    def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        output_schema: type[BaseModel] | None = None,
        images: list[bytes] | None = None,
    ) -> str | BaseModel:
        """Multi-turn conversation. Returns string if no schema, BaseModel if schema provided."""
        ...
```

- [ ] **Step 4: Write MiniMax mock provider**

```python
# server/llm/minimax_provider.py
"""MiniMax M2.7 LLM provider. Mock mode returns placeholder data."""
import json
from pydantic import BaseModel

from server.llm.interface import LLMProviderInterface
from server.llm.schemas import (
    Storyboard, StoryboardScene, SceneCharacter,
    ImagePrompt, ImageComposition, ImageCharacterDetail,
    SceneDialogue, DialogueLine,
    VideoPrompt,
    ProjectBrief, CharacterBrief,
)


class MiniMaxProvider(LLMProviderInterface):
    def __init__(self, api_key: str = "MOCK", base_url: str = "https://api.minimax.chat"):
        self.api_key = api_key
        self.base_url = base_url
        self.is_mock = api_key in ("MOCK", "", None)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[BaseModel],
        images: list[bytes] | None = None,
    ) -> BaseModel:
        if self.is_mock:
            return self._mock_generate(output_schema, user_prompt)
        raise NotImplementedError("Real MiniMax API not yet implemented")

    def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        output_schema: type[BaseModel] | None = None,
        images: list[bytes] | None = None,
    ) -> str | BaseModel:
        if self.is_mock:
            if output_schema is not None:
                return self._mock_generate(output_schema, messages[-1].get("content", ""))
            return self._mock_chat_response(messages)
        raise NotImplementedError("Real MiniMax API not yet implemented")

    def _mock_chat_response(self, messages: list[dict]) -> str:
        """Return a mock brainstorm question with options."""
        turn = len([m for m in messages if m.get("role") == "user"])
        questions = [
            "What visual style would you like?\n[3D Pixar] [2D Anime] [Realistic CG] [Comic/Manga]",
            "What's the overall mood?\n[Funny] [Dramatic] [Romantic] [Action] [Tense]",
            "How many scenes do you want?\n[4-6 scenes] [6-8 scenes] [8-10 scenes]",
            "I have enough information to generate the storyboard. Ready to proceed?",
        ]
        idx = min(turn - 1, len(questions) - 1)
        return questions[max(0, idx)]

    def _mock_generate(self, schema: type[BaseModel], prompt: str) -> BaseModel:
        """Return mock structured data matching the requested schema."""
        if schema == Storyboard or schema.__name__ == "Storyboard":
            return Storyboard(scenes=[
                StoryboardScene(
                    scene_id=i,
                    description=f"Mock scene {i}: Characters interact in a dramatic moment.",
                    camera="medium shot" if i % 2 == 1 else "close-up",
                    setting="modern interior, bright lighting",
                    mood="dramatic" if i % 2 == 1 else "comedic",
                    characters=[SceneCharacter(
                        name="Character A", expression="determined", pose="standing", clothing="casual hoodie",
                    )],
                    duration_hint=4.0 + i * 0.5,
                    transition="cut",
                )
                for i in range(1, 5)
            ])
        elif schema == ImagePrompt or schema.__name__ == "ImagePrompt":
            return ImagePrompt(
                scene_id=1,
                prompt="A stylized 3D animated scene with characters in a modern setting...",
                style="3D Pixar-style, cinematic lighting",
                composition=ImageComposition(camera="medium shot", angle="eye-level", focus="main character"),
                characters=[ImageCharacterDetail(name="Character A", head="fruit", expression="happy", clothing="hoodie", pose="standing")],
                negative_prompt="low quality, blurry, distorted",
            )
        elif schema == SceneDialogue or schema.__name__ == "SceneDialogue":
            return SceneDialogue(
                scene_id=1,
                lines=[
                    DialogueLine(character="Character A", text="Mock dialogue line.", emotion="neutral", voice_direction=None),
                    DialogueLine(character="_narration", text="The scene unfolds.", emotion="neutral", voice_direction=None),
                ],
            )
        elif schema == VideoPrompt or schema.__name__ == "VideoPrompt":
            return VideoPrompt(
                scene_id=1,
                prompt="Cinematic scene with smooth camera movement...",
                camera_movement="slow zoom in",
                duration_seconds=5.0,
                aspect_ratio="9:16",
                style_notes="cinematic, smooth motion",
            )
        elif schema == ProjectBrief or schema.__name__ == "ProjectBrief":
            return ProjectBrief(
                title="Mock Project",
                category_id="mock-cat",
                synopsis="A mock synopsis for testing.",
                characters=[CharacterBrief(name="Character A", type="fruit humanoid", gender="male", personality="brave", appearance_notes="round head, bright color", voice_direction=None)],
                visual_style="3D Pixar-style",
                mood="comedy",
                target_scene_count=4,
                reference_summary="Mock reference analysis.",
                user_notes="",
            )
        else:
            raise ValueError(f"No mock data for schema: {schema.__name__}")
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest server_tests/test_llm.py -v`
Expected: All 9 PASS

- [ ] **Step 6: Commit**

```bash
git add server/llm/ server_tests/test_llm.py
git commit -m "feat: add LLM provider interface and MiniMax mock provider"
```

---

## Task 3: Category Backend (Storage + CRUD Routes)

**Files:**
- Modify: `server/storage/interfaces.py`
- Modify: `server/storage/local_data.py`
- Create: `server/categories/__init__.py`
- Create: `server/categories/models.py`
- Create: `server/categories/routes.py`
- Modify: `server/main.py`
- Test: `server_tests/test_categories.py`

- [ ] **Step 1: Write category tests**

```python
# server_tests/test_categories.py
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
        "username": "catuser", "password": "pass", "invite_code": "test-invite-code",
    })
    resp = await client.post("/api/auth/login", json={
        "username": "catuser", "password": "pass",
    })
    return resp.json()["access_token"]


@pytest.mark.anyio
async def test_category_crud(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Create
        resp = await client.post("/api/categories", json={
            "name": "Fruit People", "description": "3D fruit characters",
        }, headers=headers)
        assert resp.status_code == 201
        cat = resp.json()
        assert cat["name"] == "Fruit People"
        cat_id = cat["id"]

        # List
        resp = await client.get("/api/categories", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 1

        # Update
        resp = await client.put(f"/api/categories/{cat_id}", json={
            "name": "Fruit People v2",
        }, headers=headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Fruit People v2"

        # Get knowledge summary
        resp = await client.get(f"/api/categories/{cat_id}/knowledge", headers=headers)
        assert resp.status_code == 200
        assert "core" in resp.json()

        # Delete
        resp = await client.delete(f"/api/categories/{cat_id}", headers=headers)
        assert resp.status_code == 204

        resp = await client.get("/api/categories", headers=headers)
        assert len(resp.json()) == 0


@pytest.mark.anyio
async def test_project_requires_category(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = await get_auth_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Create category first
        resp = await client.post("/api/categories", json={
            "name": "Test Cat", "description": "test",
        }, headers=headers)
        cat_id = resp.json()["id"]

        # Create project with category
        resp = await client.post("/api/projects", json={
            "name": "My Video", "script": "A story", "category_id": cat_id,
        }, headers=headers)
        assert resp.status_code == 201
        assert resp.json()["category_id"] == cat_id
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest server_tests/test_categories.py -v`
Expected: FAIL

- [ ] **Step 3: Add category methods to storage interface**

Add to `server/storage/interfaces.py`:

```python
    # Category operations
    @abstractmethod
    def create_category(self, user_id: str, name: str, description: str) -> dict: ...
    @abstractmethod
    def list_categories(self, user_id: str) -> list[dict]: ...
    @abstractmethod
    def get_category(self, category_id: str) -> dict | None: ...
    @abstractmethod
    def save_category(self, category: dict) -> None: ...
    @abstractmethod
    def delete_category(self, category_id: str) -> None: ...
```

- [ ] **Step 4: Implement category storage in JsonDataStorage**

Add to `server/storage/local_data.py`:

```python
    # In __init__, add:
    self.categories_dir = os.path.join(self.base_dir, "categories")
    os.makedirs(self.categories_dir, exist_ok=True)

    def create_category(self, user_id: str, name: str, description: str) -> dict:
        category = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "name": name,
            "description": description,
            "knowledge_base": {
                "core": {"characters": [], "visual_style": "", "rules": [], "token_estimate": 0},
                "experience": [],
                "last_review": None,
                "projects_since_review": 0,
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.save_category(category)
        return category

    def list_categories(self, user_id: str) -> list[dict]:
        results = []
        for filename in os.listdir(self.categories_dir):
            if not filename.endswith(".json"):
                continue
            filepath = os.path.join(self.categories_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                cat = json.load(f)
            if cat.get("user_id") == user_id:
                results.append(cat)
        return results

    def get_category(self, category_id: str) -> dict | None:
        filepath = os.path.join(self.categories_dir, f"{category_id}.json")
        if not os.path.exists(filepath):
            return None
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_category(self, category: dict) -> None:
        filepath = os.path.join(self.categories_dir, f"{category['id']}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(category, f, indent=2, ensure_ascii=False)

    def delete_category(self, category_id: str) -> None:
        filepath = os.path.join(self.categories_dir, f"{category_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)
```

- [ ] **Step 5: Create category Pydantic models**

```python
# server/categories/__init__.py
```

```python
# server/categories/models.py
from pydantic import BaseModel


class CreateCategoryRequest(BaseModel):
    name: str
    description: str = ""


class UpdateCategoryRequest(BaseModel):
    name: str | None = None
    description: str | None = None
```

- [ ] **Step 6: Create category routes**

```python
# server/categories/routes.py
from fastapi import APIRouter, Depends, HTTPException, status

from server.categories.models import CreateCategoryRequest, UpdateCategoryRequest
from server.deps import get_current_user, get_data_storage
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api/categories", tags=["categories"])


def _get_user_category(category_id: str, user: dict, storage: DataStorageInterface) -> dict:
    cat = storage.get_category(category_id)
    if cat is None or cat.get("user_id") != user["id"]:
        raise HTTPException(status_code=404, detail="Category not found")
    return cat


@router.get("")
def list_categories(
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return storage.list_categories(user["id"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_category(
    req: CreateCategoryRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    return storage.create_category(user["id"], req.name, req.description)


@router.put("/{category_id}")
def update_category(
    category_id: str,
    req: UpdateCategoryRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    cat = _get_user_category(category_id, user, storage)
    if req.name is not None:
        cat["name"] = req.name
    if req.description is not None:
        cat["description"] = req.description
    storage.save_category(cat)
    return cat


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    _get_user_category(category_id, user, storage)
    storage.delete_category(category_id)


@router.get("/{category_id}/knowledge")
def get_knowledge_summary(
    category_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    cat = _get_user_category(category_id, user, storage)
    kb = cat.get("knowledge_base", {})
    return {
        "core": kb.get("core", {}),
        "experience_count": len(kb.get("experience", [])),
        "last_review": kb.get("last_review"),
        "projects_since_review": kb.get("projects_since_review", 0),
    }
```

- [ ] **Step 7: Update project creation to accept category_id**

In `server/projects/models.py`, update `CreateProjectRequest`:

```python
class CreateProjectRequest(BaseModel):
    name: str
    script: str
    category_id: str = ""  # optional for backward compat, empty = no category
```

In `server/projects/routes.py`, update `create_project` to store `category_id`:

```python
@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(req: CreateProjectRequest, user=..., storage=...):
    project = storage.create_project(user["id"], req.name, req.script)
    if req.category_id:
        project["category_id"] = req.category_id
        storage.save_project(project)
    return project
```

- [ ] **Step 8: Register category router in main.py**

Add to `server/main.py`:
```python
from server.categories.routes import router as categories_router
# in create_app():
app.include_router(categories_router)
```

- [ ] **Step 9: Run all tests**

Run: `python -m pytest server_tests/ -v`
Expected: All PASS

- [ ] **Step 10: Commit**

```bash
git add server/categories/ server/storage/ server/projects/ server/main.py server_tests/test_categories.py
git commit -m "feat: add category management with knowledge base storage"
```

---

## Task 4: Brainstorm Session Backend

**Files:**
- Create: `server/brainstorm/__init__.py`
- Create: `server/brainstorm/models.py`
- Create: `server/brainstorm/service.py`
- Create: `server/brainstorm/routes.py`
- Modify: `server/main.py`
- Modify: `server/deps.py`
- Test: `server_tests/test_brainstorm.py`

- [ ] **Step 1: Write brainstorm tests**

```python
# server_tests/test_brainstorm.py
import os
import pytest
from httpx import AsyncClient, ASGITransport
from server.main import create_app

os.environ["ADMIN_INVITE_CODE"] = "test-invite-code"


@pytest.fixture
def app(temp_dir):
    return create_app(data_dir=temp_dir)


async def setup_project_with_category(client: AsyncClient) -> tuple[str, str]:
    """Register, login, create category, create project. Returns (token, project_id)."""
    await client.post("/api/auth/register", json={
        "username": "bsuser", "password": "pass", "invite_code": "test-invite-code",
    })
    resp = await client.post("/api/auth/login", json={"username": "bsuser", "password": "pass"})
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.post("/api/categories", json={"name": "Test Cat", "description": "test"}, headers=headers)
    cat_id = resp.json()["id"]

    resp = await client.post("/api/projects", json={
        "name": "BS Test", "script": "A fruit story", "category_id": cat_id,
    }, headers=headers)
    return token, resp.json()["id"]


@pytest.mark.anyio
async def test_brainstorm_flow(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token, pid = await setup_project_with_category(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Start session
        resp = await client.post(f"/api/projects/{pid}/brainstorm/start", json={
            "reference_text": "Apple man: Hey! That's my sandwich!\nBanana man: Finders keepers!",
        }, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "active"
        assert len(data["messages"]) >= 2  # system + first question

        # Reply
        resp = await client.post(f"/api/projects/{pid}/brainstorm/reply", json={
            "content": "3D Pixar",
        }, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["messages"]) >= 4  # +user reply +assistant question

        # Get session state
        resp = await client.get(f"/api/projects/{pid}/brainstorm", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

        # Generate brief
        resp = await client.post(f"/api/projects/{pid}/brainstorm/generate", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "completed"
        assert data["project_brief"] is not None
        assert data["project_brief"]["title"] is not None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest server_tests/test_brainstorm.py -v`
Expected: FAIL

- [ ] **Step 3: Write brainstorm models**

```python
# server/brainstorm/__init__.py
```

```python
# server/brainstorm/models.py
from pydantic import BaseModel


class StartBrainstormRequest(BaseModel):
    reference_text: str = ""
    adaptation_notes: str = ""
    # images handled via separate upload or multipart


class BrainstormReplyRequest(BaseModel):
    content: str
```

- [ ] **Step 4: Write brainstorm service**

```python
# server/brainstorm/service.py
"""Brainstorm session logic: manages conversation and generates ProjectBrief."""
import uuid
from datetime import datetime, timezone

from server.llm.interface import LLMProviderInterface
from server.llm.schemas import ProjectBrief


def create_session(project: dict, reference_text: str, adaptation_notes: str, llm: LLMProviderInterface, knowledge_context: str) -> dict:
    """Initialize a brainstorm session, get first LLM question."""
    system_prompt = _build_system_prompt(project, knowledge_context)
    user_msg = _build_initial_user_message(reference_text, adaptation_notes)

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_msg},
    ]

    assistant_reply = llm.chat(
        system_prompt=system_prompt,
        messages=[{"role": "user", "content": user_msg}],
    )

    messages.append({"role": "assistant", "content": assistant_reply})

    return {
        "id": str(uuid.uuid4()),
        "project_id": project["id"],
        "messages": messages,
        "status": "active",
        "project_brief": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def add_reply(session: dict, user_content: str, llm: LLMProviderInterface) -> dict:
    """Add user reply and get next LLM question."""
    session["messages"].append({"role": "user", "content": user_content})

    system_prompt = session["messages"][0]["content"]
    chat_messages = [m for m in session["messages"][1:] if m["role"] != "system"]

    assistant_reply = llm.chat(
        system_prompt=system_prompt,
        messages=chat_messages,
    )

    session["messages"].append({"role": "assistant", "content": assistant_reply})
    return session


def generate_brief(session: dict, llm: LLMProviderInterface, category_id: str) -> dict:
    """End session and generate a ProjectBrief from the conversation."""
    system_prompt = session["messages"][0]["content"]
    chat_messages = [m for m in session["messages"][1:] if m["role"] != "system"]

    chat_messages.append({
        "role": "user",
        "content": "Based on our conversation, generate the final ProjectBrief now.",
    })

    brief = llm.chat(
        system_prompt=system_prompt,
        messages=chat_messages,
        output_schema=ProjectBrief,
    )

    # Override category_id from the actual project
    if isinstance(brief, ProjectBrief):
        brief_dict = brief.model_dump()
        brief_dict["category_id"] = category_id
        session["project_brief"] = brief_dict
    else:
        session["project_brief"] = {"error": "Failed to generate brief"}

    session["status"] = "completed"
    return session


def _build_system_prompt(project: dict, knowledge_context: str) -> str:
    parts = [
        "You are an AI drama production assistant helping plan a short video.",
        "Ask clarifying questions one at a time to understand the project.",
        "When offering choices, format them as clickable options: [Option A] [Option B] [Option C]",
        "Focus on: visual style, mood, character details, pacing, scene count.",
        "Skip questions whose answers are already known from the knowledge base context below.",
    ]
    if knowledge_context:
        parts.append(f"\nKnowledge base context:\n{knowledge_context}")
    if project.get("original_script"):
        parts.append(f"\nProject script:\n{project['original_script'][:500]}")
    return "\n".join(parts)


def _build_initial_user_message(reference_text: str, adaptation_notes: str) -> str:
    parts = ["I want to create a new short drama video."]
    if reference_text:
        parts.append(f"\nHere's reference material (dialogue/transcript):\n{reference_text}")
    if adaptation_notes:
        parts.append(f"\nMy adaptation notes:\n{adaptation_notes}")
    parts.append("\nPlease start asking me questions to help plan this video.")
    return "\n".join(parts)
```

- [ ] **Step 5: Write brainstorm routes**

```python
# server/brainstorm/routes.py
from fastapi import APIRouter, Depends, HTTPException

from server.brainstorm.models import StartBrainstormRequest, BrainstormReplyRequest
from server.brainstorm.service import create_session, add_reply, generate_brief
from server.deps import get_current_user, get_data_storage, get_llm_provider
from server.llm.interface import LLMProviderInterface
from server.storage.interfaces import DataStorageInterface

router = APIRouter(prefix="/api/projects/{project_id}/brainstorm", tags=["brainstorm"])


def _get_user_project(project_id: str, user: dict, storage: DataStorageInterface) -> dict:
    project = storage.get_project(project_id)
    if project is None or project.get("user_id") != user["id"]:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _get_knowledge_context(project: dict, storage: DataStorageInterface) -> str:
    """Get knowledge base core layer as text context."""
    cat_id = project.get("category_id", "")
    if not cat_id:
        return ""
    cat = storage.get_category(cat_id)
    if not cat:
        return ""
    kb = cat.get("knowledge_base", {})
    core = kb.get("core", {})
    parts = []
    if core.get("visual_style"):
        parts.append(f"Visual style: {core['visual_style']}")
    if core.get("characters"):
        chars = ", ".join(c.get("name", "?") for c in core["characters"])
        parts.append(f"Known characters: {chars}")
    if core.get("rules"):
        parts.append(f"Rules: {'; '.join(core['rules'])}")
    return "\n".join(parts)


@router.post("/start")
def start_brainstorm(
    project_id: str,
    req: StartBrainstormRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)
    knowledge_context = _get_knowledge_context(project, storage)

    session = create_session(project, req.reference_text, req.adaptation_notes, llm, knowledge_context)

    # Store session in project
    project["brainstorm_session"] = session
    storage.save_project(project)
    return session


@router.post("/reply")
def reply_brainstorm(
    project_id: str,
    req: BrainstormReplyRequest,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)
    session = project.get("brainstorm_session")
    if not session or session["status"] != "active":
        raise HTTPException(status_code=400, detail="No active brainstorm session")

    session = add_reply(session, req.content, llm)
    project["brainstorm_session"] = session
    storage.save_project(project)
    return session


@router.post("/generate")
def generate_brainstorm(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)
    session = project.get("brainstorm_session")
    if not session:
        raise HTTPException(status_code=400, detail="No brainstorm session")

    category_id = project.get("category_id", "")
    session = generate_brief(session, llm, category_id)
    project["brainstorm_session"] = session
    storage.save_project(project)
    return session


@router.get("")
def get_brainstorm(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
):
    project = _get_user_project(project_id, user, storage)
    session = project.get("brainstorm_session")
    if not session:
        return {"status": "none", "messages": [], "project_brief": None}
    return session
```

- [ ] **Step 6: Add LLM provider to deps.py**

Add to `server/deps.py`:

```python
from server.llm.interface import LLMProviderInterface
from server.llm.minimax_provider import MiniMaxProvider

_llm_provider: LLMProviderInterface | None = None

def init_llm(provider: LLMProviderInterface) -> None:
    global _llm_provider
    _llm_provider = provider

def get_llm_provider() -> LLMProviderInterface:
    assert _llm_provider is not None
    return _llm_provider
```

Update `init_storage` or add separate call in `create_app`.

- [ ] **Step 7: Register brainstorm router and init LLM in main.py**

Add to `server/main.py`:
```python
from server.brainstorm.routes import router as brainstorm_router
from server.deps import init_llm
from server.llm.minimax_provider import MiniMaxProvider

# in create_app():
app.include_router(brainstorm_router)
init_llm(MiniMaxProvider(api_key="MOCK"))
```

- [ ] **Step 8: Run all tests**

Run: `python -m pytest server_tests/ -v`
Expected: All PASS

- [ ] **Step 9: Commit**

```bash
git add server/brainstorm/ server/deps.py server/main.py server_tests/test_brainstorm.py
git commit -m "feat: add brainstorm session with interactive LLM conversation"
```

---

## Task 5: Pipeline Context Assembly (Story Bible)

**Files:**
- Create: `server/pipeline/__init__.py`
- Create: `server/pipeline/context.py`
- Modify: `server/generation/routes.py`
- Test: `server_tests/test_pipeline.py`

- [ ] **Step 1: Write pipeline context tests**

```python
# server_tests/test_pipeline.py
from server.pipeline.context import build_story_bible, assemble_context, extract_knowledge_updates
from server.llm.schemas import StoryboardScene, SceneCharacter


class TestStoryBible:
    def test_build_from_project_brief(self):
        project = {
            "brainstorm_session": {
                "project_brief": {
                    "title": "Fruit War",
                    "synopsis": "Apple fights banana",
                    "characters": [{"name": "Apple Man", "type": "apple humanoid", "appearance_notes": "red apple head"}],
                    "visual_style": "3D Pixar",
                    "mood": "comedy",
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
            "brainstorm_session": {"project_brief": {"title": "Test", "synopsis": "Test story", "characters": [], "visual_style": "anime", "mood": "drama"}},
            "scenes": [
                {"scene_number": 1, "step1": {"status": "completed", "shot_description": "Opening scene in kitchen"}},
                {"scene_number": 2, "step1": {"status": "completed", "shot_description": "Fight begins"}},
            ],
        }
        bible = build_story_bible(project)
        assert "Opening scene" in bible
        assert "Fight begins" in bible


class TestContextAssembly:
    def test_assemble_for_step(self):
        story_bible = "Title: Test\nStyle: anime"
        knowledge_context = "Characters: Apple Man"
        step_input = "Generate image prompt for scene 1"

        result = assemble_context(
            role="You are an image prompt generator.",
            story_bible=story_bible,
            knowledge_context=knowledge_context,
            step_input=step_input,
        )
        assert "system_prompt" in result
        assert "user_prompt" in result
        assert "anime" in result["user_prompt"]
        assert "image prompt" in result["user_prompt"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest server_tests/test_pipeline.py -v`
Expected: FAIL

- [ ] **Step 3: Implement pipeline context**

```python
# server/pipeline/__init__.py
```

```python
# server/pipeline/context.py
"""Story Bible and context assembly for LLM pipeline calls."""


def build_story_bible(project: dict) -> str:
    """Build a compact Story Bible string from project state."""
    parts = []

    # From brainstorm brief
    session = project.get("brainstorm_session", {})
    brief = session.get("project_brief") if session else None
    if brief:
        parts.append(f"Title: {brief.get('title', 'Untitled')}")
        parts.append(f"Synopsis: {brief.get('synopsis', '')}")
        parts.append(f"Visual Style: {brief.get('visual_style', '')}")
        parts.append(f"Mood: {brief.get('mood', '')}")
        if brief.get("characters"):
            chars = []
            for c in brief["characters"]:
                char_desc = f"{c.get('name', '?')} ({c.get('type', '?')})"
                if c.get("appearance_notes"):
                    char_desc += f" - {c['appearance_notes']}"
                chars.append(char_desc)
            parts.append(f"Characters: {'; '.join(chars)}")
        if brief.get("user_notes"):
            parts.append(f"User notes: {brief['user_notes']}")

    # From completed scenes (compact summary)
    scenes = project.get("scenes", [])
    if scenes:
        scene_summaries = []
        for s in scenes:
            step1 = s.get("step1", {})
            if step1.get("status") == "completed" and step1.get("shot_description"):
                scene_summaries.append(f"Scene {s['scene_number']}: {step1['shot_description'][:100]}")
        if scene_summaries:
            parts.append(f"Scene summaries:\n" + "\n".join(scene_summaries))

    return "\n".join(parts) if parts else "No project context yet."


def assemble_context(
    role: str,
    story_bible: str,
    knowledge_context: str,
    step_input: str,
) -> dict:
    """Assemble system_prompt and user_prompt for an LLM call."""
    system_parts = [role]
    if knowledge_context:
        system_parts.append(f"\nCategory knowledge:\n{knowledge_context}")

    user_parts = []
    if story_bible:
        user_parts.append(f"Project context:\n{story_bible}")
    user_parts.append(f"\nTask:\n{step_input}")

    return {
        "system_prompt": "\n".join(system_parts),
        "user_prompt": "\n".join(user_parts),
    }


def extract_knowledge_updates(project: dict) -> list[dict]:
    """Extract reusable insights from a completed project for the knowledge base.
    Returns a list of experience entries to add to Layer 2."""
    updates = []
    brief = (project.get("brainstorm_session") or {}).get("project_brief")
    if brief and brief.get("visual_style"):
        updates.append({
            "content": f"Visual style used: {brief['visual_style']}",
            "relevance_tags": ["style", "visual"],
        })
    return updates
```

- [ ] **Step 4: Update generation routes to use structured pipeline**

Modify `server/generation/routes.py` to import and use the context assembly for step1 generation. Keep the mock behavior but route through the new LLM provider:

In `generate_storyboard`, replace the direct `analyze_script` call:

```python
from server.deps import get_llm_provider
from server.llm.interface import LLMProviderInterface
from server.llm.schemas import Storyboard
from server.pipeline.context import build_story_bible, assemble_context

@router.post("/projects/{project_id}/generate/step1")
def generate_storyboard(
    project_id: str,
    user: dict = Depends(get_current_user),
    storage: DataStorageInterface = Depends(get_data_storage),
    llm: LLMProviderInterface = Depends(get_llm_provider),
):
    project = _get_user_project(project_id, user, storage)

    # Build context
    story_bible = build_story_bible(project)
    knowledge_context = _get_knowledge_context(project, storage)
    ctx = assemble_context(
        role="You are a professional storyboard director for short drama videos.",
        story_bible=story_bible,
        knowledge_context=knowledge_context,
        step_input=f"Create a storyboard from this script:\n{project.get('original_script', '')}",
    )

    # Generate via LLM provider
    storyboard = llm.generate(
        system_prompt=ctx["system_prompt"],
        user_prompt=ctx["user_prompt"],
        output_schema=Storyboard,
    )

    # Convert to scene format
    scenes = []
    for sb_scene in storyboard.scenes:
        scene = {
            "scene_number": sb_scene.scene_id,
            "step1": {
                "status": "completed",
                "shot_description": sb_scene.description,
                "characters_in_shot": [c.name for c in sb_scene.characters],
                "setting": sb_scene.setting,
                "mood": sb_scene.mood,
                "camera": sb_scene.camera,
                "image_prompt": "",
                "negative_prompt": "",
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
```

Add the `_get_knowledge_context` helper (same as in brainstorm routes — or extract to a shared util later).

- [ ] **Step 5: Run all tests**

Run: `python -m pytest server_tests/ -v`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add server/pipeline/ server/generation/ server_tests/test_pipeline.py
git commit -m "feat: add Story Bible context assembly and structured generation pipeline"
```

---

## Task 6: Category Management Frontend Page

**Files:**
- Create: `web/src/pages/Categories/Categories.tsx`
- Create: `web/src/pages/Categories/Categories.module.css`
- Modify: `web/src/App.tsx`
- Modify: `web/src/i18n/zh-CN.ts`
- Modify: `web/src/i18n/en.ts`

- [ ] **Step 1: Add i18n keys**

Add to both `zh-CN.ts` and `en.ts`:
```
categories_title: '类别管理' / 'Categories'
create_category: '创建类别' / 'Create Category'
category_name: '类别名称' / 'Category Name'
delete_category: '删除类别' / 'Delete Category'
no_categories: '暂无类别，点击上方按钮创建' / 'No categories yet.'
knowledge_summary: '知识库概览' / 'Knowledge Base Summary'
experience_entries: '经验条目' / 'Experience Entries'
last_review: '上次审查' / 'Last Review'
select_category: '选择类别' / 'Select Category'
brainstorm: '创意引导' / 'Brainstorm'
start_brainstorm: '开始引导对话' / 'Start Brainstorm'
generate_storyboard_btn: '生成分镜' / 'Generate Storyboard'
reference_text: '参考台词文本' / 'Reference Text'
adaptation_notes: '改编笔记' / 'Adaptation Notes'
send: '发送' / 'Send'
```

- [ ] **Step 2: Write Categories page**

Write `web/src/pages/Categories/Categories.tsx`:
- Card grid of categories
- Each card: name, description, experience entry count, "View Knowledge" expandable section
- Create category form: name + description
- Delete with confirmation
- Style matching Dashboard page pattern

- [ ] **Step 3: Write Categories CSS module**

Use the same card grid pattern as Dashboard, with theme variables.

- [ ] **Step 4: Update App.tsx routing**

Add route:
```tsx
import Categories from './pages/Categories/Categories';
// In protected routes:
<Route path="/categories" element={<Categories />} />
```

- [ ] **Step 5: Update Dashboard to show category selection on project create**

Modify `Dashboard.tsx`:
- Fetch categories on mount alongside projects
- Project creation form gets a `<select>` dropdown for category
- If no categories, show a link to `/categories` to create one first

- [ ] **Step 6: Verify build**

Run: `cd web && npm run build`
Expected: Success

- [ ] **Step 7: Commit**

```bash
git add web/src/
git commit -m "feat: add category management page and category selection in dashboard"
```

---

## Task 7: Brainstorm Session Frontend Page

**Files:**
- Create: `web/src/pages/Brainstorm/Brainstorm.tsx`
- Create: `web/src/pages/Brainstorm/Brainstorm.module.css`
- Modify: `web/src/App.tsx`

- [ ] **Step 1: Write Brainstorm page**

Write `web/src/pages/Brainstorm/Brainstorm.tsx`:
- Get `id` from URL params
- On mount: `GET /api/projects/:id/brainstorm` to check existing session
- **Layout**: left side = upload/reference area, right side = chat messages

**Reference area (top or left)**:
- Textarea for reference dialogue text
- Textarea for adaptation notes (optional)
- Image upload area for screenshots (store locally, send on start)
- "Start Brainstorm" button → calls `POST /api/projects/:id/brainstorm/start`

**Chat area**:
- Message bubbles: system messages on left, user messages on right
- Assistant messages: parse `[Option A] [Option B]` patterns into clickable buttons
- Text input at bottom for free-text replies
- "Send" button → calls `POST /api/projects/:id/brainstorm/reply`
- "Generate Storyboard" floating button → calls `POST /api/projects/:id/brainstorm/generate`, then navigates to `/project/:id/characters`

**Option parsing logic:**
```typescript
function parseOptions(text: string): { message: string; options: string[] } {
  const optionRegex = /\[([^\]]+)\]/g;
  const options: string[] = [];
  let match;
  while ((match = optionRegex.exec(text)) !== null) {
    options.push(match[1]);
  }
  const message = text.replace(optionRegex, '').trim();
  return { message, options };
}
```

When user clicks an option button, it sends that option text as the reply content.

- [ ] **Step 2: Write Brainstorm CSS**

```css
.page { display: flex; flex-direction: column; height: calc(100vh - 60px); }
.content { display: flex; flex: 1; overflow: hidden; }
.referencePanel { width: 350px; border-right: 1px solid var(--border-primary); padding: 20px; overflow-y: auto; }
.chatPanel { flex: 1; display: flex; flex-direction: column; }
.messages { flex: 1; overflow-y: auto; padding: 20px; }
.message { margin-bottom: 16px; max-width: 80%; }
.messageUser { margin-left: auto; background: var(--accent-primary); color: var(--text-on-accent); padding: 10px 16px; border-radius: var(--card-radius); }
.messageAssistant { background: var(--bg-card); border: 1px solid var(--border-primary); padding: 10px 16px; border-radius: var(--card-radius); }
.options { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.optionBtn { /* styled like chip buttons */ }
.inputBar { padding: 16px 20px; border-top: 1px solid var(--border-primary); display: flex; gap: 8px; }
.generateFloat { position: fixed; bottom: 80px; right: 32px; /* prominent button */ }
```

- [ ] **Step 3: Add route to App.tsx**

```tsx
import Brainstorm from './pages/Brainstorm/Brainstorm';
// In protected routes:
<Route path="/project/:id/brainstorm" element={<Brainstorm />} />
```

- [ ] **Step 4: Update page flow navigation**

In Dashboard, when creating a project → navigate to `/project/${id}/brainstorm` instead of `/project/${id}/characters`.

In Characters page, add a "Back to Brainstorm" link.

In Brainstorm page, "Generate Storyboard" navigates to `/project/${id}/characters` (then to workspace).

- [ ] **Step 5: Verify build**

Run: `cd web && npm run build`
Expected: Success

- [ ] **Step 6: Commit**

```bash
git add web/src/
git commit -m "feat: add brainstorm session page with interactive chat and options"
```

---

## Task 8: Integration Test + Verification

**Files:**
- Modify: `web/src/components/Header/Header.tsx` (add Categories link)

- [ ] **Step 1: Run all backend tests**

Run: `source .venv/bin/activate && python -m pytest server_tests/ -v`
Expected: All PASS

- [ ] **Step 2: Verify frontend build**

Run: `cd web && npm run build`
Expected: Success

- [ ] **Step 3: Add Categories link to Header**

In `Header.tsx`, add a navigation link to `/categories` between the logo and controls.

- [ ] **Step 4: Manual end-to-end test**

Start backend: `ADMIN_INVITE_CODE=test python -m uvicorn server.main:app --port 8000 --reload`
Start frontend: `cd web && npm run dev`

Flow:
1. Register/login
2. Go to `/categories` → create "Fruit People" category
3. Dashboard → create project with category selected
4. Brainstorm page → enter reference text → start brainstorm
5. Answer 2-3 questions by clicking options
6. Click "Generate Storyboard"
7. Characters page → add characters
8. Workspace → verify storyboard scenes generated with structured data
9. Click through steps, verify edit drawer works

- [ ] **Step 5: Commit**

```bash
git add web/src/
git commit -m "feat: add categories link to header, complete structured prompt integration"
```
