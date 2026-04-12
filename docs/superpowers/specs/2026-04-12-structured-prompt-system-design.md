# Structured Prompt System Design Spec

## Overview

Replace the current flat-text prompt pipeline with a structured JSON prompt system. Add category-based knowledge management, interactive brainstorm sessions, and a provider-agnostic LLM abstraction layer. This is the core intelligence of the product — enabling consistent, high-quality AI-generated short drama content that improves with use.

## Core Concepts

### Category

A category represents a content series or brand (e.g., "Fruit People", "Animal Manga"). Each category has its own characters, visual style, and knowledge base.

- User-created and managed
- Contains: name, description, character library, visual style definition, knowledge base
- A project belongs to exactly one category
- When creating a new category with no prior data, the system bootstraps knowledge from the first video project's brainstorm session and generation outputs

### Knowledge Base (per category, three-layer)

**Layer 1 — Core (always included in every LLM request, ≤2000 tokens)**
- Character profiles (appearance, personality, name)
- Visual style definition (3D Pixar, 2D anime, etc.)
- Fixed rules (aspect ratio, camera preferences, narrative conventions)

**Layer 2 — Experience (selectively included based on relevance)**
- Effective prompt fragments from past projects
- User corrections and preferences ("no overhead shots", "keep dialogue short")
- Established scene-handling patterns for this category
- Before each LLM call, the system evaluates which Layer 2 entries are relevant to the current task and includes only those

**Layer 3 — History (never sent to LLM, stored for reference)**
- Full generation records from past projects
- Superseded preferences
- Expired temporary settings

**Auto-maintenance:**
- Every 10 projects in a category, the system asks the LLM to review Layer 2: promote frequently-used entries to Layer 1, demote unused entries to Layer 3
- Layer 1 has a soft cap of 2000 tokens; when exceeded, the LLM consolidates and compresses entries
- Target per-request context budget: Layer 1 (all) + Layer 2 (selected) ≈ 3000-4000 tokens

### Story Bible (per project)

A compact, curated context object maintained throughout one project's lifecycle. Different from the knowledge base — the Story Bible is project-specific and lives for one video.

- Created during brainstorm session
- Updated after each pipeline step
- Contains: character list for this video, scene sequence summary, visual style notes, continuity details
- Passed to every LLM call during this project's pipeline
- After project completion, the LLM extracts reusable insights and writes them back to the category's knowledge base (Layer 2)

## LLM Abstraction Layer

### Provider Interface

```python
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
        """Multi-turn conversation. If output_schema provided, return structured output."""
        ...
```

### Implementations

- `MiniMaxProvider` — MiniMax M2.7 API (implement first)
- Future: `ClaudeProvider`, `GeminiProvider`, `OpenAIProvider`

### Structured Output

Use the **Instructor** library with Pydantic models. Define the output schema once, Instructor handles the structured output enforcement across providers.

```python
import instructor

# Wraps the provider's client to enforce schema
client = instructor.from_provider(provider_client)
result = client.chat.completions.create(
    response_model=StoryboardScene,  # Pydantic model
    messages=[...],
)
# result is guaranteed to be a valid StoryboardScene instance
```

If MiniMax M2.7 is not directly supported by Instructor, implement a custom adapter that sends the Pydantic schema as a JSON schema instruction in the system prompt and validates the response.

## Pydantic Output Schemas

### Step 0: Brainstorm → ProjectBrief

```python
class CharacterBrief(BaseModel):
    name: str
    type: str                    # e.g., "strawberry humanoid"
    gender: str
    personality: str
    appearance_notes: str        # visual description for image generation
    voice_direction: str | None  # e.g., "cheerful, soft, 25yo American English"

class ProjectBrief(BaseModel):
    title: str
    category_id: str
    synopsis: str                # 2-3 sentence summary
    characters: list[CharacterBrief]
    visual_style: str            # e.g., "3D Pixar-style, cinematic lighting"
    mood: str                    # overall mood/tone
    target_scene_count: int
    reference_summary: str       # LLM's summary of uploaded reference material
    user_notes: str              # user's adaptation notes
```

