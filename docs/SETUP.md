# AI Drama Generator — 本地开发指南

## 1. 克隆仓库

```bash
git clone https://github.com/WenboCui/ai-drama-generator.git
cd ai-drama-generator
git checkout feat/web-ui
```

## 2. 后端环境搭建

### 安装 Python 依赖

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS/Linux
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 启动后端

```bash
ADMIN_INVITE_CODE=你的邀请码 JWT_SECRET_KEY=你的密钥 python -m uvicorn server.main:app --port 8000 --reload
```

环境变量说明：

| 变量 | 说明 | 必填 | 默认值 |
|------|------|------|--------|
| `ADMIN_INVITE_CODE` | 用户注册时需要输入的邀请码 | 建议设置 | `default-invite-code` |
| `JWT_SECRET_KEY` | JWT 签名密钥，生产环境务必改 | 建议设置 | `dev-secret-key-change-in-production` |

后端启动后访问 http://localhost:8000/docs 可查看 Swagger API 文档。

## 3. 前端环境搭建

### 安装 Node 依赖

```bash
cd web
npm install
```

### 启动前端开发服务器

```bash
npm run dev
```

前端启动后访问 http://localhost:5173

Vite 会自动将 `/api` 请求代理到后端 `http://localhost:8000`。

## 4. 运行测试

### 后端测试（54 个）

```bash
source .venv/bin/activate
python -m pytest server_tests/ -v
```

### 前端构建检查

```bash
cd web
npm run build
```

## 5. 目录结构

```
ai-drama-generator/
├── server/             # FastAPI 后端
│   ├── auth/           # JWT 认证
│   ├── brainstorm/     # 交互式引导对话
│   ├── categories/     # 类别管理
│   ├── generation/     # 生成触发 API
│   ├── llm/            # LLM 抽象层 + Pydantic Schema
│   ├── pipeline/       # Story Bible 上下文组装
│   ├── projects/       # 项目/角色/场景 CRUD
│   └── storage/        # 存储抽象层
├── server_tests/       # 后端测试
├── web/                # React 前端
│   └── src/
│       ├── components/ # 可复用组件
│       ├── contexts/   # Auth/Theme/I18n
│       ├── i18n/       # 中英翻译
│       ├── pages/      # 页面
│       └── styles/     # 主题 + 全局样式
├── src/                # 原 CLI 流水线代码
├── data/               # 运行时数据（gitignored）
│   ├── users.json
│   ├── projects/       # 项目 JSON 文件
│   ├── categories/     # 类别 JSON 文件
│   └── files/          # 上传的图片/视频
└── cli.py              # 原 CLI 入口
```

## 6. 当前状态：全部 Mock

目前所有 LLM 调用都返回 mock 数据，不需要任何 API key 就能跑通全流程。Mock 模式下：
- 分镜生成：返回 4 个固定场景
- 图片生成：返回占位路径
- 对白生成：返回固定台词
- 视频 prompt：返回固定 prompt
- 交互式引导：返回固定问题和选项

---

# 接入真实 LLM API 指南

要让系统真正调用 AI 生成内容，需要做以下几件事。

## 概览

```
当前 Mock 流程:
用户操作 → FastAPI → MiniMaxProvider(mock) → 返回固定数据

目标真实流程:
用户操作 → FastAPI → MiniMaxProvider(real) → 调用 MiniMax M2.7 API → 返回 AI 生成的结构化 JSON
```

## 第 1 步：获取 MiniMax API Key

1. 访问 https://api.minimax.chat 注册账号
2. 创建 API Key，获取：
   - `api_key`（API 密钥）
   - `group_id`（组织 ID）
3. 记下这两个值

## 第 2 步：修改后端初始化

**文件：`server/main.py`**

当前代码（第 35 行）：
```python
init_llm(MiniMaxProvider(api_key="MOCK"))
```

改为从环境变量读取：
```python
import os
minimax_key = os.environ.get("MINIMAX_API_KEY", "MOCK")
init_llm(MiniMaxProvider(api_key=minimax_key))
```

启动时传入真实 key：
```bash
MINIMAX_API_KEY=你的真实key ADMIN_INVITE_CODE=xxx python -m uvicorn server.main:app --port 8000 --reload
```

## 第 3 步：实现 MiniMaxProvider 真实 API 调用

**文件：`server/llm/minimax_provider.py`**

当前 `generate()` 和 `chat()` 方法在非 mock 模式下会 `raise NotImplementedError`。需要实现真实的 API 调用。

### generate() — 结构化输出

