# AI Drama Generator

AI 短剧动画生成工具 - CLI + Web UI

## 功能概述

将短剧剧本 + 人物参考图 → AI 分镜 + 绘图 Prompt → 标准 JSON

## 项目状态

**当前完成: Step 1, Step 2, Step 3, Step 4, Step 5**

## 快速开始

### 1. 安装依赖

```bash
cd ~/src/ai-drama-generator
pip install -r requirements.txt
```

### 2. 查看帮助

```bash
python cli.py --help
```

输出:
```
usage: AI Drama Generator - CLI Tool [-h] {init,step1,step2,status,show}

Available commands:
  init    Initialize a new project
  step1   Run Step 1: Script → Storyboard
  step2   Run Step 2: Generate scene images
  step3   Run Step 3: Generate character dialogue
  step4   Run Step 4: Generate Veo video prompts
  step5   Run Step 5: Generate video clips (Veo or Mock)
  status  Show project status
  show    Show full project JSON
```

### 3. 初始化项目

```bash
python cli.py init --project test_project
```

输出:
```
✅ Project 'test_project' initialized
   Location: /path/to/projects/test_project
```

### 4. 运行 Step 1

直接粘贴剧本:
```bash
python cli.py step1 \
  --project test_project \
  --script "从前有座山，山里有座庙，庙里有个老和尚在讲故事。老和尚说：从前有座山，山里有座庙..." \
  --characters "hero:/home/cui/Pictures/hero.png,villain:/home/cui/Pictures/villain.png"
```

从文件读取剧本:
```bash
python cli.py step1 \
  --project test_project \
  --script-file ./my_script.txt \
  --characters "hero:/home/cui/Pictures/hero.png"
```

### 5. 运行 Step 2

根据分镜脚本生成所有场景图片（当前为 Mock 模式）：

```bash
python cli.py step2 --project test_project
```

重新生成所有图片：
```bash
python cli.py step2 --project test_project --regenerate
```

只重新生成第 3 张图片：
```bash
python cli.py step2 --project test_project --scene 3
```

### 6. 运行 Step 3

根据分镜脚本生成所有场景的人物对话台词（当前为 Mock 模式）：

```bash
python cli.py step3 --project test_project
```

重新生成所有台词：
```bash
python cli.py step3 --project test_project --regenerate
```

只重新生成第 3 场戏的台词：
```bash
python cli.py step3 --project test_project --scene 3
```

### 7. 运行 Step 4

根据分镜图 + 台词生成 Veo 视频生成专用 Prompt（当前为 Mock 模式）：

```bash
python cli.py step4 --project test_project
```

重新生成所有视频 Prompt：
```bash
python cli.py step4 --project test_project --regenerate
```

只重新生成第 3 场戏的 Prompt：
```bash
python cli.py step4 --project test_project --scene 3
```

### 7. 运行 Step 5

根据分镜图 + video_prompt 生成视频片段（当前为 Mock 模式，使用 PIL + imageio）：

```bash
python cli.py step5 --project test_project
```

重新生成所有视频：
```bash
python cli.py step5 --project test_project --regenerate
```

只重新生成第 3 场戏的视频：
```bash
python cli.py step5 --project test_project --scene 3
```

### 8. 查看结果

```bash
python cli.py status --project test_project
```

```bash
cat projects/test_project/project.json
```

## 输出格式

生成的 `project.json` 包含:

