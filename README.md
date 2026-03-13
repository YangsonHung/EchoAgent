# EchoAgent

EchoAgent 是一个“消息同步 + 自动回复 + 人工接管”的前后端分离项目。

当前仓库包含：

- `backend`：FastAPI + PostgreSQL + Redis + Celery 的自动回复后端
- `frontend`：React + TanStack Router/Query 的工作台前端
- `PRD`：产品需求、技术设计和开发任务清单
- `openspec`：OpenSpec 主 specs 和已归档的 change artifacts

## 项目结构

```text
EchoAgent/
├── backend/      # FastAPI 后端
├── frontend/     # React 前端
├── PRD/          # 产品与技术文档
├── openspec/     # OpenSpec specs 与 archived changes
└── README.md
```

## 推荐本地启动顺序

我本次实际拉起前后端时，推荐顺序是：

1. 先准备后端依赖和数据库迁移
2. 再启动后端 API
3. 再启动 Celery worker / beat
4. 最后启动前端开发服务器

按这个顺序做，最容易排查问题，因为：

- `pnpm openapi:generate` 会读取本地 `backend` 源码导出 OpenAPI，不只是请求远端接口
- 前端联调模式默认依赖 `http://127.0.0.1:8000`
- 自动回复链路依赖 `worker` 和 `beat`

## 前端启动

### 方式一：联调真实后端

```bash
cd backend
uv sync --dev

cd frontend
pnpm install
pnpm openapi:generate
pnpm dev
```

打开：`http://127.0.0.1:4319`

说明：

- 前端开发服务器默认把 `/api/*` 代理到 `http://127.0.0.1:8000`
- `pnpm openapi:generate` 会先从本地 `backend` 源码导出 OpenAPI，再生成前端 client
- 因此第一次联调前，至少要先执行一次 `cd backend && uv sync --dev`
- `pnpm openapi:generate` 不要求后端 API 已启动，但要求本地 `backend` 依赖和 `.env` 可用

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

### 0. 启动前检查

先确认本机端口是否空闲：

```bash
lsof -nP -iTCP:5432 -sTCP:LISTEN || true
lsof -nP -iTCP:6379 -sTCP:LISTEN || true
```

如果 `5432` 或 `6379` 已被占用，有两种处理方式：

- 方式 A：停止本机已有 PostgreSQL / Redis，再继续使用 `docker compose up -d`
- 方式 B：继续复用本机已有 PostgreSQL / Redis，但要把 `backend/.env` 中的 `DATABASE__URL`、`REDIS__URL` 改成你的本机服务地址，并确保数据库和账号已存在

如果你选择复用本机 PostgreSQL，至少要保证：

- `DATABASE__URL` 指向一个可用数据库
- 这个数据库用户有建表权限
- 目标数据库已存在，或你先手动创建

### 1. 准备环境文件和依赖

```bash
cd backend
cp .env.example .env
uv sync --dev
```

### 2. 启动基础依赖

推荐用 Docker 起 PostgreSQL 和 Redis：

```bash
cd backend
docker compose up -d
```

如果你复用本机已有 PostgreSQL / Redis，可以跳过这一步。

### 3. 执行数据库迁移

```bash
cd backend
uv run alembic upgrade head
```

### 4. 启动 API

```bash
cd backend
uv run uvicorn forvix.main:create_app --factory --reload
```

打开：`http://127.0.0.1:8000/docs`

健康检查：`http://127.0.0.1:8000/api/v1/health/ready`

### 5. 启动 Celery worker

```bash
cd backend
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info
```

