# 技术设计：智能分析消息回复 Agent

**文档版本**：v1.0  
**适用仓库**：`EchoAgent`  
**最后更新**：2026-03-09  
**关联文档**：

- [PRD_智能分析消息回复Agent.md](/Users/yangsonhung/Projects/work/EchoAgent/PRD/PRD_智能分析消息回复Agent.md)
- [AI_Grok_response_PRD.md](/Users/yangsonhung/Projects/work/EchoAgent/PRD/AI_Grok_response_PRD.md)
- [AI_Claude_response_PRD.md](/Users/yangsonhung/Projects/work/EchoAgent/PRD/AI_Claude_response_PRD.md)

## 1. 文档目的

本文档用于把原始 PRD 转换成可以落到当前仓库结构上的技术方案，重点回答以下问题：

1. 这个项目的 MVP 应该如何实现。
2. 当前仓库哪些基础设施可以复用，哪些必须调整。
3. 为了后续切换模型，抽象层应该放在哪一层。
4. 为什么当前阶段不把 `LangGraph` 作为核心基础设施。

## 2. 当前仓库基线

当前仓库已经具备一套前后端分离骨架，但业务功能基本未实现。

### 2.1 前端基线

- 技术栈：React 19 + TypeScript + Vite + TanStack Router + TanStack Query
- 已有能力：
  - 路由骨架
  - i18n 基础设施
  - OpenAPI 生成脚本
  - Vitest / Playwright 基础脚手架
- 当前状态：
  - 首页仍是 starter 页面
  - 没有登录、设置、会话列表、对话页等业务页面

### 2.2 后端基线

- 技术栈：FastAPI + SQLAlchemy Async + Alembic + Redis + Celery
- 已有能力：
  - 应用工厂
  - 数据库会话
  - Redis 生命周期
  - Celery worker / beat
  - 健康检查
- 当前状态：
  - 认证基于 `fastapi-users`
  - 用户模型是 email 风格
  - 任务模块仅有示例任务
  - 没有平台接入、会话、消息、回复链路

### 2.3 当前仓库与 PRD 的关键差距

| 主题 | 当前仓库 | PRD 要求 | 设计结论 |
| --- | --- | --- | --- |
| 登录注册 | `fastapi-users` + email | email + 密码规则 | 现有认证骨架可直接复用 |
| 会话与消息 | 无 | 历史会话列表 + 完整消息流 | 需要新增领域模型 |
| 自动回复 | 无 | 自动 / 人工切换 | 需要新增任务链路和状态控制 |
| 流式输出 | 无 | 前端实时展示生成过程 | 需要新增 SSE + 事件总线 |
| 平台接入 | 无 | 抖音 / 小红书 / 微信 | 需要设计统一 RPC 适配层 |
| 模型调用 | 无 | 人设 + 风格 + 上下文生成回复 | 需要新增 LLM Gateway |

## 3. 设计原则

### 3.1 先做确定性业务流，再考虑 Agent 编排

原始 PRD 的核心流程是固定顺序：

```text
获取聊天记录 -> 组装上下文 -> 调用 LLM -> 发送回复
```

因此 MVP 先采用普通后端编排，不以 `LangGraph` 作为核心。

### 3.2 模型切换能力通过网关抽象解决

为后续切换 OpenAI、Anthropic、Gemini、DeepSeek 等模型，核心做法是：

- 统一内部消息格式
- 统一模型调用接口
- 统一模型配置注册
- 把供应商差异限制在 `modules/llm/` 内

### 3.3 业务状态保存在数据库，不依赖框架内存状态

会话、消息、游标、任务状态、自动回复开关等核心状态全部保存到 PostgreSQL。  
Redis 只承担缓存、锁、事件发布、任务队列职责。

### 3.4 优先复用现有仓库骨架

- 保留 `FastAPI + SQLAlchemy + Alembic + Celery + Redis`
- 保留前端 `TanStack Router + TanStack Query`
- 保留现有 OpenAPI 生成客户端流程
- 第一阶段不做包名 `forvix` 重命名，避免无关改动扩大范围

## 4. 技术选型结论

## 4.1 MVP 推荐技术栈

### 后端

- FastAPI
- SQLAlchemy Async
- Alembic
- PostgreSQL
- Redis
- Celery + Celery Beat
- LiteLLM
- 可选少量 LangChain 组件，不使用 LangChain Agent

### 前端

- React 19
- TanStack Router
- TanStack Query
- Axios
- EventSource 或基于 fetch 的 SSE 封装

