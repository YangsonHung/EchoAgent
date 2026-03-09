# 开发任务清单：智能分析消息回复 Agent

**适用仓库**：`EchoAgent`  
**最后更新**：2026-03-09  
**对应设计**： [技术设计_智能分析消息回复Agent.md](/Users/yangsonhung/Projects/work/EchoAgent/PRD/技术设计_智能分析消息回复Agent.md)

## 1. 使用说明

本清单按当前仓库结构拆分，目标是让任务可以直接映射到实际目录与文件。  
默认前提：

- 保留当前 `backend` 与 `frontend` 双目录结构
- 保留 `FastAPI + Celery + Redis + PostgreSQL`
- 第一阶段不引入 `LangGraph`
- 模型网关默认走 `LiteLLM`

## 2. 实施顺序总览

建议按以下顺序推进：

1. 后端认证改造
2. 后端数据模型与迁移
3. Agent 设置与平台连接
4. 会话与消息 API
5. LLM 网关
6. 自动回复任务链路
7. SSE 流式通道
8. 前端登录与工作台
9. 前端设置页与会话页
10. OpenAPI 客户端与联调
11. 测试、监控、部署

## 3. Phase 0：基线整理

## 任务 0.1：冻结当前 starter 行为，明确替换范围

**目标目录**

- `backend/src/forvix/`
- `frontend/src/`

**任务项**

- 标记当前认证、任务、首页仅为脚手架用途
- 明确哪些代码保留，哪些代码后续删除或替换
- 确认包名 `forvix` 本阶段不重命名

**完成标准**

- 团队对“保留骨架，不做包名重构”达成一致

## 任务 0.2：补齐环境变量设计

**目标文件**

- `backend/.env.example`
- `backend/src/forvix/core/config.py`

**任务项**

- 增加 LLM、平台 RPC、SSE 相关配置
- 增加默认模型别名与日志级别配置

**建议新增配置**

- `LLM__DEFAULT_MODEL_KEY`
- `LLM__REQUEST_TIMEOUT_SECONDS`
- `RPC__SYNC_INTERVAL_SECONDS`
- `RPC__REQUEST_TIMEOUT_SECONDS`
- `STREAM__REDIS_CHANNEL_PREFIX`

**完成标准**

- 本地开发所需环境变量可通过 `.env.example` 完整表达

## 4. Phase 1：后端认证改造

## 任务 1.1：保留并校准 `fastapi-users` 认证接口

**目标文件**

- `backend/src/forvix/api/v1/routes.py`
- `backend/src/forvix/modules/auth/backend.py`
- `backend/src/forvix/modules/auth/manager.py`
- `backend/tests/api/test_auth.py`

**任务项**

- 保留基于 email 的注册、登录、`/users/me` 路由
- 明确前端对接现有 `fastapi-users` 路由约定
- 补齐或确认 `/auth/jwt/logout` 的对接方式
- 清理仅用于脚手架演示但与业务无关的认证代码

**完成标准**

- API 对外暴露与 PRD 一致的 email 登录流程

## 任务 1.2：校准用户模型与展示名字段

**目标文件**

- `backend/src/forvix/db/models/user.py`
- `backend/src/forvix/db/models/__init__.py`
- `backend/alembic/versions/*.py`

**任务项**

- 复用 `SQLAlchemyBaseUserTableUUID` 的 email 用户体系
- 保留 `full_name` 作为展示名字段
- 校准时间戳、唯一约束与必要索引
- 如字段有调整则生成 Alembic 迁移

**字段建议**

- `id`
- `email`
- `hashed_password`
- `is_active`
- `is_superuser`
- `is_verified`
- `full_name`
- `created_at`
- `updated_at`

**完成标准**

- 数据库用户模型与 `fastapi-users + email` 方案一致

## 任务 1.3：对齐注册 / 登录 / 当前用户接口行为

**目标目录**

- `backend/src/forvix/modules/auth/`

**建议新增文件**

- `schemas.py`
- `validators.py`

**任务项**

