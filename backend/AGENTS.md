# AGENTS.md

Backend 项目指引，供 Codex、Claude Code 和其他 agent 使用。

## 项目概况

这是 EchoAgent 的自动回复后端，当前职责包括：

- email 注册 / 登录 / 当前用户
- Agent 设置读写
- 会话与消息查询
- 人工发送消息
- 平台消息同步
- 自动回复生成与发送
- SSE 流式事件转发
- Celery worker / beat 运行时

当前技术栈：

- FastAPI
- Pydantic Settings
- SQLAlchemy 2.0 Async
- Alembic
- PostgreSQL
- Redis
- Celery
- fastapi-users
- LiteLLM

## Working Rules

- 始终使用 `uv` 管理依赖和执行命令。
- 优先修改源码和配置，不要直接手改缓存或生成文件。
- 业务事实状态必须保存在 PostgreSQL，不要把 Redis 当长期业务存储。
- 修改 API 契约后，需要提醒或同步前端重新执行 `cd frontend && pnpm openapi:generate`。
- 如果改动运行方式、环境变量或模块职责，同时检查：
  - `README.md`
  - `README.zh-CN.md`
  - `.env.example`
  - `.env.docker.example`
  - `AGENTS.md`

## Key Commands

```bash
uv sync --dev
uv run alembic upgrade head
uv run uvicorn forvix.main:create_app --factory --reload
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info
uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info
docker compose up -d
docker compose -f docker-compose.prod.yml up -d --build

uv run ruff check src tests
uv run mypy src tests
uv run pytest -q
```

## Important Paths

```text
src/forvix/main.py                    FastAPI app factory
src/forvix/api/                       路由聚合
src/forvix/core/                      配置、日志、生命周期、安全
src/forvix/db/                        session、base、数据库模型
src/forvix/modules/auth/              fastapi-users auth 相关逻辑
src/forvix/modules/users/             当前用户接口与 schema
src/forvix/modules/agent_profiles/    Agent 设置
src/forvix/modules/conversations/     会话、消息、人工发送
src/forvix/modules/platforms/         平台适配层与 mock adapter
src/forvix/modules/llm/               模型网关与 LiteLLM 适配
src/forvix/modules/reply_engine/      Prompt 构造与回复上下文
src/forvix/modules/streaming/         Redis pub/sub 与 SSE
src/forvix/modules/tasks/             Celery app、worker、runtime、jobs
tests/                                API、模块、任务测试
alembic/                              迁移环境与 revision
```

## Backend Structure Notes

### API 层

- `api/v1/routes.py` 统一挂载：
  - `/api/v1/auth/*`
  - `/api/v1/users/me`
  - `/api/v1/settings/agent`
  - `/api/v1/conversations/*`
  - `/api/v1/conversations/{id}/events`

### 数据模型

当前业务模型主要在 `db/models/`：

- `user.py`
- `agent_profile.py`
- `platform_connection.py`
- `conversation.py`
- `message.py`
- `reply_job.py`
- `llm_config.py`

### 业务模块

- `auth`
  - 基于 `fastapi-users + email`
- `agent_profiles`
  - persona、style、active_platform、auto_reply_enabled、default_model_key
- `conversations`
  - 列表、详情、消息列表、人工发送
- `platforms`
  - 统一平台接口
  - 当前默认是 mock adapter
- `llm`
  - `LLMGateway`
  - LiteLLM 默认实现
- `reply_engine`
  - 组装人设、风格、历史消息，生成模型请求
- `streaming`
  - 发布 `message_started / delta / completed / failed`
- `tasks`
  - `sync_active_connections`
  - `generate_reply_for_job`
  - `send_reply_for_job`
  - `retry_reply_delivery`

## Generated and Derived Files

默认不要手改：

- `uv.lock`
- `.mypy_cache/`
- `.pytest_cache/`
- `.ruff_cache/`
- `__pycache__/`

如果这些内容有问题，优先修正：

- Python 源码
- Alembic 迁移
- 配置文件

## Runtime Rules

- 自动回复主状态以数据库为准：
  - conversation
  - message
  - reply_job
  - agent_profile
  - llm_config
- Redis 只承担：
  - Celery broker / backend
  - pub/sub 流事件
- 新增自动回复链路时，优先保证：
  - 幂等
  - 可重试
  - 状态可审计
  - 前端可观察

## Environment Notes

本项目当前关键环境变量包括：

- `DATABASE__URL`
- `REDIS__URL`
- `AUTH__SECRET`
- `TASK__QUEUE_NAME`
- `TASK__HEARTBEAT_MINUTE`
- `LLM__DEFAULT_MODEL_KEY`
- `LLM__DEFAULT_PROVIDER`
- `LLM__DEFAULT_MODEL_NAME`
- `LLM__DEFAULT_API_KEY_REF`
- `DEEPSEEK_API_KEY`
- `RPC__SYNC_INTERVAL_SECONDS`
- `RPC__REQUEST_TIMEOUT_SECONDS`
- `STREAM__REDIS_CHANNEL_PREFIX`

如果改动这些变量，记得同步 README 和 example env 文件。

## Verification

按改动范围执行最小必要验证：

- Python 代码改动：
  - `uv run ruff check src tests`
  - `uv run mypy src tests`
  - `uv run pytest -q`
- 只改 API schema 或返回结构：
  - `uv run pytest -q`
  - 并提醒前端重新生成 OpenAPI client
- 只改文档或 env：
  - 检查 README、示例环境变量和启动命令是否一致

## Repository Notes

- Python 包名仍然是 `forvix`，不要因为产品名是 EchoAgent 就直接改 import root。
- 真实平台接入还没有落地，当前默认以 mock adapter 打通主链路。
- 如果后续增加新平台或新模型，不要把供应商细节扩散到 `conversations` 或 `reply_engine` 业务层。