## 4.2 关于 LangGraph、LangChain、LiteLLM 的结论

### 当前阶段不选 LangGraph 作为核心

原因：

- PRD 当前是固定业务流，不是动态 agent 决策系统
- 复杂度主要来自任务调度、数据一致性、RPC 适配、流式事件，不是 agent orchestration
- 就算使用 LangGraph，业务主状态仍然必须落在 PostgreSQL

### LangChain 的定位

如果后续需要这些能力，可以局部引入：

- PromptTemplate
- 结构化输出解析
- 模型调用统一接口

但当前不建议引入 LangChain Agent / Tool Calling Loop 作为基础设施。

### LiteLLM 的定位

为“后续切模型”提供最低成本的供应商抽象，默认实现建议基于 LiteLLM：

- 统一调用不同模型供应商
- 统一流式接口
- 统一 usage 元信息
- 支持 fallback / router 的扩展空间

## 5. 总体架构

```text
┌────────────────────┐
│ React Web App      │
│ 登录/设置/会话/对话 │
└─────────┬──────────┘
          │ HTTP / SSE
          ▼
┌────────────────────┐
│ FastAPI API        │
│ Auth / Settings    │
│ Conversations      │
│ Messages / SSE     │
└───────┬─────┬──────┘
        │     │
        │     └──────────────────────┐
        │                            │
        ▼                            ▼
┌──────────────┐              ┌──────────────┐
│ PostgreSQL   │              │ Redis        │
│ 用户/会话/消息 │              │ Queue/PubSub │
└──────┬───────┘              └──────┬───────┘
       │                              │
       │                              ▼
       │                      ┌──────────────┐
       │                      │ Celery/Beat  │
       │                      │ 轮询/生成/发送 │
       │                      └──────┬───────┘
       │                             │
       │              ┌──────────────┴──────────────┐
       │              ▼                             ▼
       │      ┌──────────────┐              ┌──────────────┐
       │      │ 平台 RPC 适配层 │              │ LLM Gateway   │
       │      │ 抖音/小红书/微信 │              │ LiteLLM       │
       │      └──────────────┘              └──────────────┘
```

## 6. 后端模块设计

建议按现有 `backend/src/forvix/modules/` 扩展。

| 模块 | 目录建议 | 责任 |
| --- | --- | --- |
| `auth` | `modules/auth/` | 用户注册、登录、JWT、当前用户 |
| `agent_profiles` | `modules/agent_profiles/` | 人设、风格、全局自动回复开关、默认平台、默认模型 |
| `platforms` | `modules/platforms/` | 平台 RPC 适配、消息拉取、消息发送 |
| `conversations` | `modules/conversations/` | 会话列表、消息列表、会话详情、消息落库 |
| `reply_engine` | `modules/reply_engine/` | 上下文组装、prompt 构建、回复后处理 |
| `llm` | `modules/llm/` | 模型抽象、模型配置、LiteLLM 实现、fallback |
| `streaming` | `modules/streaming/` | SSE 事件、Redis pub/sub 转发 |
| `tasks` | `modules/tasks/` | 定时轮询、自动回复、发送任务、失败重试 |

## 7. 认证与用户设计

## 7.1 结论

当前仓库的 `fastapi-users + email` 方案与修订后的 PRD 基本兼容，建议直接沿用，原因是：

- 当前认证、用户模型、测试样例本身已经围绕 email 构建
- `fastapi-users` 已经提供注册、JWT 登录、当前用户接口骨架
- 当前密码哈希与认证链路已经接入 `pwdlib[argon2]`

因此建议：

- 保留现有 `fastapi-users` 的注册 / 登录 / 当前用户路由骨架
- 保留 `pwdlib[argon2]` 作为密码哈希工具
- 只在现有实现上补充展示名、错误文案、前端页面适配

## 7.2 邮箱与密码规则

### 邮箱

- 必须是合法邮箱格式
- 唯一
- 使用 `fastapi-users` 的 email 用户体系

### 密码

- 正则建议：`^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$`

## 7.3 鉴权方式

MVP 推荐：

- `JWT access token`
- 前端以 `Bearer token` 调用 API
- token 持久化到浏览器本地存储

说明：

- 这对当前分离式前后端开发成本最低
- 若后续进入生产，可升级为 `refresh token + HttpOnly cookie`

## 8. 领域模型与数据表设计

以下为 MVP 建议最小集合。

