# Forvix

[![Python 3.14](https://img.shields.io/badge/Python-3.14-3776ab?logo=python&logoColor=white)](#-技术栈)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135-009688?logo=fastapi&logoColor=white)](#-技术栈)
[![SQLAlchemy 2.0](https://img.shields.io/badge/SQLAlchemy-2.0-d71f00?logo=sqlalchemy&logoColor=white)](#-技术栈)
[![Celery 5.6](https://img.shields.io/badge/Celery-5.6-37814a?logo=celery&logoColor=white)](#-技术栈)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791?logo=postgresql&logoColor=white)](#-技术栈)
[![MIT License](https://img.shields.io/badge/License-MIT-16a34a)](#-许可证)
[![CI Status](https://github.com/YangsonHung/forvix/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/YangsonHung/forvix/actions/workflows/ci.yml)

[English](README.md) | **中文**

Forvix 是一个面向生产实践的 FastAPI starter 仓库，定位为可复用的后端工程基线，适合希望直接从现代 Python API 基础设施起步的团队。它把 FastAPI、Pydantic Settings、SQLAlchemy 2.0 异步 ORM、Alembic、PostgreSQL、Celery、Redis、fastapi-users、LiteLLM 兼容配置、测试、lint 和类型检查整合为一套清晰、可扩展、无需手动拼装的后端模板。

## 为什么选择 Forvix

- 不需要从零开始拼装认证、任务队列、迁移和测试体系
- 以 Python 3.14、严格类型检查和异步基础设施作为默认基线
- 从第一条提交开始统一 API、数据库、配置、任务和测试结构
- 直接复用已经接好认证、健康检查、Celery worker 和 Alembic 的后端模板
- 让新加入的贡献者能快速读懂并扩展项目结构

## 🚀 快速开始

1. 复制环境变量文件。
2. 启动 PostgreSQL 和 Redis。
3. 安装依赖。
4. 执行迁移。
5. 启动 API。
6. 分别启动 Celery worker 和 Beat 调度器。

```bash
cp .env.example .env
docker compose up -d
uv sync --dev
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
uv run alembic upgrade head
uv run uvicorn forvix.main:create_app --factory --reload
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info
uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info
```

打开 `http://127.0.0.1:8000/docs`。

### EchoAgent 运行组件

- `api`：提供 email 认证、Agent 设置、会话接口以及 SSE 流端点
- `worker`：执行消息同步、回复生成、发送和重试任务
- `beat`：按计划触发 `sync_active_connections`，持续把远端新消息同步进本地会话
- `postgres`：持久化用户、设置、会话、消息、回复任务和模型配置
- `redis`：同时承担 Celery broker/result backend 与工作台流事件 pub/sub

如果你要在本地真正跑自动回复，需要补上 `LLM__DEFAULT_API_KEY_REF` 指向的模型密钥。当前示例默认使用 `DEEPSEEK_API_KEY`，默认模型是 `deepseek-reasoner`。

如果你要打通微信出站回复，还需要启动桥接服务（例如 `/Users/yangsonhung/Downloads/wxauto/echoagent_bridge.py`），并把 `WECHAT_RPC_BASE_URL` 指向该服务；默认发送端点是 `/messages/send`。

## 🐳 使用 Docker Compose 部署整套服务

如果你希望把 API、Celery worker、Celery Beat、PostgreSQL 和 Redis
全部放进容器里运行，使用 `docker-compose.prod.yml`。

1. 复制容器部署专用环境变量文件。
2. 构建镜像并启动所有服务。
3. 确认 `migrate` 一次性迁移任务执行成功。
4. 打开 API 文档。

```bash
cp .env.docker.example .env.docker
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs migrate
```

打开 `http://127.0.0.1:8000/docs`。

这份生产 compose 文件包含以下服务：

- `postgres`：带持久化 volume 的 PostgreSQL 17
- `redis`：作为 Celery broker 和 result backend 的 Redis 8
- `migrate`：一次性 Alembic 迁移任务，成功后其他应用服务才会启动
- `api`：由 `uvicorn` 提供服务的 FastAPI 应用
- `worker`：Celery worker 进程
- `beat`：Celery Beat 调度进程

现有的 `docker-compose.yml` 仍然只用于本地开发依赖服务。
如果要整套容器化部署，请使用 `docker-compose.prod.yml`。

## 🧬 使用这个 Starter

### 方式一：使用 GitHub Template

1. 在 GitHub 打开仓库页面。
2. 点击 `Use this template`。
3. 在你的账号或组织下创建新仓库。
4. 将生成的新仓库克隆到本地。

```bash
git clone <你的新仓库地址>
cd <你的项目目录>
uv sync --dev
```

### 方式二：直接克隆

```bash
git clone git@github.com:YangsonHung/forvix.git <你的项目目录>
cd <你的项目目录>
uv sync --dev
```

### 建议的下一步

1. 如果你不想保留 `forvix` 这个包名，就重命名包和项目元信息。
2. 把示例异步任务和示例定时任务替换成自己的业务任务。
3. 在 `src/forvix/modules/` 下添加自己的功能模块。
4. 把现有测试和 CI 保留为项目基线。

## 🧱 特性

- FastAPI application factory 与版本化 API 路由
- 基于 `.env` 的 Pydantic Settings 配置
- SQLAlchemy 2.0 异步 ORM 基线
- Alembic 迁移环境
- 面向 PostgreSQL 的持久层
- 集成 fastapi-users，支持注册、JWT 登录和 `/users/me`
- Celery worker 接线与 `sync_active_connections` Beat 调度
- 基于 Redis 的任务队列配置
- liveness / readiness 健康检查
- 已配置 pytest、pytest-asyncio、Ruff 和 mypy
- 本地 PostgreSQL 与 Redis 的 Docker Compose 支持
- 可选的 API、worker、beat、PostgreSQL、Redis 全量 Docker Compose 部署

## 🧩 技术栈

| 类别 | 技术 |
| --- | --- |
| 语言 | Python 3.14 |
| API 框架 | FastAPI |
| 配置 | Pydantic Settings |
| ORM | SQLAlchemy 2.0 Async |
| 数据库迁移 | Alembic |
| 数据库 | PostgreSQL |
| 任务队列 | Celery |
| Broker / Backend | Redis |
| 认证 | fastapi-users |
| 测试 | pytest、pytest-asyncio、httpx |
| 质量工具 | Ruff、mypy、pre-commit |
| 运行工具 | uv、uvicorn |

## 🖥 环境要求

- Python 3.14
- `uv`
- Docker 与 Docker Compose

## 🛠 常用命令

### Make 命令

```bash
make install     # 安装运行时和开发依赖
make install-hooks  # 安装 pre-commit 和 commit-msg 钩子
make dev         # 以热更新模式运行 FastAPI
make worker      # 启动 Celery worker
make beat        # 启动 Celery Beat
make lint        # 运行 Ruff 和 mypy
make test        # 运行测试并生成覆盖率
make upgrade     # 执行 Alembic 迁移
make downgrade   # 回滚最近一次 Alembic 迁移
```

### 开发检查命令

如果你想直接运行底层检查命令，而不是通过 `make`，可以使用下面这些命令：

```bash
uv run ruff check .      # 运行 lint 检查
uv run mypy src tests    # 运行类型检查
uv run pytest -q         # 运行测试
uv run cz check --message "feat(api): add example endpoint"  # 手动校验提交信息
```

## 🪝 提交规范

- Forvix 使用 Conventional Commits，并通过 `commit-msg` git 钩子强制校验
- 每个 clone 只需要执行一次 `make install-hooks`
- 推荐格式：`type(scope): 简短描述`
- 常用类型：`feat`、`fix`、`docs`、`refactor`、`test`、`build`、`ci`、`chore`

```text
feat(auth): add password reset endpoint
fix(tasks): handle broker connection timeout
docs(readme): explain how to install hooks
```

## ⚙️ 环境变量

| 变量 | 说明 |
| --- | --- |
| `APP__NAME` | 应用名称 |
| `APP__ENV` | 运行环境，例如 `local`、`test`、`production` |
| `APP__DEBUG` | 是否开启调试模式 |
| `APP__HOST` | FastAPI 监听地址 |
| `APP__PORT` | FastAPI 监听端口 |
| `DATABASE__URL` | PostgreSQL 连接串 |
| `REDIS__URL` | Redis 连接串 |
| `AUTH__SECRET` | JWT 签名密钥 |
| `AUTH__TOKEN_LIFETIME_SECONDS` | JWT 有效期 |
| `TASK__QUEUE_NAME` | 默认 Celery 队列名 |
| `TASK__EAGER` | 是否同步执行任务，测试环境很有用 |
| `TASK__HEARTBEAT_MINUTE` | `sync_active_connections` 的 Beat cron 分钟表达式 |
| `LLM__DEFAULT_MODEL_KEY` | 自动回复默认使用的内部模型 key |
| `LLM__DEFAULT_PROVIDER` | 默认 LiteLLM provider 名称 |
| `LLM__DEFAULT_MODEL_NAME` | 数据库没有覆盖配置时使用的 provider 模型名，默认是 `deepseek-reasoner` |
| `LLM__DEFAULT_API_KEY_REF` | 存放模型密钥的环境变量名 |
| `DEEPSEEK_API_KEY` | 默认由 `LLM__DEFAULT_API_KEY_REF` 引用的示例模型密钥 |
| `LLM__DEFAULT_API_BASE` | 可选的 provider 自定义 base URL。DeepSeek 示例使用 `https://api.deepseek.com` |
| `LLM__REQUEST_TIMEOUT_SECONDS` | 回复生成请求超时时间 |
| `RPC__SYNC_INTERVAL_SECONDS` | worker / mock 使用的增量同步周期 |
| `RPC__REQUEST_TIMEOUT_SECONDS` | 平台 RPC 请求超时时间 |
| `WECHAT_WEBHOOK_SECRET` | 校验微信入站 webhook HMAC 签名的密钥 |
| `WECHAT_RPC_BASE_URL` | 可选：覆盖微信出站回复所调用的桥接服务 base URL |
| `WECHAT_RPC_SEND_PATH` | 可选：覆盖微信桥接服务发送端点路径（默认 `/messages/send`） |
| `STREAM__REDIS_CHANNEL_PREFIX` | 会话流事件的 Redis pub/sub 前缀 |
| `LOGGING__LEVEL` | 应用日志级别 |
| `LOGGING__JSON_LOGS` | 是否输出 JSON 日志 |

如果使用容器化部署，建议从 `.env.docker.example` 开始，这样数据库和 Redis
地址会直接指向 Compose 服务名，而不是 `localhost`。

## 🔌 API 基线

- `GET /api/v1/health/live`
- `GET /api/v1/health/ready`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/jwt/login`
- `POST /api/v1/auth/jwt/logout`
- `GET /api/v1/users/me`
- `GET /api/v1/settings/agent`
- `PATCH /api/v1/settings/agent`
- `GET /api/v1/conversations`
- `GET /api/v1/conversations/{conversation_id}`
- `GET /api/v1/conversations/{conversation_id}/messages`
- `POST /api/v1/conversations/{conversation_id}/messages`
- `GET /api/v1/conversations/{conversation_id}/events`
- `GET /api/v1/platforms/{platform}/webhook/debug-credentials`（需要 Bearer 鉴权，用于 webhook 调试引导）
- `POST /api/v1/platforms/{platform}/simulate-incoming`（需要 Bearer 鉴权，仅 local/test 可用，内置 10 条模拟消息）
- `POST /api/v1/platforms/{platform}/webhook`（需要 `X-Signature`、`X-Timestamp`、`X-Nonce`）

## 🗺 项目结构

```text
forvix/
├── src/forvix/   # 应用源码主包
│   ├── api/      # API 路由聚合与版本路由
│   ├── core/     # 配置、日志、生命周期、异常、安全等基础设施
│   ├── db/       # engine、session、模型基类与数据库模型
│   ├── modules/  # 按业务领域组织的功能模块
│   └── common/   # 共享 schema 与可复用工具
├── tests/        # API、集成、任务测试
├── alembic/      # 数据库迁移环境与版本脚本
├── .github/      # CI 工作流和仓库自动化
├── Dockerfile
├── docker-compose.prod.yml
├── pyproject.toml
├── docker-compose.yml
└── README.md
```

## 📦 业务代码放置位置

- 新增业务功能：`src/forvix/modules/`
- 新增 API 路由：在模块内定义后，通过 `src/forvix/api/` 统一注册
- 新增数据库模型：`src/forvix/db/models/`，或者模块内定义并提供统一导入路径
- 新增配置项：`src/forvix/core/config.py`
- 新增异步任务 / 定时任务：`src/forvix/modules/tasks/`
- 新增测试：`tests/` 下对应分类目录

对大多数项目来说，主要开发区域会是：

```text
src/forvix/modules/
```

## 🧭 推荐开发约定

- `core/` 只放基础设施，不放具体业务逻辑
- `modules/` 是主要业务开发区域
- `api/` 负责统一组装路由，不建议把注册逻辑散落在 `main.py`
- `common/` 只放真正跨模块可复用的通用代码

## ➕ 如何新增一个业务模块

下面用一个最小的 `orders` 模块说明推荐接线方式。

### 1. 新建模块目录

```text
src/forvix/modules/orders/
├── __init__.py
├── router.py
└── schemas.py
```

### 2. 在模块内定义路由

```python
# src/forvix/modules/orders/router.py
from fastapi import APIRouter

router = APIRouter()


@router.get("/orders")
async def list_orders() -> list[dict[str, str]]:
    return [{"id": "order_1", "status": "pending"}]
```

### 3. 在 API 聚合层统一挂载

```python
# src/forvix/api/v1/routes.py
from forvix.modules.orders.router import router as orders_router

router.include_router(orders_router, tags=["orders"])
```

### 推荐模式

- 每个模块优先自包含 `router.py`、`schemas.py`、`service.py`
- 路由层只负责请求与响应，业务逻辑尽量下沉到模块 service
- 模块接入统一通过 `src/forvix/api/` 聚合，不要在 `main.py` 到处分散注册
- 如果模块拥有自己的模型或任务，可以继续在模块内拆 `models.py`、`tasks.py`

## ⏱ Celery 示例

- `forvix.tasks.example_async_task` 是模板级异步任务示例
- `forvix.tasks.example_scheduled_task` 是模板级定时任务示例
- Celery Beat 默认每 5 分钟执行一次示例定时任务
- 在真实业务项目里，通常会把这两个示例替换成自己的任务

## 🧪 测试

```bash
uv run pytest --cov
```

## 🤝 贡献指南

提交 Pull Request 之前，请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 🛡 行为准则

本项目遵循 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 🔒 安全策略

漏洞披露和安全问题报告方式请参考 [SECURITY.md](SECURITY.md)。

## 📝 变更记录

所有重要变更都记录在 [CHANGELOG.md](CHANGELOG.md)。

## 📄 许可证

本项目采用 MIT License，详见 [LICENSE](LICENSE)。