- 校准注册接口字段为 `email`、`password`、`full_name`
- 校准密码规则与 PRD 一致
- 明确登录接口使用 `fastapi-users` 的 form 登录约定
- 明确前端当前用户接口使用 `GET /users/me`
- 如有必要，补充薄封装 schema 或错误文案映射

**完成标准**

- 用户可通过邮箱注册并登录
- 规则校验与 PRD 一致

## 任务 1.4：补认证测试

**目标文件**

- `backend/tests/api/test_auth.py`
- `backend/tests/conftest.py`

**任务项**

- 覆盖成功注册
- 覆盖重复邮箱
- 覆盖非法邮箱
- 覆盖非法密码
- 覆盖登录成功 / 失败
- 覆盖 `GET /users/me`

**完成标准**

- 认证相关测试通过

## 5. Phase 2：后端领域模型与迁移

## 任务 2.1：新增 Agent 配置与平台连接模型

**目标文件**

- `backend/src/forvix/db/models/agent_profile.py`
- `backend/src/forvix/db/models/platform_connection.py`
- `backend/src/forvix/db/models/__init__.py`
- `backend/alembic/versions/*.py`

**任务项**

- 新增 `agent_profiles`
- 新增 `platform_connections`
- 建立用户一对一 / 一对多关系

**完成标准**

- 用户可保存人设、风格、平台、默认模型、自动回复开关

## 任务 2.2：新增会话、消息、回复任务模型

**目标文件**

- `backend/src/forvix/db/models/conversation.py`
- `backend/src/forvix/db/models/message.py`
- `backend/src/forvix/db/models/reply_job.py`
- `backend/src/forvix/db/models/llm_config.py`
- `backend/alembic/versions/*.py`

**任务项**

- 建立 `conversations`
- 建立 `messages`
- 建立 `reply_jobs`
- 建立 `llm_configs`
- 增加必要索引与唯一约束

**关键约束**

- `user_id + platform + remote_conversation_id`
- `conversation_id + message_fingerprint`
- `model_key` 唯一

**完成标准**

- 所有核心业务状态可落库

## 任务 2.3：补模型工厂与测试辅助

**目标文件**

- `backend/tests/conftest.py`
- `backend/tests/factories/` 或 `backend/tests/helpers/`

**任务项**

- 增加用户、配置、会话、消息工厂
- 为后续 API / task 测试提供复用数据构造工具

**完成标准**

- 后续测试可快速构造业务数据

## 6. Phase 3：Agent 设置与配置 API

## 任务 3.1：实现 Agent Settings API

**目标目录**

- `backend/src/forvix/modules/agent_profiles/`

**建议新增文件**

- `router.py`
- `schemas.py`
- `service.py`
- `repository.py`

**任务项**

- `GET /settings/agent`
- `PATCH /settings/agent`
- 支持更新：
  - 人设
  - 风格
  - 预设名
  - 当前平台
  - 自动回复开关
  - 默认模型别名

**完成标准**

- 前端可以读取与保存用户配置

## 任务 3.2：实现平台连接管理 API

**目标目录**

- `backend/src/forvix/modules/platforms/`

**建议新增文件**

- `router.py`
- `schemas.py`
- `service.py`

**任务项**

- 新增 / 修改平台连接
- 验证连接配置合法性
- 支持启用 / 停用连接

**完成标准**

- 平台配置可通过 API 管理

## 7. Phase 4：平台 RPC 适配层

## 任务 4.1：定义平台抽象接口

**目标文件**

- `backend/src/forvix/modules/platforms/base.py`
- `backend/src/forvix/modules/platforms/types.py`
- `backend/src/forvix/modules/platforms/registry.py`

**任务项**

- 定义 `PlatformAdapter` 协议
- 定义远端会话、消息、发送结果类型
- 实现平台注册表

**完成标准**

- 业务层只依赖统一平台接口

## 任务 4.2：先实现 mock 适配器

**目标文件**

- `backend/src/forvix/modules/platforms/mock_adapter.py`

**任务项**

- 返回模拟会话列表
- 返回模拟消息列表
- 模拟发送回复
- 支持模式 A / B 两种拉取方式

**完成标准**

- 不依赖真实平台即可打通整条链路

## 任务 4.3：预留真实平台适配器目录

**目标文件**

