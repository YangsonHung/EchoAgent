## Why

EchoAgent 当前只有前后端脚手架，尚未形成可用的消息回复产品能力。现在需要把既有 PRD、技术设计和开发任务收敛成一条可实施的变更，让团队能够围绕统一的范围、能力边界和实现顺序推进 MVP。

## What Changes

- 新增基于 `fastapi-users + email` 的账号注册、登录和当前用户能力，并与前端登录态对齐。
- 新增 Agent 配置能力，支持维护人设、回复风格、当前平台、自动回复开关和默认模型。
- 新增会话工作台能力，支持会话列表、消息历史查看、自动/人工模式切换和人工发送消息。
- 新增自动回复运行时能力，支持平台消息同步、LLM 生成回复、回复发送、流式事件推送和失败重试。
- 统一模型调用抽象，默认采用 LiteLLM 作为多模型接入层，为后续切换模型保留稳定接口。

## Capabilities

### New Capabilities

- `email-authentication`: 使用 email 账号体系提供注册、JWT 登录、当前用户查询和前端登录态持久化。
- `agent-configuration`: 提供 Agent 设置读写能力，包括人设、风格、平台、自动回复开关和默认模型。
- `conversation-workbench`: 提供会话列表、消息列表、会话详情、人工回复输入和主工作台双栏界面。
- `automated-reply-runtime`: 提供平台消息同步、自动回复任务、模型调用、SSE 流式推送和发送状态管理。

### Modified Capabilities

- None.

## Impact

- Affected code:
  - `backend/src/forvix/api/`
  - `backend/src/forvix/db/`
  - `backend/src/forvix/modules/`
  - `frontend/src/routes/`
  - `frontend/src/lib/`
  - `frontend/src/mocks/`
- APIs:
  - `POST /api/v1/auth/register`
  - `POST /api/v1/auth/jwt/login`
  - `POST /api/v1/auth/jwt/logout`
  - `GET /api/v1/users/me`
  - Agent settings, conversations, messages, SSE endpoints
- Data model:
  - 新增 `agent_profiles`、`platform_connections`、`conversations`、`messages`、`reply_jobs`、`llm_configs`
- Dependencies:
  - 新增 LiteLLM
  - 继续使用 FastAPI、SQLAlchemy、Alembic、Redis、Celery、TanStack Router/Query、OpenAPI 生成链路