```json
{
  "project_name": "test_project",
  "original_script": "原始剧本全文",
  "characters": [
    {
      "name": "hero",
      "description": "character hero",
      "reference_image": "/home/cui/Pictures/hero.png",
      "appearance_prompts": ["hero in scene 1: ...", "hero in scene 2: ..."]
    }
  ],
  "storyboard": [
    {
      "scene_number": 1,
      "shot_description": "镜头描述",
      "characters_in_shot": ["hero"],
      "setting": "猜测的场景",
      "mood": "猜测的氛围",
      "style": "anime, high quality, cinematic lighting",
      "image_prompt": "给 Imagen 的英文 prompt",
      "negative_prompt": "low quality, blurry, distorted...",
      "video_prompt_hint": "给 Veo 的视频 prompt 提示",
      "dialogue": {
        "lines": [
          {"character": "hero", "text": "这是我的台词..."},
          {"character": "_narration", "text": "镜头缓缓推进，气氛愈发紧张。"}
        ]
      },
      "video_prompt": {
        "prompt": "A scene featuring hero in urban setting, modern office environment. Camera: slow zoom in. Vertical 9:16 aspect ratio, smooth motion, cinematic quality.",
        "aspect_ratio": "9:16",
        "duration_seconds": 5,
        "camera_movement": "slow zoom in"
      },
      "video_path": "videos/scene_1.mp4",
      "video_status": "completed",
      "video_prompt_used": "A scene featuring hero in urban setting..."
    }
  ],
  "metadata": {
    "total_scenes": 3,
    "created_at": "2026-04-05T...",
    "status": "step5_completed",
    "step1_completed_at": "2026-04-05T...",
    "step2_completed_at": "2026-04-05T...",
    "step3_completed_at": "2026-04-05T...",
    "step4_completed_at": "2026-04-05T...",
    "step5_completed_at": "2026-04-05T..."
  }
}
```

## Mock 模式

当前为 Mock 模式，会打印明显警告:

```
==================================================
⚠️  MOCK MODE - using placeholder data
==================================================
MiniMax API is not configured. To enable real API:
  1. Copy config.json.example to config.json
  2. Add your MiniMax API key to config.json
  3. Remove 'MOCK' placeholder values
==================================================
```

## 断点续传

如果 `project.json` 已存在且 `status == "step1_completed"`，Step 1 会自动跳过:

```
ℹ️  Step 1 already completed for project 'test_project'. Skipping...
```

## 项目结构

```
ai-drama-generator/
├── config.json.example   # 配置模板
├── requirements.txt      # 依赖
├── cli.py               # CLI 入口
├── src/
│   ├── __init__.py
│   ├── config.py        # 配置加载
│   ├── models/
│   │   ├── minimax.py       # MiniMax API (Mock)
│   │   ├── imagen.py        # Imagen 统一接口
│   │   └── google_imagen.py # Imagen (Mock + Vertex AI)
│   ├── steps/
│   │   ├── step1_script_to_storyboard.py
│   │   ├── step2_image_generation.py
│   │   ├── step3_dialogue_generation.py
│   │   └── step4_video_prompt_generation.py
│   └── output/
│       └── project_json.py
└── projects/            # 输出目录
    └── {project}/
        ├── project.json
        ├── characters/
        ├── scenes/
        │   ├── scene_1.png
        │   └── ...
        └── videos/
```

## Mock 模式

### Step 1 (MiniMax)
当前为 Mock 模式，会打印明显警告:

```
==================================================
⚠️  MOCK MODE - using placeholder data
==================================================
MiniMax API is not configured. To enable real API:
  1. Copy config.json.example to config.json
  2. Add your MiniMax API key to config.json
  3. Remove 'MOCK' placeholder values
==================================================
```

### Step 2 (Google Imagen)
当前为 Mock 模式，使用 PIL 生成占位图（纯色渐变 + 文字），会打印：

```
==================================================
⚠️  MOCK MODE - Using placeholder images (PIL generated)
    To use real Google Imagen API:
    1. Set imagen.api_key in config.json (your GCP project ID)
    2. Install: pip install google-cloud-aiplatform
    3. Configure Google Application Credentials
==================================================
```

**开启真实 Imagen API：**
1. 复制 `config.json.example` 为 `config.json`
2. 设置 `imagen.api_key` 为你的 GCP 项目 ID
3. 安装依赖：`pip install google-cloud-aiplatform`
4. 设置环境变量 `GOOGLE_APPLICATION_CREDENTIALS` 指向你的服务账号密钥 JSON

### Step 3 (MiniMax M2)
当前为 Mock 模式，根据场景 mood/setting 自动生成占位台词，会打印：

```
==============================================================
⚠️  MOCK MODE - Generating placeholder dialogue
    Dialogue is auto-generated based on scene mood.
    To use real MiniMax M2 API for dialogue:
    1. Set minimax.api_key in config.json
    2. Implement real API call in step3_dialogue_generation.py
==============================================================
```