```python
def generate(self, system_prompt, user_prompt, output_schema, images=None):
    if self.is_mock:
        return self._mock_generate(output_schema, user_prompt)
    
    # 真实调用 MiniMax API
    import requests
    
    headers = {
        "Authorization": f"Bearer {self.api_key}",
        "Content-Type": "application/json",
    }
    
    # 将 Pydantic schema 转为 JSON Schema 描述，放入 system prompt
    schema_json = output_schema.model_json_schema()
    full_system = (
        f"{system_prompt}\n\n"
        f"You MUST respond with valid JSON matching this schema:\n"
        f"{json.dumps(schema_json, indent=2)}\n"
        f"Respond with ONLY the JSON, no other text."
    )
    
    payload = {
        "model": "MiniMax-Text-01",  # 或 M2.7 的模型名
        "messages": [
            {"role": "system", "content": full_system},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.7,
    }
    
    resp = requests.post(
        f"{self.base_url}/v1/text/chatcompletion_v2",
        headers=headers,
        json=payload,
    )
    resp.raise_for_status()
    
    content = resp.json()["choices"][0]["message"]["content"]
    
    # 解析 JSON 并验证 schema
    import json
    data = json.loads(content)
    return output_schema.model_validate(data)
```

### chat() — 多轮对话

```python
def chat(self, system_prompt, messages, output_schema=None, images=None):
    if self.is_mock:
        if output_schema:
            return self._mock_generate(output_schema, messages[-1].get("content", ""))
        return self._mock_chat_response(messages)
    
    import requests, json
    
    headers = {
        "Authorization": f"Bearer {self.api_key}",
        "Content-Type": "application/json",
    }
    
    api_messages = [{"role": "system", "content": system_prompt}]
    for m in messages:
        api_messages.append({"role": m["role"], "content": m["content"]})
    
    if output_schema:
        schema_json = output_schema.model_json_schema()
        api_messages[0]["content"] += (
            f"\n\nRespond with valid JSON matching this schema:\n"
            f"{json.dumps(schema_json, indent=2)}"
        )
    
    payload = {
        "model": "MiniMax-Text-01",
        "messages": api_messages,
        "temperature": 0.7,
    }
    
    resp = requests.post(
        f"{self.base_url}/v1/text/chatcompletion_v2",
        headers=headers,
        json=payload,
    )
    resp.raise_for_status()
    
    content = resp.json()["choices"][0]["message"]["content"]
    
    if output_schema:
        data = json.loads(content)
        return output_schema.model_validate(data)
    
    return content
```

### 需要安装的额外依赖

```bash
pip install requests
```

或在 `requirements.txt` 中取消注释 `requests>=2.31.0`。

## 第 4 步：验证

1. 启动后端（带真实 API key）
2. 打开前端，创建项目
3. 进入 Brainstorm，开始对话 → 应该看到 AI 生成的真实问题（而不是固定的 4 个问题）
4. 生成分镜 → 应该返回基于你脚本的真实分镜 JSON
5. 逐步推进，检查每步返回的 JSON 是否合理

## 第 5 步（可选）：接入图片/视频生成 API

图片和视频生成是独立的，不走 LLM Provider：

| 功能 | API | 文件 |
|------|-----|------|
| 图片生成 | Google Imagen / MiniMax 图片 API | `src/models/google_imagen.py` |
| 视频生成 | Google Veo / MiniMax 视频 API | `src/models/veo.py` |

这些目前也是 mock，需要单独实现。优先级建议：先搞定 LLM 文本生成（第 1-4 步），确认 JSON 结构合理后再接图片/视频。

## 第 6 步（可选）：切换到其他 LLM Provider

系统设计为可插拔。如果想用 Claude 或 Gemini 代替 MiniMax：

1. 在 `server/llm/` 下创建新文件，如 `claude_provider.py`
2. 实现 `LLMProviderInterface` 的 `generate()` 和 `chat()` 方法
3. 在 `server/main.py` 中替换 `init_llm(ClaudeProvider(api_key=...))`

接口定义在 `server/llm/interface.py`，只有两个方法需要实现。

## 环境变量汇总

```bash
# 必需
ADMIN_INVITE_CODE=你的邀请码
JWT_SECRET_KEY=你的JWT密钥

# LLM（接真实 API 时需要）
MINIMAX_API_KEY=你的MiniMax API Key

# 图片生成（可选，接 Imagen 时需要）
# GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json

# 视频生成（可选，接 Veo 时需要）
# VEO_API_KEY=你的Google AI API Key
```

## 常见问题

**Q: 后端启动报错 ModuleNotFoundError**
A: 确保在项目根目录运行，并激活了虚拟环境：`source .venv/bin/activate`

**Q: 前端访问 API 返回 CORS 错误**
A: 确保后端在 8000 端口运行，前端在 5173 端口运行。Vite 代理会处理 CORS。

**Q: 注册时提示 "Invalid invite code"**
A: 检查后端启动时是否设置了 `ADMIN_INVITE_CODE` 环境变量，注册时输入同一个值。

**Q: 切换到真实 API 后返回格式不对**
A: MiniMax 可能不总是返回完美的 JSON。可以在 `generate()` 里加重试逻辑，或者用正则提取 JSON 部分。后续可以接入 Instructor 库来强制 schema 约束。