## 8.1 users

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | UUID | 主键 |
| `email` | varchar | 唯一邮箱 |
| `hashed_password` | varchar | 密码哈希 |
| `is_active` | boolean | 是否启用 |
| `is_superuser` | boolean | 是否超级用户 |
| `is_verified` | boolean | 是否已验证 |
| `full_name` | varchar nullable | 展示名 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

## 8.2 agent_profiles

每个用户一个配置档。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | UUID | 主键 |
| `user_id` | UUID | 唯一外键 |
| `persona_prompt` | text | 人设描述 |
| `style_prompt` | text | 回复风格 |
| `preset_name` | varchar nullable | 预设人设名 |
| `active_platform` | varchar | 当前平台，`douyin/xiaohongshu/wechat` |
| `auto_reply_enabled` | boolean | 全局自动回复开关 |
| `default_model_key` | varchar | 默认模型别名 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

## 8.3 platform_connections

用于保存平台或 RPC 服务的接入配置。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | UUID | 主键 |
| `user_id` | UUID | 所属用户 |
| `platform` | varchar | 平台类型 |
| `rpc_base_url` | varchar | RPC 服务地址 |
| `rpc_auth_type` | varchar | 认证方式 |
| `rpc_auth_secret_ref` | varchar | 凭证引用名，不直接存明文 |
| `is_active` | boolean | 是否启用 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

## 8.4 conversations

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | UUID | 主键 |
| `user_id` | UUID | 所属用户 |
| `platform` | varchar | 平台 |
| `remote_conversation_id` | varchar | 远端会话 ID |
| `title` | varchar nullable | 会话标题 |
| `last_message_at` | timestamptz | 最新消息时间 |
| `last_remote_cursor` | varchar nullable | 增量模式游标 |
| `sync_mode` | varchar | `incremental/full` |
| `status` | varchar | `active/archived/error` |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

唯一约束建议：

- `user_id + platform + remote_conversation_id`

## 8.5 messages

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | UUID | 主键 |
| `conversation_id` | UUID | 所属会话 |
| `remote_message_id` | varchar nullable | 远端消息 ID |
| `message_fingerprint` | varchar | 去重指纹 |
| `sender_type` | varchar | `platform_user/agent/human/system` |
| `role` | varchar | `user/assistant/system` |
| `content` | text | 文本内容 |
| `raw_payload` | jsonb | 原始 RPC 返回 |
| `status` | varchar | `received/generating/sent/failed` |
| `occurred_at` | timestamptz | 消息实际发生时间 |
| `created_at` | timestamptz | 入库时间 |

唯一约束建议：

- `conversation_id + message_fingerprint`

若远端没有稳定消息 ID，则用以下字段哈希生成 `message_fingerprint`：

- 平台
- 会话 ID
- 发送方
- 时间戳
- 消息内容

## 8.6 reply_jobs

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | UUID | 主键 |
| `conversation_id` | UUID | 所属会话 |
| `trigger_message_id` | UUID | 触发回复的消息 |
| `mode` | varchar | `auto/manual` |
| `status` | varchar | `queued/generating/sending/sent/failed/cancelled` |
| `model_key` | varchar | 使用的模型别名 |
| `prompt_snapshot` | text | 当次 prompt 快照 |
| `response_text` | text nullable | 最终回复 |
| `error_code` | varchar nullable | 错误码 |
| `error_message` | text nullable | 错误信息 |
| `retry_count` | int | 重试次数 |
| `started_at` | timestamptz nullable | 开始时间 |
| `finished_at` | timestamptz nullable | 结束时间 |
| `created_at` | timestamptz | 创建时间 |

## 8.7 llm_configs

该表保存“业务可选模型配置”，不直接保存明文 API Key。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | UUID | 主键 |
| `model_key` | varchar | 业务内部模型别名，唯一 |
| `provider` | varchar | `openai/anthropic/gemini/deepseek/openrouter` |
| `model_name` | varchar | 供应商真实模型名 |
| `api_base` | varchar nullable | 自定义 base URL |
| `api_key_ref` | varchar | 对应环境变量名或密钥管理引用 |
| `temperature` | numeric | 默认温度 |
| `max_tokens` | int nullable | 默认最大输出 |
| `streaming_enabled` | boolean | 是否支持流式 |
| `fallback_model_key` | varchar nullable | 失败时回退模型 |
| `is_active` | boolean | 是否启用 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

## 9. 模型抽象设计

## 9.1 设计目标