### Step 1: Script → Storyboard Scenes

```python
class SceneCharacter(BaseModel):
    name: str
    expression: str              # e.g., "angry, frustrated"
    pose: str                    # e.g., "sitting on couch, holding controller"
    clothing: str | None

class StoryboardScene(BaseModel):
    scene_id: int
    description: str             # what happens in this scene
    camera: str                  # e.g., "medium shot inside car", "tight close-up"
    setting: str                 # environment description
    mood: str                    # scene-specific mood
    characters: list[SceneCharacter]
    duration_hint: float         # suggested duration in seconds
    transition: str | None       # e.g., "cut", "fade", "dissolve"

class Storyboard(BaseModel):
    scenes: list[StoryboardScene]
```

### Step 2: Scene → Image Prompt

```python
class ImageComposition(BaseModel):
    camera: str                  # e.g., "framed through TV screen"
    angle: str                   # e.g., "eye-level, slightly wide"
    focus: str                   # e.g., "apple-headed gamer and shocked businesswoman"

class ImageCharacterDetail(BaseModel):
    name: str
    head: str                    # for fruit/animal characters
    expression: str
    clothing: str
    pose: str

class ImagePrompt(BaseModel):
    scene_id: int
    prompt: str                  # full English prompt for image generation API
    style: str                   # e.g., "3D animated, Pixar-style, cinematic lighting"
    composition: ImageComposition
    characters: list[ImageCharacterDetail]
    negative_prompt: str
```

### Step 3: Scene → Dialogue

```python
class DialogueLine(BaseModel):
    character: str               # character name or "_narration"
    text: str                    # the spoken line
    emotion: str                 # e.g., "angry", "whispering"
    voice_direction: str | None  # e.g., "shouting, fast pace"

class SceneDialogue(BaseModel):
    scene_id: int
    lines: list[DialogueLine]
```

### Step 4: Scene → Video Prompt

```python
class VideoPrompt(BaseModel):
    scene_id: int
    prompt: str                  # full English prompt for video generation API
    camera_movement: str         # e.g., "slow zoom in", "tracking shot left"
    duration_seconds: float
    aspect_ratio: str            # "9:16"
    style_notes: str             # additional style guidance
```

## Interactive Brainstorm Session

### Flow

1. User creates a new project, selects a category (or creates one)
2. User enters the brainstorm page
3. User uploads reference screenshots + pastes dialogue text (+ optional adaptation notes)
4. System sends reference material to LLM with category knowledge base context
5. LLM asks clarifying questions one at a time, using clickable options where possible
6. User answers by clicking options or typing free text
7. User can click "Generate Storyboard" at any point to skip remaining questions
8. System compiles all answers + reference analysis into a ProjectBrief
9. ProjectBrief feeds into Step 1 (storyboard generation)
10. User can return to brainstorm from any later step to add more context and regenerate

### Question Design

Questions fall into two categories:

**Option-based (clickable buttons, single or multi-select):**
- Visual style: `[3D Pixar] [2D Anime] [Realistic CG] [Comic/Manga] [Cyberpunk] [+ Custom]`
- Scene mood: `[Tense] [Funny] [Romantic] [Dramatic] [Mysterious] [Action]`
- Camera preferences: `[Close-ups] [Wide shots] [Dynamic/Moving] [Static/Stable]`
- Character expressions: `[Happy] [Angry] [Sad] [Shocked] [Neutral] [Scheming]`
- Pacing: `[Fast/Action] [Medium] [Slow/Dramatic]`