- `backend/src/forvix/modules/platforms/douyin.py`
- `backend/src/forvix/modules/platforms/xiaohongshu.py`
- `backend/src/forvix/modules/platforms/wechat.py`

**任务项**

- 先建立空实现或接口占位
- 明确每个平台所需的 RPC 配置与返回映射

**完成标准**

- 未来替换 mock 时不会打乱模块边界

## 8. Phase 5：会话与消息 API

## 任务 5.1：实现会话列表与详情接口

**目标目录**

- `backend/src/forvix/modules/conversations/`

**建议新增文件**

- `router.py`
- `schemas.py`
- `service.py`
- `repository.py`

**任务项**

- `GET /conversations`
- `GET /conversations/{id}`
- 按更新时间倒序
- 返回摘要信息用于左侧列表

**完成标准**

- 前端能拿到左侧会话列表和右侧头部基础信息

## 任务 5.2：实现消息列表接口

**目标文件**

- `backend/src/forvix/modules/conversations/router.py`
- `backend/src/forvix/modules/conversations/service.py`

**任务项**

- `GET /conversations/{id}/messages`
- 支持分页或游标
- 返回角色、来源、状态、时间、内容

**完成标准**

- 前端能正确展示消息记录

## 任务 5.3：实现人工发送消息接口

**目标文件**

- `backend/src/forvix/modules/conversations/router.py`
- `backend/src/forvix/modules/conversations/service.py`

**任务项**

- `POST /conversations/{id}/messages`
- 写入人工消息
- 创建发送任务
- 在自动模式关闭时允许发送

**完成标准**

- 人工模式可以通过接口发送消息

## 9. Phase 6：LLM Gateway

## 任务 6.1：定义统一模型接口

**目标目录**

- `backend/src/forvix/modules/llm/`

**建议新增文件**

- `base.py`
- `schemas.py`
- `service.py`
- `errors.py`
- `registry.py`

**任务项**

- 定义内部消息格式
- 定义 `generate` 与 `stream`
- 定义 provider 级错误到业务错误的映射

**完成标准**

- 业务层不直接依赖供应商 SDK

## 任务 6.2：实现 LiteLLM 适配器

**目标文件**

- `backend/src/forvix/modules/llm/litellm_adapter.py`
- `backend/pyproject.toml`

**任务项**

- 增加 LiteLLM 依赖
- 实现非流式调用
- 实现流式调用
- 记录 provider、model、usage

**完成标准**

- 支持至少一个主模型和一个回退模型

## 任务 6.3：实现 Prompt Builder

**目标目录**

- `backend/src/forvix/modules/reply_engine/`

**建议新增文件**

- `prompt_builder.py`
- `schemas.py`
- `service.py`

**任务项**

- 将人设、风格、历史消息、最新消息组装成统一 prompt
- 约束输出语气、长度、平台风格
- 保留 prompt snapshot 以便审计

**完成标准**

- 同一条消息的生成输入可追溯

## 10. Phase 7：自动回复任务链路

## 任务 7.1：拆分 Celery 任务

**目标文件**

- `backend/src/forvix/modules/tasks/celery_app.py`
- `backend/src/forvix/modules/tasks/jobs.py`

**建议扩展为**

- `jobs_sync.py`
- `jobs_reply.py`
- `jobs_send.py`
- `jobs_retry.py`

**任务项**

- 定时同步会话与消息
- 创建回复任务
- 发送平台消息
- 失败重试

**完成标准**

- Celery 任务不再只有示例逻辑

## 任务 7.2：实现消息拉取任务

**目标目录**

- `backend/src/forvix/modules/tasks/`
- `backend/src/forvix/modules/platforms/`

**任务项**

- 根据启用的平台连接定时拉取消息
- 处理增量 / 全量两种模式
- 幂等写入会话和消息

**完成标准**

- 定时任务可持续把远端消息同步到本地

## 任务 7.3：实现自动回复任务

**目标目录**

- `backend/src/forvix/modules/tasks/`
- `backend/src/forvix/modules/reply_engine/`
- `backend/src/forvix/modules/llm/`

**任务项**