业务层只关心“生成回复”，不直接感知供应商 SDK。

## 9.2 核心接口

建议定义统一网关接口：

```python
class LLMGateway(Protocol):
    async def generate(self, request: GenerateReplyRequest) -> GenerateReplyResult: ...
    async def stream(self, request: GenerateReplyRequest) -> AsyncIterator[StreamChunk]: ...
```

### `GenerateReplyRequest`

- `model_key`
- `system_prompt`
- `messages`
- `temperature`
- `max_tokens`
- `metadata`

### `StreamChunk`

- `delta`
- `finish_reason`
- `usage`
- `provider`
- `model`

## 9.3 默认实现

### LiteLLMAdapter

- 根据 `model_key` 读取 `llm_configs`
- 将内部消息格式转换为 LiteLLM 输入
- 统一处理流式和非流式返回
- 统一错误映射

### 可选 LangChainAdapter

后续如果需要 PromptTemplate 或结构化输出，可以新增 `LangChainAdapter`，但业务层调用方式不变。

## 9.4 模型切换策略

### 切换路径

1. 在 `llm_configs` 中新增一条模型配置。
2. 修改 `agent_profiles.default_model_key` 或系统默认值。
3. 不改业务代码，不改回复流程。

### 回退策略

- 主模型失败时读取 `fallback_model_key`
- 回退失败则标记 `reply_jobs.failed`
- 将错误事件推给前端，同时写日志

### 最小公共能力

MVP 只依赖这些供应商共性能力：

- 文本输入
- 文本输出
- 流式输出
- usage 元数据

不在 MVP 中依赖：

- 工具调用
- function calling
- 多模态输入
- graph state

## 10. 平台 RPC 适配设计

每个平台适配器实现统一接口：

```python
class PlatformAdapter(Protocol):
    async def list_conversations(self, connection: PlatformConnection) -> list[RemoteConversation]: ...
    async def fetch_messages(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        sync_mode: str,
        cursor: str | None,
    ) -> FetchMessagesResult: ...
    async def send_reply(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        content: str,
        dedupe_key: str,
    ) -> SendReplyResult: ...
```

## 10.1 增量模式 A

```text
首次全量 -> 保存历史 + 保存 cursor
后续增量 -> 仅取新消息 -> 追加落库 -> 更新 cursor
```

## 10.2 全量模式 B

```text
每次拉取完整消息 -> 通过 message_fingerprint 去重 -> 仅写入新增消息
```

## 10.3 去重要求

- 优先使用远端 message id
- 无 message id 时使用 fingerprint
- 发送回复时要求传入 `dedupe_key`

## 11. 核心业务流程

## 11.1 自动回复流程

```text
Celery Beat 定时触发
-> 扫描活跃用户和平台连接
-> 拉取会话/消息
-> 新消息落库
-> 判断全局 auto_reply_enabled
-> 为最新待回复消息创建 reply_job
-> 调用 LLM Gateway 流式生成
-> 将 token 增量发布到 Redis pub/sub
-> 生成完成后保存 assistant 消息
-> 调平台 RPC 发送回复
-> 更新 reply_job 状态
```

## 11.2 人工回复流程

```text
前端切到人工模式
-> 自动回复开关关闭
-> 用户输入消息并发送
-> API 写入 human/assistant 消息草稿或发送记录
-> 异步任务调用平台 send_reply
-> 发送成功后标记 sent
```

## 11.3 流式展示流程

```text
Celery 任务收到 LLM token
-> 发布到 Redis channel: conversation:{id}:stream
-> FastAPI SSE 端点订阅 Redis channel
-> 前端 EventSource 收到 chunk
-> UI 增量刷新消息内容
-> 任务完成时发送 completed 事件
```

### 断线恢复

- 前端重新进入会话页时，先拉取数据库中的最终消息列表
- 若存在进行中的 `reply_job`，再重新订阅 SSE

## 12. API 设计

以下为 MVP API 建议。

