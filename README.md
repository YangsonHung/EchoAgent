# EchoAgent

EchoAgent 是一个“消息同步 + 自动回复 + 人工接管”的前后端分离项目。

当前仓库包含：

- `backend`：FastAPI + PostgreSQL + Redis + Celery 的自动回复后端
- `frontend`：React + TanStack Router/Query 的工作台前端
- `PRD`：产品需求、技术设计和开发任务清单
- `openspec`：本次变更的 OpenSpec proposal / design / tasks / specs

## 项目结构

```text
EchoAgent/
├── backend/      # FastAPI 后端
├── frontend/     # React 前端
├── PRD/          # 产品与技术文档
├── openspec/     # OpenSpec change artifacts
└── README.md
```

## 前端启动

### 方式一：联调真实后端

```bash
cd frontend
pnpm install
pnpm openapi:generate
pnpm dev
```

打开：`http://127.0.0.1:4319`

说明：

- 前端开发服务器默认把 `/api/*` 代理到 `http://127.0.0.1:8000`
- `pnpm openapi:generate` 会先从本地 `backend` 导出 OpenAPI，再生成前端 client

### 方式二：只跑前端 mock

```bash
cd frontend
pnpm install
pnpm dev:mock
```

打开：`http://127.0.0.1:4319`

这个模式不依赖后端，内置业务 mock，支持：

- 注册 / 登录 / 登出
- Agent 设置读取和更新
- 会话列表、消息详情
- 人工发送消息
- SSE 流式自动回复演示

Demo 账号：

- 邮箱：`demo@echoagent.ai`
- 密码：`EchoAgent8`

## 后端启动

### 1. 启动基础依赖

```bash
cd backend
cp .env.example .env
docker compose up -d
uv sync --dev
uv run alembic upgrade head
```

### 2. 启动 API

```bash
cd backend
uv run uvicorn forvix.main:create_app --factory --reload
```

打开：`http://127.0.0.1:8000/docs`

### 3. 启动 Celery worker

```bash
cd backend
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info
```

### 4. 启动 Celery beat

```bash
cd backend
uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info
```

说明：

- `postgres`：存储用户、设置、会话、消息、回复任务、模型配置
- `redis`：Celery broker / result backend，以及 SSE 流事件 pub/sub
- `worker`：执行同步远端消息、生成回复、发送回复、重试
- `beat`：定时触发 `sync_active_connections`

如果你要真正调用模型，需要在 `backend/.env` 里补上：

```bash
OPENAI_API_KEY=your-key
```

默认配置里 `LLM__DEFAULT_API_KEY_REF=OPENAI_API_KEY`。

## 后端业务代码目录说明

后端主源码目录：[`backend/src/forvix`](backend/src/forvix)

### `backend/src/forvix/api`

- `router.py`：聚合总路由
- `v1/routes.py`：注册 `/api/v1` 下的各业务模块路由

### `backend/src/forvix/core`

- 应用配置、日志、异常处理、生命周期管理、安全策略
- 典型文件：
  - `config.py`
  - `lifespan.py`
  - `security.py`

### `backend/src/forvix/db`

- 数据库连接、session、模型基类和业务模型
- `models/` 里目前包含：
  - `user.py`
  - `agent_profile.py`
  - `platform_connection.py`
  - `conversation.py`
  - `message.py`
  - `reply_job.py`
  - `llm_config.py`

### `backend/src/forvix/modules`

核心业务模块都在这里：

- `auth`
  - `fastapi-users + email` 登录体系
- `users`
  - 当前用户信息接口和用户 schema
- `health`
  - 存活 / 就绪检查
- `agent_profiles`
  - Agent 设置读取与更新
  - 管理 persona、style、平台、自动回复开关、默认模型
- `conversations`
  - 会话列表、会话详情、消息列表、人工发送消息
- `platforms`
  - 平台适配层抽象
  - 当前已实现 mock adapter
- `llm`
  - 模型网关抽象与 LiteLLM 默认实现
- `reply_engine`
  - 组装 prompt，上下文拼接，生成回复请求
- `streaming`
  - Redis pub/sub 事件发布与 SSE 转发
- `tasks`
  - Celery app、worker、queue、自动回复运行时、定时任务

### `backend/src/forvix/main.py`

- FastAPI app factory 入口

## 前端业务代码目录说明

前端主源码目录：[`frontend/src`](frontend/src)

### `frontend/src/routes`

页面与路由入口：

- `index.tsx`
  - 根路径跳转逻辑
- `login.tsx`
  - 登录页
- `register.tsx`
  - 注册页
- `app.tsx`
  - 工作台受保护布局
- `app.index.tsx`
  - 工作台默认入口
- `app.settings.tsx`
  - Agent 设置页
- `app.conversations.$conversationId.tsx`
  - 会话详情页

### `frontend/src/components`

前端业务组件：

- `auth-shell.tsx`
  - 登录 / 注册页外层布局
- `workbench/conversation-sidebar.tsx`
  - 会话侧边栏、用户信息、模式切换
- `workbench/conversation-panel.tsx`
  - 消息区、人工输入框、流式回复展示
- `workbench/agent-settings-form.tsx`
  - Agent 设置表单
- `ui/button.tsx`
  - 通用按钮组件

### `frontend/src/lib`

前端运行时和业务基础层：

- `auth.tsx`
  - 登录态上下文
- `session.ts`
  - token 持久化
- `sse.ts`
  - 基于 `fetch` 的 SSE 客户端，带断线重连
- `query-client.ts`
  - React Query 配置
- `api/`
  - API 配置、错误解析、OpenAPI 生成 client、SDK 封装
- `i18n/`
  - 国际化基础设施

### `frontend/src/mocks`

- 本地 MSW 业务 mock
- `handlers.ts` 已覆盖 auth / settings / conversations / SSE 流演示

## 常用验证命令

### 前端

```bash
cd frontend
pnpm test:run
pnpm test:e2e
pnpm build
```

### 后端

```bash
cd backend
uv run ruff check src tests
uv run pytest -q
```

## 相关文档

- 原始 PRD：[PRD/PRD_智能分析消息回复Agent.md](PRD/PRD_智能分析消息回复Agent.md)
- 技术设计：[PRD/技术设计_智能分析消息回复Agent.md](PRD/技术设计_智能分析消息回复Agent.md)
- 开发任务清单：[PRD/开发任务清单_智能分析消息回复Agent.md](PRD/开发任务清单_智能分析消息回复Agent.md)
- OpenSpec change：[openspec/changes/build-message-reply-agent-mvp](openspec/changes/build-message-reply-agent-mvp)