- 判断全局自动回复开关
- 为待回复消息创建 `reply_job`
- 调用 LLM 流式生成
- 保存最终 assistant 消息

**完成标准**

- 新消息到达后可以自动生成回复

## 任务 7.4：实现平台发送任务

**目标目录**

- `backend/src/forvix/modules/tasks/`
- `backend/src/forvix/modules/platforms/`

**任务项**

- 发送回复到目标平台
- 记录成功 / 失败状态
- 失败时按策略重试

**完成标准**

- 自动回复和人工回复都能真正发出

## 11. Phase 8：SSE 流式事件

## 任务 8.1：实现 Redis pub/sub 事件层

**目标目录**

- `backend/src/forvix/modules/streaming/`

**建议新增文件**

- `publisher.py`
- `subscriber.py`
- `schemas.py`

**任务项**

- 定义流式事件格式
- 在生成任务中发布 token chunk
- 在完成、失败时发布终态事件

**完成标准**

- 后端内部可以发布并订阅会话流事件

## 任务 8.2：实现 SSE API

**目标文件**

- `backend/src/forvix/modules/streaming/router.py`
- `backend/src/forvix/api/v1/routes.py`

**任务项**

- 增加 `GET /conversations/{id}/events`
- 将 Redis 事件转发给前端
- 处理客户端断连

**完成标准**

- 前端能实时看到回复逐字生成

## 12. Phase 9：前端认证与工作台

## 任务 9.1：实现认证页

**目标目录**

- `frontend/src/routes/`
- `frontend/src/lib/`

**建议新增文件**

- `routes/login.tsx`
- `routes/register.tsx`
- `lib/auth.ts`
- `lib/session.ts`

**任务项**

- 注册页
- 登录页
- 邮箱字段校验与错误提示
- token 持久化
- 路由守卫

**完成标准**

- 用户可以在前端完成注册和登录

## 任务 9.2：实现主工作台布局

**目标文件**

- `frontend/src/routes/app.tsx`
- `frontend/src/routes/app/index.tsx`
- `frontend/src/index.css`

**任务项**

- 左侧会话列表
- 右侧主内容区
- 左下用户信息
- 顶部模式切换位置

**完成标准**

- 页面结构符合 PRD 的双栏布局

## 13. Phase 10：前端设置页与会话页

## 任务 10.1：实现设置页

**目标文件**

- `frontend/src/routes/app/settings.tsx`
- `frontend/src/lib/api/`

**任务项**

- 人设输入
- 风格输入
- 平台选择
- 自动回复开关
- 模型选择器

**完成标准**

- 用户可配置并保存 Agent 设置

## 任务 10.2：实现会话列表与详情页

**目标文件**

- `frontend/src/routes/app/conversations.$conversationId.tsx`
- `frontend/src/components/` 新增目录

**建议新增组件**

- `ConversationSidebar`
- `ConversationHeader`
- `MessageList`
- `MessageComposer`
- `ModeToggle`

**任务项**

- 拉取会话列表
- 切换会话
- 拉取消息列表
- 展示不同角色消息

**完成标准**

- 前端可完整浏览会话历史

## 任务 10.3：实现人工回复输入区

**目标文件**

- `frontend/src/components/MessageComposer.tsx`
- `frontend/src/routes/app/conversations.$conversationId.tsx`

**任务项**

- 自动模式下禁用输入框
- 人工模式下允许输入和发送
- 发送成功后刷新消息列表

**完成标准**

- UI 行为与 PRD 一致

## 14. Phase 11：前端流式展示

## 任务 11.1：实现 SSE 客户端

**目标文件**

- `frontend/src/lib/sse.ts`
- `frontend/src/routes/app/conversations.$conversationId.tsx`

**任务项**

- 连接会话 SSE
- 处理 `message_delta` 事件
- 断线重连
- 完成后刷新 query

**完成标准**

- 生成中的回复可实时显示

## 任务 11.2：实现消息状态反馈

**目标文件**

- `frontend/src/components/MessageList.tsx`
- `frontend/src/components/ConversationHeader.tsx`

**任务项**

- 显示生成中状态
- 显示发送失败状态
- 显示当前模式状态