### 6. 启动 Celery beat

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
DEEPSEEK_API_KEY=your-key
```

默认配置里 `LLM__DEFAULT_API_KEY_REF=DEEPSEEK_API_KEY`，默认模型是 `deepseek-reasoner`。

如果你要打通微信闭环（微信入站 + AI 回复回发），还需要补上：

```bash
WECHAT_WEBHOOK_SECRET=your-shared-secret
WECHAT_RPC_BASE_URL=http://127.0.0.1:8765
WECHAT_RPC_SEND_PATH=/messages/send
```

并在 `wxauto` 仓库启动桥接服务：

```bash
cd /Users/yangsonhung/Downloads/wxauto
python echoagent_bridge.py
```

### 本地启动排障

- `docker compose up -d` 报 `5432 already in use`
  - 本机已有 PostgreSQL 在跑
  - 处理方式：停止本机 PostgreSQL，或者改用本机 PostgreSQL 并更新 `DATABASE__URL`
- `docker compose up -d` 报 `6379 already in use`
  - 本机已有 Redis 在跑
  - 处理方式：停止本机 Redis，或者改用本机 Redis 并更新 `REDIS__URL`
- `uv run alembic upgrade head` 失败
  - 先检查 `DATABASE__URL` 指向的数据库是否存在、账号是否有权限
- 登录和会话页面可用，但自动回复失败
  - 通常是 `DEEPSEEK_API_KEY` 或其他模型 key 未配置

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
  - `wechat` 使用 HTTP bridge adapter；其他平台默认使用 mock adapter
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

## 服务器部署说明

推荐把后端和前端分开部署，但放在同一台服务器也完全可行。一个稳妥的单机部署方式是：

- 后端用 `backend/docker-compose.prod.yml`
- 前端用 `pnpm build` 产出静态资源
- Nginx 或 Caddy 对外提供 HTTPS，并把 `/api` 反向代理到后端

### 一键部署脚本

仓库根目录提供了 `deploy.sh`，默认会执行：

1. 后端：`docker compose -f backend/docker-compose.prod.yml up -d --build`
2. 前端：写入 `frontend/.env.production.local` 后执行 `pnpm install && pnpm build`
3. 发布静态资源到 `/var/www/echoagent/frontend/dist`
4. 生成/更新 Nginx 配置并重载（默认 `/etc/nginx/conf.d/echoagent.conf`）

最常用执行方式：

```bash
cd /path/to/EchoAgent
PUBLIC_HOST=your.domain.com SITE_SCHEME=https ./deploy.sh
```

常用可选变量：

- `SERVER_NAME`：Nginx `server_name`，默认等于 `PUBLIC_HOST`
- `VITE_API_BASE_URL`：前端请求后端的基地址，默认 `${SITE_SCHEME}://${PUBLIC_HOST}`
- `FRONTEND_WEB_ROOT`：前端发布目录，默认 `/var/www/echoagent/frontend/dist`
- `NGINX_SITE_CONF`：Nginx 配置文件路径，默认 `/etc/nginx/conf.d/echoagent.conf`
- `SKIP_NGINX=1`：跳过 Nginx 配置写入与重载（只构建并发布前后端）

脚本还会在 `backend/.env.docker` 中检测 `AUTH__SECRET`，如果为空或仍是默认值，会自动生成随机密钥并写回文件。

### 后端部署

```bash
cd backend
cp .env.docker.example .env.docker
```

至少检查这些生产变量：

- `AUTH__SECRET`
- `DEEPSEEK_API_KEY`
- `APP__ENV`
- `APP__DEBUG`
- `DATABASE__URL`
- `REDIS__URL`

然后启动后端整套服务：

```bash
cd backend
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs migrate
```

这个 compose 会启动：

- `postgres`
- `redis`
- `migrate`
- `api`
- `worker`
- `beat`

后端启动后，可检查：

```bash
curl http://127.0.0.1:8000/api/v1/health/ready
```

### 前端部署

前端生产构建前，需要把 API 地址指向你的线上后端域名或地址。常见做法是在 `frontend/.env.production` 里配置：

```bash
VITE_API_BASE_URL=https://api.example.com
```

然后构建：

```bash
cd frontend
pnpm install
pnpm build
```

构建产物在 `frontend/dist/`，可以交给 Nginx、Caddy 或对象存储静态托管。

### Nginx 反向代理示例

如果前后端放在同一台服务器，Nginx 可以这样转发：

```nginx
server {
    listen 80;
    server_name example.com;

    root /var/www/echoagent/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

如果你需要通过浏览器直接订阅 SSE，记得不要在代理层缓存 `/api/v1/conversations/*/events` 这类流式接口。

## 相关文档

- 原始 PRD：[PRD/PRD_智能分析消息回复Agent.md](PRD/PRD_智能分析消息回复Agent.md)
- 技术设计：[PRD/技术设计_智能分析消息回复Agent.md](PRD/技术设计_智能分析消息回复Agent.md)
- 开发任务清单：[PRD/开发任务清单_智能分析消息回复Agent.md](PRD/开发任务清单_智能分析消息回复Agent.md)
- OpenSpec 当前 specs：[openspec/specs](openspec/specs)
- OpenSpec 已归档 change：[openspec/changes/archive/2026-03-09-build-message-reply-agent-mvp](openspec/changes/archive/2026-03-09-build-message-reply-agent-mvp)