## 12.1 Auth

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/jwt/login`
- `POST /api/v1/auth/jwt/logout`
- `GET /api/v1/users/me`

## 12.2 Agent Settings

- `GET /api/v1/settings/agent`
- `PATCH /api/v1/settings/agent`

请求体示例：

```json
{
  "persona_prompt": "你是一个温柔、耐心、回复简洁的品牌客服。",
  "style_prompt": "口语化、不过度营销。",
  "active_platform": "xiaohongshu",
  "auto_reply_enabled": true,
  "default_model_key": "reply-primary"
}
```

## 12.3 Conversations

- `GET /api/v1/conversations`
- `GET /api/v1/conversations/{conversation_id}`
- `GET /api/v1/conversations/{conversation_id}/messages`
- `POST /api/v1/conversations/{conversation_id}/messages`

`POST /messages` 用于人工模式发送消息。

## 12.4 Streaming

- `GET /api/v1/conversations/{conversation_id}/events`

SSE 事件类型建议：

- `message_started`
- `message_delta`
- `message_completed`
- `message_failed`
- `job_status`

## 12.5 Internal / Ops

- `POST /api/v1/internal/platforms/sync`
- `POST /api/v1/internal/reply-jobs/{job_id}/retry`

内部接口默认不暴露给前端，仅供后台任务或管理入口使用。

## 13. 前端设计

## 13.1 路由建议

在 `frontend/src/routes/` 下新增：

- `login.tsx`
- `register.tsx`
- `app.tsx`
- `app/index.tsx`
- `app/settings.tsx`
- `app/conversations.$conversationId.tsx`

## 13.2 页面结构

### 登录页

- 邮箱输入框
- 密码输入框
- 注册入口
- 登录错误提示

### 注册页

- 邮箱输入框
- 密码输入框
- 实时规则校验

### 主工作台

左侧：

- 会话列表
- 当前用户信息
- 设置入口

右侧：

- 当前会话头部
- 自动 / 人工切换
- 消息列表
- 输入框
- 流式状态提示

### 设置页

- 人设输入框
- 风格输入框
- 预设人设选择
- 平台选择器
- 自动回复开关
- 模型选择器

## 13.3 前端状态管理

- TanStack Query 管理 HTTP 数据
- `authStore` 管理登录 token 和当前用户
- `EventSource` 管理会话级流式连接

建议：

- 会话列表、消息列表使用 Query
- 流式增量内容使用本地 UI state 叠加
- 收到 `message_completed` 后触发 query invalidate

## 13.4 OpenAPI 协同

当前前端已具备 OpenAPI 工具链，应作为正式协作方式：

1. 后端先补齐接口与 schema。
2. 前端执行 `pnpm openapi:generate`。
3. 前端统一使用生成的 hooks / client。

## 14. 安全、稳定性与可观测性

## 14.1 安全

- 密码只保存 Argon2 哈希
- RPC 凭证不明文入库，入库只存引用名
- 模型 API Key 通过环境变量或密钥管理服务注入
- 人工与自动回复操作写审计日志

## 14.2 稳定性

- 拉取消息与发送消息都要求幂等
- reply job 支持有限次重试
- Redis 不可用时 API 应降级返回明确错误
- LLM 流中断时可标记失败，不写入半条正式消息

## 14.3 可观测性

- 结构化日志记录以下字段：
  - `user_id`
  - `conversation_id`
  - `reply_job_id`
  - `platform`
  - `model_key`
  - `provider`
  - `status`
- 统计：
  - 每轮拉取消息数
  - LLM 生成耗时
  - 发送成功率
  - 回复失败率

## 15. 当前阶段不纳入 MVP 的内容

- LangGraph 工作流编排
- 多 Agent 协同
- RAG / 知识库检索
- 函数调用 / 工具调用
- 多租户模型密钥管理后台
- 单会话级自动回复覆盖策略
- 多模态消息输入

## 16. 风险与待确认项

以下事项在开发前应尽早确认，否则会阻塞接口设计：

1. RPC 拉取接口的真实返回格式。
2. RPC 是否提供稳定的会话 ID、消息 ID、cursor。
3. 不同平台的发送回复接口是否支持幂等键。
4. 平台消息是否有富文本、图片、表情、撤回等类型。
5. 自动回复是全局开关还是后续需要会话级覆盖。
6. 目标模型供应商是否固定，是否需要国内 / 海外双通道。

## 17. 里程碑建议

### 里程碑 1：能登录、能配置、能看到会话壳子

- 完成基于 `fastapi-users` 的 email 认证适配
- 完成设置页
- 完成主工作台布局

### 里程碑 2：能同步消息、能展示历史

- 完成平台适配 mock
- 会话与消息表落地
- 前后端列表和详情联通

### 里程碑 3：能自动回复、能人工接管

- 完成 reply engine
- 完成 LLM gateway
- 完成自动 / 人工切换

### 里程碑 4：能流式展示、能稳定重试

- 完成 SSE
- 完成失败重试与审计
- 完成关键测试