**完成标准**

- 用户能感知当前会话是否在自动回复、是否失败

## 15. Phase 12：OpenAPI、Mock 与联调

## 任务 12.1：补齐后端 OpenAPI 契约

**目标文件**

- `backend/src/forvix/modules/**/schemas.py`
- `backend/src/forvix/api/v1/routes.py`

**任务项**

- 为所有请求和响应补齐 schema
- 保证 OpenAPI 可被前端脚本消费

**完成标准**

- `frontend/scripts/openapi-check.mjs` 可校验通过

## 任务 12.2：生成前端客户端

**目标文件**

- `frontend/orval.config.mjs`
- `frontend/src/lib/api/generated/` 生成目录

**任务项**

- 执行 `pnpm openapi:generate`
- 将前端手写请求迁移到生成 client

**完成标准**

- 前后端契约以 OpenAPI 为准

## 任务 12.3：补齐前端 mock

**目标文件**

- `frontend/src/mocks/`

**任务项**

- 生成或补写业务 mock handlers
- 覆盖登录、设置、会话列表、消息列表、SSE 的本地开发场景

**完成标准**

- 无后端时前端也能独立联调页面壳子

## 16. Phase 13：测试与质量

## 任务 13.1：后端单元与集成测试

**目标目录**

- `backend/tests/api/`
- `backend/tests/tasks/`
- `backend/tests/modules/`

**任务项**

- 认证 API 测试
- 设置 API 测试
- 会话 API 测试
- LLM Gateway mock 测试
- 任务链路测试
- 平台适配器测试

**完成标准**

- 关键业务路径有自动化覆盖

## 任务 13.2：前端组件与页面测试

**目标目录**

- `frontend/src/components/*.test.tsx`
- `frontend/src/routes/*.test.tsx`

**任务项**

- 登录页表单测试
- 设置页交互测试
- 会话页模式切换测试
- 流式消息渲染测试

**完成标准**

- 关键交互有基础测试覆盖

## 任务 13.3：E2E 测试

**目标目录**

- `frontend/e2e/`
- `frontend/playwright.config.*`

**任务项**

- 注册登录流程
- 设置保存流程
- 查看会话与消息流程
- 人工回复流程

**完成标准**

- 至少覆盖 1 条主链路 E2E

## 17. Phase 14：部署与运维

## 任务 14.1：补充 Docker Compose 运行方式

**目标文件**

- `backend/docker-compose.yml`
- `backend/docker-compose.prod.yml`
- 根目录说明文档

**任务项**

- 明确 API、worker、beat、redis、postgres 的启动关系
- 增加 LLM 相关环境变量注入方式

**完成标准**

- 开发环境可一键起服务

## 任务 14.2：日志与监控

**目标文件**

- `backend/src/forvix/core/logging.py`
- `backend/src/forvix/modules/**`

**任务项**

- 为关键链路补结构化日志
- 记录 reply_job 生命周期
- 记录 provider、model、耗时、失败原因

**完成标准**

- 出问题时可以从日志追到用户、会话、模型和任务

## 18. 建议的首个交付切片

如果要先做一个最小可用版本，建议先完成以下子集：

1. 基于 `fastapi-users` 的 email 认证适配
2. Agent 设置 API
3. mock 平台适配器
4. 会话 / 消息表与 API
5. LiteLLM 网关
6. 自动回复任务
7. 前端工作台 + 设置页 + 会话页
8. SSE 流式展示

这 8 项完成后，就可以在不接真实平台的前提下跑通完整演示链路。

## 19. 明确不在第一轮实现范围的任务

- LangGraph 集成
- 知识库检索
- 多 Agent 协作
- 图片 / 语音 / 富文本消息
- 多租户平台连接后台
- 包名 `forvix` 重命名

## 20. 开发顺序的关键依赖

- `认证` 必须先于大多数前端页面与受保护 API
- `数据模型` 必须先于会话、消息、任务
- `平台 mock` 应先于真实平台接入
- `LLM gateway` 应先于自动回复任务
- `SSE` 可在自动回复链路跑通后接入
- `OpenAPI generate` 应在后端 schema 相对稳定后开始持续使用
