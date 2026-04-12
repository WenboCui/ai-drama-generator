# AI Drama Generator - Web UI Design Spec

## Overview

Add a web-based UI to the existing AI Drama Generator CLI tool. The UI enables users to run the 5-step drama generation pipeline interactively, with full control to review, edit, and regenerate AI outputs at every step. Each scene (shot) operates independently, allowing parallel workflows.

## Tech Stack

- **Frontend**: React 18 + Vite + TypeScript + CSS Modules + React Router DOM (consistent with user's real-estate-system project)
- **Backend**: FastAPI (Python), wrapping the existing step1-5 pipeline logic
- **Storage**: Abstracted behind interfaces; local filesystem + JSON files for now
- **Auth**: JWT token-based, registration requires admin invite code
- **Deployment target**: Vercel (frontend) + Python backend (TBD)
- **i18n**: Chinese / English, user-switchable
- **Theming**: Two themes (Cyberpunk Violet dark, Warm Neutral light), user-switchable

## Theming

Two built-in themes, switchable via a toggle in the header/settings:

**Theme: Cyberpunk Violet (dark, default)**
- Background: near-black (#06050e), cards: dark panels with subtle gradients
- Primary accent: violet (#a75dff), highlight: cyan (#00ffea), selection: pink (#ff32b4)
- Fonts: Orbitron (headings/labels), JetBrains Mono (body/code)
- Effects: dot-grid background, noise grain texture, ambient glow blobs, backdrop-filter blur, corner bracket decorations on cards, neon glow on active elements
- CSS variables for all colors, easy to maintain

**Theme: Warm Neutral (light)**
- Background: warm off-white (#faf9f7), cards: white with warm gray borders
- Primary accent: amber (#d97706), success: green (#059669), fail: red (#dc2626)
- Fonts: system font stack (-apple-system, etc.)
- Clean, minimal, no special effects

Implementation: CSS variables on `:root` / `[data-theme="dark"]` and `[data-theme="light"]`. Theme preference stored in localStorage and synced to user profile.

## Internationalization (i18n)

Support Chinese (zh-CN) and English (en), switchable via a toggle in the header.

- All UI text (labels, buttons, status badges, error messages, placeholders) in both languages
- Language strings stored in `src/i18n/zh-CN.ts` and `src/i18n/en.ts` as flat key-value objects
- React context provides current language and a `t(key)` helper function
- Language preference stored in localStorage and synced to user profile
- Default language: Chinese (zh-CN)

## Pages

### 1. Login / Register (`/login`, `/register`)

- Standard username + password login form
- Registration requires an admin invite code (stored in env var `ADMIN_INVITE_CODE`)
- JWT token returned on login, stored in localStorage, sent as `Authorization: Bearer <token>` header
- Unauthenticated requests redirect to `/login`

### 2. Project Dashboard (`/`)

- Card grid showing all projects for the logged-in user
- Each card: project name, creation date, overall progress summary (e.g., "3/9 scenes at Step 5"), last activity timestamp
- "Create Project" button: input project name + paste/type script text
- Delete project (with confirmation)
- Click card → navigate to character management page

### 3. Character Management (`/project/:id/characters`)

- Card grid of all characters in this project
- Each character card:
  - Name (required) — the name used in the script (e.g., "apple man")
  - Reference images (at least 1, supports multiple) — typically a turnaround sheet
  - Description (optional) — supplementary info about appearance, personality
- Actions: add character, edit, delete, upload/remove images
- "Enter Workspace" button to proceed to the main workspace
- Can return here from workspace at any time

### 4. Workspace (`/project/:id/workspace`)

The core page where all generation work happens.

#### Layout

**Top: Step Progress Bar**
- Horizontal bar: Step 1 (Storyboard) → Step 2 (Scene Images) → Step 3 (Dialogue) → Step 4 (Video Prompts) → Step 5 (Video)
- Acts as a view filter — clicking a step shows all scenes' status at that step
- Visual indicator of how many scenes have completed each step

**Main: Scene Card Grid**
- One card per scene/shot
- Card content varies by current step view:
  - Step 1: scene number + text snippet of scene description
  - Step 2: scene number + thumbnail of generated image (or placeholder)
  - Step 3: scene number + dialogue preview
  - Step 4: scene number + video prompt preview
  - Step 5: scene number + video thumbnail
- Status badge on each card:
  - `Not Started` — step hasn't been triggered
  - `In Progress` — generation running
  - `Completed` — output ready for review
  - `Failed` — generation failed, can retry
  - `Locked` (greyed out) — previous step not yet completed; clicking shows "Complete Step X first" and offers to jump back

**Click Card → Edit Panel (slide-in drawer from right side)**

Contents depend on the current step:

| Step | Edit Panel Contents |
|------|-------------------|
| Step 1: Storyboard | Editable textarea for scene description. Character multi-select checkboxes (from project's character list). "Regenerate Description" button. |
| Step 2: Scene Image | Scene description (editable). Reference image upload area (character images, scene images — all optional). Selected characters displayed. "Generate Image" button. Image preview area. |
| Step 3: Dialogue | Editable textarea for dialogue lines. "Regenerate Dialogue" button. |
| Step 4: Video Prompt | Editable textarea for video prompt. "Regenerate Prompt" button. |
| Step 5: Video | Video player. "Regenerate Video" button. |

**Bottom: Notification Bar**
- Toast notifications when generation tasks complete or fail
- Clickable — navigates to the relevant scene card
- Auto-dismiss after a few seconds, with option to manually dismiss

#### Character Selection Logic

When generating images (Step 2), selected characters serve as "style anchors":
- Characters with reference images: their visual style is used directly
- Characters in the scene WITHOUT reference images: generated in the visual style of the selected anchor characters
- This ensures visual consistency across all characters in a scene

#### Parallel Operations

- Each scene is independent — editing or generating one scene does not block others
- Multiple generation tasks can run concurrently
- Card statuses update in real-time (polling or WebSocket)

## Backend API Design

### Auth Endpoints
- `POST /api/auth/register` — username, password, invite_code → user created
- `POST /api/auth/login` — username, password → JWT token

### Project Endpoints
- `GET /api/projects` — list user's projects
- `POST /api/projects` — create project (name, script)
- `GET /api/projects/:id` — get project details
- `DELETE /api/projects/:id` — delete project

### Character Endpoints
- `GET /api/projects/:id/characters` — list characters
- `POST /api/projects/:id/characters` — add character (name, description, images)
- `PUT /api/projects/:id/characters/:charId` — update character
- `DELETE /api/projects/:id/characters/:charId` — delete character
- `POST /api/projects/:id/characters/:charId/images` — upload reference image
- `DELETE /api/projects/:id/characters/:charId/images/:imageId` — remove reference image

### Generation Endpoints
- `POST /api/projects/:id/generate/step1` — generate storyboard (all scenes)
- `POST /api/projects/:id/scenes/:sceneNum/generate/step1` — regenerate single scene description
- `POST /api/projects/:id/scenes/:sceneNum/generate/step2` — generate scene image
- `POST /api/projects/:id/scenes/:sceneNum/generate/step3` — generate dialogue
- `POST /api/projects/:id/scenes/:sceneNum/generate/step4` — generate video prompt
- `POST /api/projects/:id/scenes/:sceneNum/generate/step5` — generate video

### Scene Endpoints
- `GET /api/projects/:id/scenes` — list all scenes with status per step
- `PUT /api/projects/:id/scenes/:sceneNum` — update scene data (edit text, select characters, etc.)
- `GET /api/projects/:id/scenes/:sceneNum/status` — get scene status for all steps

### File Endpoints
- `GET /api/files/:projectId/:category/:filename` — serve image/video file
- `POST /api/projects/:id/scenes/:sceneNum/reference-images` — upload scene reference images

## Storage Layer Abstraction

### File Storage Interface

Handles binary files (images, videos).

```python
class FileStorageInterface(ABC):
    @abstractmethod
    def save_file(self, project_id: str, category: str, filename: str, data: bytes) -> str:
        """Save file, return URL/path."""

    @abstractmethod
    def get_file_url(self, project_id: str, category: str, filename: str) -> str:
        """Get accessible URL for file."""

    @abstractmethod
    def delete_file(self, project_id: str, category: str, filename: str) -> None:
        """Delete a file."""

    @abstractmethod
    def list_files(self, project_id: str, category: str) -> list[str]:
        """List file URLs in a category."""
```

Current implementation: `LocalFileStorage` — saves to `projects/<id>/images/`, `projects/<id>/videos/`

Future: `VercelBlobStorage` — saves to Vercel Blob, returns blob URLs

### Data Storage Interface

Handles structured data (projects, users, scenes).

```python
class DataStorageInterface(ABC):
    # User operations
    @abstractmethod
    def create_user(self, username: str, hashed_password: str) -> dict: ...
    @abstractmethod
    def get_user(self, username: str) -> dict | None: ...

    # Project operations
    @abstractmethod
    def list_projects(self, user_id: str) -> list[dict]: ...
    @abstractmethod
    def get_project(self, project_id: str) -> dict | None: ...
    @abstractmethod
    def save_project(self, project: dict) -> None: ...
    @abstractmethod
    def delete_project(self, project_id: str) -> None: ...
```

Current implementation: `JsonDataStorage` — reads/writes `project.json` files, user data in `data/users.json`

Future: `MongoDataStorage`, `PostgresDataStorage`, etc.

## Authentication

- Passwords hashed with bcrypt
- JWT tokens with expiration (e.g., 24 hours)
- Admin invite code stored in environment variable `ADMIN_INVITE_CODE`
- Registration validates invite code before creating account
- All API endpoints (except `/api/auth/*`) require valid JWT
- Projects are user-scoped — users can only access their own projects

## Data Model

### User
```json
{
  "id": "uuid",
  "username": "string",
  "hashed_password": "string",
  "created_at": "ISO timestamp"
}
```

### Project
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "name": "string",
  "original_script": "string",
  "characters": [
    {
      "id": "uuid",
      "name": "string",
      "description": "string (optional)",
      "reference_images": ["url1", "url2"]
    }
  ],
  "scenes": [
    {
      "scene_number": 1,
      "step1": {
        "status": "completed | in_progress | not_started | failed",
        "shot_description": "string",
        "characters_in_shot": ["character_id1", "character_id2"],
        "setting": "string",
        "mood": "string",
        "image_prompt": "string",
        "negative_prompt": "string"
      },
      "step2": {
        "status": "...",
        "image_path": "url",
        "reference_images": ["url1", "url2"]
      },
      "step3": {
        "status": "...",
        "dialogue": {
          "lines": [{"character": "name", "text": "string"}]
        }
      },
      "step4": {
        "status": "...",
        "video_prompt": "string",
        "camera_movement": "string",
        "duration_seconds": 5
      },
      "step5": {
        "status": "...",
        "video_path": "url"
      }
    }
  ],
  "metadata": {
    "created_at": "ISO timestamp",
    "updated_at": "ISO timestamp"
  }
}
```

## Out of Scope

- TTS / voice generation
- Video stitching (future TODO)
- Real AI API integration (will add after UI is functional)
- Vercel Blob / cloud database (interfaces ready, not implemented)
- Admin panel / user management beyond registration
