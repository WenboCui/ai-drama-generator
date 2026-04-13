# Unified Workspace Design Spec

## Overview

Consolidate the Brainstorm page into the Workspace as Step 0, unify the edit drawer pattern across all steps (view/edit current output + regenerate + advance to next step), and simplify the page flow.

## Page Flow Change

**Before:**
```
Dashboard → Brainstorm page → Characters → Workspace (Step 1-5)
```

**After:**
```
Dashboard → Characters → Workspace (Step 0-5, all in one place)
```

The Brainstorm page (`/project/:id/brainstorm`) is removed as a standalone page. Its content moves into the Workspace as Step 0.

## StepBar Update

Add Step 0 to the StepBar. 7 items total:

| Tab | Label (zh) | Label (en) |
|-----|-----------|------------|
| Step 0 | 创意引导 | Brainstorm |
| Step 1 | 分镜 | Storyboard |
| Step 2 | 场景图片 | Scene Images |
| Step 3 | 对白 | Dialogue |
| Step 4 | 视频提示词 | Video Prompts |
| Step 5 | 视频 | Video |

Step 0 defaults as the active tab when a project has no scenes yet.

## Step 0: Brainstorm (in Workspace)

When `currentStep === 0`, the main area does NOT show a card grid. Instead it shows the brainstorm interface inline:

1. **Copy Viral checkbox** + reference text/adaptation notes fields (same as current Brainstorm page)
2. **Start Brainstorm button** (if no session exists)
3. **Chat area** with messages, option buttons, text input (if session active)
4. **Generate Storyboard button** → generates the ProjectBrief, then triggers Step 1 generation
5. **Brief Review panel** — after generating, shows the form + JSON editor for review/editing before confirming

After confirming the brief and generating storyboard, the system automatically switches to Step 1 tab.

No card grid, no edit drawer for Step 0. It's a full-width inline experience.

## Unified Edit Drawer Pattern (Steps 1-5)

Every step's edit drawer follows the same structure:

```
┌─────────────────────────┐
│ SCENE #01            ✕  │
│─────────────────────────│
│                         │
│ [Current step output]   │  ← View/edit this step's result
│  - editable fields      │
│  - preview (image/video)│
│                         │
│ [保存]  [重新生成]       │  ← Save edits / Regenerate this step
│                         │
│─────────── ─────────────│
│ 推进到下一步             │
│ [生成场景图片]           │  ← Trigger next step for this scene
│                         │
└─────────────────────────┘
```

### Per-step drawer content:

**Step 1 (Storyboard):**
- Output: scene description (textarea), camera, setting, mood, characters (multi-select)
- Regenerate: re-generate this scene's storyboard entry
- Advance: "Generate Scene Image" → triggers Step 2

**Step 2 (Scene Image):**
- Output: generated image preview, image prompt (textarea), reference image upload
- Regenerate: re-generate this scene's image
- Advance: "Generate Dialogue" → triggers Step 3

**Step 3 (Dialogue):**
- Output: dialogue lines (textarea, format: "character: line")
- Regenerate: re-generate this scene's dialogue
- Advance: "Generate Video Prompt" → triggers Step 4

**Step 4 (Video Prompt):**
- Output: video prompt (textarea), camera movement, duration
- Regenerate: re-generate this scene's video prompt
- Advance: "Generate Video" → triggers Step 5

**Step 5 (Video):**
- Output: video player, video prompt used (read-only)
- Regenerate: re-generate this scene's video
- Advance: none (final step)

### Advance button states:
- Idle: full accent color, clickable
- Generating: disabled, shows "Loading..."
- Done: green border, shows "Completed - [next step name]"

## Context Passed to Each Step

Each generation call includes cumulative context via Story Bible:

| Step | Receives |
|------|----------|
| Step 1 | ProjectBrief + script + knowledge base |
| Step 2 | Step 1 output (description, characters) + character reference images + knowledge base |
| Step 3 | Step 1 (description) + Step 2 (image) + character personalities + knowledge base |
| Step 4 | Step 1 + Step 2 + Step 3 (dialogue) + knowledge base |
| Step 5 | Step 4 (video prompt) + Step 2 (image as first frame) + Step 3 (dialogue) + Step 1 (description) + knowledge base |

## Navigation Changes

### Routes
- Remove: `/project/:id/brainstorm` (merged into workspace)
- Keep: `/project/:id/workspace` (now includes Step 0)
- Keep: `/project/:id/characters`

### Dashboard
- Creating a project navigates to `/project/:id/characters` (not brainstorm)
- Project card click navigates to `/project/:id/characters`

### Characters page
- "Enter Workspace" navigates to workspace (Step 0 is default if no scenes)

### Workspace toolbar
- Remove "Edit Brief" button (now accessible via Step 0 tab)
- Keep "Back" button (goes to characters)

## Files to Modify

**Remove:**
- `web/src/pages/Brainstorm/Brainstorm.tsx` — content moves to Workspace
- `web/src/pages/Brainstorm/Brainstorm.module.css`

**Modify:**
- `web/src/App.tsx` — remove brainstorm route
- `web/src/pages/Workspace/Workspace.tsx` — add Step 0 view, update StepBar range
- `web/src/pages/Workspace/Workspace.module.css` — add brainstorm-related styles
- `web/src/components/StepBar/StepBar.tsx` — support step 0, update labels
- `web/src/components/EditDrawer/EditDrawer.tsx` — add advance buttons to Steps 2-4
- `web/src/components/EditDrawer/EditDrawer.module.css` — already has btnAdvance/btnDone styles
- `web/src/pages/Dashboard/Dashboard.tsx` — fix navigation after project creation
- `web/src/i18n/zh-CN.ts` — add/update keys
- `web/src/i18n/en.ts` — add/update keys

## Out of Scope

- Real LLM API integration (stays mock)
- Knowledge base auto-maintenance
- Image/video actual generation (mock endpoints return placeholder data)
