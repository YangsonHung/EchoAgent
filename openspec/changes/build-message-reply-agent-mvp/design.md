## Context

EchoAgent 当前仓库已经具备 React 前端和 FastAPI 后端脚手架，但核心业务能力仍缺失。前端存在路由、i18n、OpenAPI 生成链路和测试脚手架；后端存在 FastAPI 应用工厂、SQLAlchemy Async、Alembic、Redis、Celery、健康检查以及基于 `fastapi-users` 的 email 认证骨架。

这次 change 的目标不是从零设计一个全新框架，而是把现有 PRD、技术设计和开发任务清单收敛为可实施的 MVP 方案，并尽量复用当前仓库的技术基线。核心约束如下：

- 认证体系保持 `fastapi-users + email`
- 核心业务状态必须落在 PostgreSQL
- 自动回复链路需要支持同步远端消息、生成回复、发送回复和前端流式展示
- 模型接入层需要为后续切换供应商保留稳定接口

涉及的主要干系模块包括：

- `backend/src/forvix/api/`
- `backend/src/forvix/db/`
- `backend/src/forvix/modules/`
- `frontend/src/routes/`
- `frontend/src/lib/`
- `frontend/src/mocks/`

## Goals / Non-Goals

**Goals:**

- 在现有仓库内实现可用的 email 注册登录、Agent 配置、会话工作台和自动回复运行时。
- 用新增领域模型支撑会话、消息、平台连接、回复任务和模型配置。
- 使用 LiteLLM 抽象模型供应商差异，避免业务层直接依赖具体厂商 SDK。
- 使用 Celery + Redis 驱动后台同步、自动回复和发送流程。
- 使用 SSE 将自动回复流式进度推到前端工作台。
- 保持前后端通过 OpenAPI 契约协作，优先复用已有前端生成脚本。

**Non-Goals:**

- 不在 MVP 中引入 LangGraph、多 Agent 协同或复杂工具调用编排。
- 不在本次 change 中实现真实抖音、小红书、微信平台的完整生产接入。
- 不重命名现有 Python 包名 `forvix`。
- 不在本次 change 中实现 RAG、多模态输入或多租户密钥管理后台。

## Decisions

### 1. 认证继续沿用 `fastapi-users + email`

**Decision:** 保留现有 `fastapi-users` 认证骨架，围绕 email 注册、JWT 登录和 `GET /users/me` 对外提供账号能力。

**Rationale:** 当前仓库的用户模型、路由接法和测试都已经围绕 email 构建，直接沿用可以显著降低第一阶段改造成本，并避免自定义认证带来的额外安全和维护风险。

**Alternatives considered:**

- 自定义 username 认证：与最初 PRD 兼容，但会推翻现有后端实现和测试，收益低于成本。
- Session/Cookie 方案：可行，但前后端分离下第一版对接复杂度高于 Bearer Token。

### 2. 业务主状态保存在 PostgreSQL，Redis 只做运行时基础设施

**Decision:** 会话、消息、平台连接、Agent 设置、回复任务和模型配置全部落在 PostgreSQL；Redis 仅承担 Celery broker/backend、pub/sub 和短期运行时状态。

**Rationale:** 自动回复系统需要稳定恢复、审计、去重和幂等控制，数据库才是系统事实来源。Redis 更适合作为队列和事件通道，而不是长期业务状态存储。

**Alternatives considered:**

- 主要状态保存在 Redis：实现快，但不利于持久化、查询和审计。
- 依赖 LangGraph checkpointer：不适合作为业务主状态层，也会引入额外框架复杂度。

### 3. 模型接入层采用 LiteLLM 网关抽象

**Decision:** 在 `modules/llm/` 中定义统一的 `LLMGateway` 接口，默认实现采用 LiteLLM。

**Rationale:** 这个项目明确存在后续切模型的需求。LiteLLM 能统一供应商调用格式，业务层只需要依赖内部请求/响应模型，而不直接触碰 OpenAI、Anthropic 或其他厂商 SDK。

**Alternatives considered:**