**台词生成逻辑（Mock）：**
- 根据 `mood` 字段选择对应情绪的台词模板
- 支持 mood：mysterious, tense, triumphant, dark, dramatic, emotional, lighthearted, heroic
- 每个场景生成 1-3 条对话 + 可选的叙述旁白（`_narration`）

### Step 4 (Google Veo 3.1 Lite)
当前为 Mock 模式，根据场景 mood + image_prompt + dialogue 自动生成 Veo Prompt，会打印：

```
==============================================================
⚠️  MOCK MODE - Generating placeholder Veo prompts
    Video prompts are auto-generated from scene data.
    To use real AI video generation:
    1. Integrate with Google Veo 3.1 Lite API
    2. Set veo.api_key in config.json
    3. Update step4 to call Veo API for actual video generation
==============================================================
```

**Video Prompt 生成逻辑（Mock）：**
- 根据 `mood` 字段选择匹配的 camera_movement（紧张→快切，平静→慢镜头）
- 根据 `mood` 设置 duration（4-8秒）
- Prompt 格式：主体 + 场景 + shot_description + camera_movement + "Vertical 9:16 aspect ratio, smooth motion, cinematic quality"
- aspect_ratio 固定 9:16（竖屏）
- 支持 mood：mysterious, tense, triumphant, dark, dramatic, emotional, lighthearted, heroic

### Step 5 (Google Veo 3.1 Lite Mock)
当前为 Mock 模式，使用 PIL + imageio 生成占位视频（彩色渐变 + 文字叠加），会打印：

```
==============================================================
⚠️  MOCK MODE - Generating placeholder videos with FFmpeg/PIL
    Videos are mock color-gradient clips with scene overlays.
    To use real Veo 3.1 Lite API:
    1. Get a Google AI API key with Veo access
    2. Set veo.api_key in config.json
    3. Videos will be generated via Veo API
==============================================================
```

**Mock 视频生成逻辑：**
- 使用 `imageio` + `imageio-ffmpeg` (H.264 编码) 生成 MP4
- 每个场景 5-8 秒，每场景 unique 颜色渐变动画
- 画面中心显示 `Scene N` + `MOCK VIDEO` + 时长
- 分辨率 720x1280 (9:16 竖屏)，10fps

**开启真实 Veo 3.1 Lite API：**
1. 复制 `config.json.example` 为 `config.json`
2. 设置 `veo.api_key` 为你的 Google AI API Key
3. 设置 `veo.model = "veo-3.1-lite-generate-preview"`
4. 设置 `veo.endpoint_base` (可选，默认 `https://generativelanguage.googleapis.com`)

## Web UI

### 快速启动

```bash
# 1. 安装后端依赖
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. 启动后端 (端口 8000)
ADMIN_INVITE_CODE=your-invite-code JWT_SECRET_KEY=your-secret-key python -m uvicorn server.main:app --port 8000

# 3. 安装前端依赖并启动 (端口 5173)
cd web
npm install
npm run dev
```

打开 `http://localhost:5173`，用邀请码注册账号即可使用。

### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `ADMIN_INVITE_CODE` | 注册邀请码 | `default-invite-code` |
| `JWT_SECRET_KEY` | JWT 签名密钥 | `dev-secret-key-change-in-production` |

### Web UI 功能

- **项目管理**: 创建/删除多个短剧项目
- **角色管理**: 上传角色参考图（支持多张）、编辑名称/描述
- **5 步工作台**: 分镜 → 场景图 → 台词 → 视频 Prompt → 视频
- **并行操作**: 各镜头独立操作，不需要等上一个完成
- **实时状态**: 轮询刷新 + Toast 通知
- **双主题**: 赛博朋克紫 (暗色) / 暖色中性 (亮色)，头部切换
- **双语**: 中文 / English，头部切换
- **用户认证**: JWT + 邀请码注册

### 技术栈

- **前端**: React 18 + Vite + TypeScript + CSS Modules + React Router
- **后端**: FastAPI (Python) + JWT 认证
- **存储**: 本地 JSON 文件 + 本地文件系统（接口已抽象，可替换为 MongoDB / Vercel Blob）

## 待开发

- 音视频合成 (TTS 配音 + BGM)
- 视频拼接（多镜头合并为完整视频）
- 接入真实 AI API (MiniMax / Google Imagen / Veo)