**Free-text (when options can't cover it):**
- Character names
- Adaptation notes ("change the ending to...")
- Special instructions

**Smart question selection:**
- System loads category knowledge base before asking questions
- Questions whose answers are already in the knowledge base are skipped
- System says "Based on your Fruit People series, I'll use 3D Pixar style and your existing characters. Anything different for this video?" instead of re-asking everything
- Only asks what's new or unclear from the reference material

### Backend: Brainstorm Session

The brainstorm session is a multi-turn conversation stored on the server:

```python
class BrainstormMessage(BaseModel):
    role: str                    # "system", "user", "assistant"
    content: str
    options: list[str] | None    # clickable options for the user (assistant messages only)
    selected: str | None         # user's selection (user messages only)
    images: list[str] | None     # uploaded image URLs (user messages only)

class BrainstormSession(BaseModel):
    project_id: str
    messages: list[BrainstormMessage]
    status: str                  # "active", "completed"
    project_brief: ProjectBrief | None  # generated when user clicks "generate storyboard"
```

API endpoints:
- `POST /api/projects/:id/brainstorm/start` — initialize session, send reference material, get first question
- `POST /api/projects/:id/brainstorm/reply` — send user's answer, get next question
- `POST /api/projects/:id/brainstorm/generate` — end session, compile ProjectBrief, trigger storyboard generation
- `GET /api/projects/:id/brainstorm` — get current session state (for page reload)

## Category & Knowledge Base Management

### API Endpoints

**Categories:**
- `GET /api/categories` — list user's categories
- `POST /api/categories` — create category (name, description)
- `PUT /api/categories/:id` — update category
- `DELETE /api/categories/:id` — delete category
- `GET /api/categories/:id/knowledge` — view knowledge base summary (layer stats, last review date)

**Knowledge Base (auto-managed, minimal manual control):**
- `GET /api/categories/:id/knowledge/core` — view Layer 1 contents
- `POST /api/categories/:id/knowledge/review` — trigger manual LLM review/cleanup

### Data Model

```json
{
  "id": "uuid",
  "user_id": "uuid",
  "name": "Fruit People Series",
  "description": "3D animated fruit-headed humanoid characters in daily life situations",
  "knowledge_base": {
    "core": {
      "characters": [...],
      "visual_style": "...",
      "rules": [...],
      "token_estimate": 1200
    },
    "experience": [
      {
        "id": "uuid",
        "content": "For romantic scenes, use warm orange backlighting",
        "relevance_tags": ["romantic", "lighting"],
        "use_count": 5,
        "last_used": "ISO timestamp",
        "created_from_project": "uuid"
      }
    ],
    "last_review": "ISO timestamp",
    "projects_since_review": 3
  },
  "created_at": "ISO timestamp"
}
```

## Pipeline Context Assembly

For each LLM call in the pipeline, the context is assembled as:

```
System Prompt:
  - Role instruction (e.g., "You are a storyboard director...")
  - Output schema description (from Pydantic model)
  - Category knowledge base: Layer 1 (all) + Layer 2 (relevant entries)

User Prompt:
  - Story Bible (project-specific context)
  - Step-specific input (e.g., scene description for image prompt generation)
  - Previous step outputs (as needed)
```

Target total context per request: 4000-6000 tokens (knowledge) + task-specific content.

## Updated Page Flow

```
Dashboard → 创建项目(选类别) → 引导对话(Brainstorm) → 角色管理 → 工作台(5步)
               ↑                    ↑                              |
               |                    └──────── 可随时返回 ──────────┘
           类别管理页
```

### New Pages

- **Category Management** (`/categories`) — category CRUD, knowledge base summary view
- **Brainstorm Session** (`/project/:id/brainstorm`) — upload area + chat interface with clickable options

### Modified Pages

- **Dashboard** — project creation now requires selecting a category
- **Workspace** — each step uses LLM with structured output + Story Bible context

## Out of Scope

- Video file auto-extraction (screenshots/subtitles from video files)
- Multiple LLM providers running simultaneously for comparison
- Knowledge base manual editing UI (first version is LLM-auto-managed only)
- Prompt caching optimization (implement when switching to Claude/Gemini)
- Fine-tuning or custom model training