- 直接调用单一厂商 SDK：实现最简单，但未来切模型时会把供应商耦合扩散到业务层。
- 用 LangChain 作为主模型层：可以做，但当前项目只需要供应商抽象和流式调用，LiteLLM 更轻。

### 4. 自动回复使用普通后端工作流，不引入 LangGraph

**Decision:** 自动回复链路由普通应用服务 + Celery 任务编排实现，不把 LangGraph 作为核心基础设施。

**Rationale:** 当前 PRD 的流程是确定性的同步、生成和发送链路，复杂度主要来自幂等、调度、SSE 和平台适配，而不是动态 agent 决策。先用普通后端工作流实现，后续若出现复杂分支再考虑升级编排框架。

**Alternatives considered:**

- LangGraph：适合更复杂的 agentic workflow，但当前阶段复杂度和收益不匹配。
- 纯同步请求链路：无法很好承载轮询、重试和流式生成。

### 5. 平台接入通过统一适配器接口和 mock 先行

**Decision:** 先定义 `PlatformAdapter` 抽象并实现 mock 适配器，再为真实平台预留独立模块。

**Rationale:** 真实 RPC 细节仍存在不确定性。先用 mock 打通会话同步、消息去重、自动回复和前端工作台，可以让 MVP 先稳定落地，同时减少被外部平台阻塞的风险。

**Alternatives considered:**

- 直接接真实平台：需求更真实，但会让整个 change 过早依赖外部协议和凭证。

### 6. 前后端契约通过 OpenAPI 生成链路统一

**Decision:** 后端在模块级 schemas 中维护请求/响应结构，前端通过现有 `openapi:generate` 生成客户端。

**Rationale:** 仓库已经存在 OpenAPI 工具链，继续沿用能减少手写请求代码和前后端字段漂移。

**Alternatives considered:**

- 前端手写 axios 请求：初期更快，但长期更容易出现契约偏差。

## Risks / Trade-offs

- [真实平台 RPC 协议仍不确定] → 先实现 mock adapter 和清晰的适配器边界，等协议明确后替换具体实现。
- [自动回复链路跨越 API、数据库、队列和 SSE，联调面较大] → 通过 reply job 状态模型、结构化日志和分层测试降低定位难度。
- [继续保留 `fastapi-users` 会带来其默认路由与表单格式约束] → 在前端和薄封装 schema 中显式适配，避免到处散落框架细节。
- [LiteLLM 新增外部依赖] → 将依赖范围限制在 `modules/llm/`，并保留替换实现的接口边界。
- [SSE 依赖 Redis pub/sub 和长连接管理] → 先支持最小事件集和断线重连，再逐步增强可靠性。

## Migration Plan

1. 初始化新的数据库模型和 Alembic 迁移，包括 `agent_profiles`、`platform_connections`、`conversations`、`messages`、`reply_jobs`、`llm_configs`。
2. 在现有 `auth` 模块上校准 email 注册、JWT 登录和当前用户接口行为，并同步前端登录流程。
3. 实现 Agent 设置、会话与消息 API，使前端工作台可以先在无自动回复情况下工作。
4. 引入 LiteLLM 与 `LLMGateway`，完成自动回复生成链路。
5. 接入 Celery 任务、平台 mock adapter 与 SSE 流式事件，打通完整演示链路。
6. 使用 OpenAPI 重新生成前端客户端并补充测试。

**Rollback strategy:**

- 若自动回复运行时存在问题，可先关闭自动回复任务和 SSE 入口，仅保留认证、设置和会话只读能力。
- 若 LiteLLM 接入不稳定，可在 `LLMGateway` 内暂时切回单一模型适配实现，而不影响业务层接口。

## Open Questions

- 真实 RPC 是否提供稳定的会话 ID、消息 ID 和增量 cursor。
- 平台发送接口是否支持幂等键和失败重试语义。
- 自动/人工模式是否只做全局开关，还是后续需要会话级覆盖。
- 第一批默认支持哪些模型供应商，以及是否需要国内/海外双通道。
- 前端展示名优先显示 `full_name` 还是 email 前缀。
