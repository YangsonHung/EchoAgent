# AGENTS.md

Frontend 项目指引，供 Codex、Claude Code 和其他 agent 使用。

## 项目概况

这是 EchoAgent 的工作台前端，当前技术栈包括：

- React 19
- TypeScript
- Vite
- TanStack Router
- TanStack Query
- Tailwind CSS
- Orval 生成的 OpenAPI client
- MSW 本地业务 mock
- Playwright E2E

当前主要功能：

- email 登录 / 注册
- 受保护工作台路由
- 会话侧边栏与会话详情
- Agent 设置页
- 手动发送消息
- 基于 `fetch` 的 SSE 流式回复与断线重连

## Working Rules

- 始终使用 `pnpm`。
- 优先修改源码、配置和 mock，不要直接手改生成文件。
- 不要手改 `src/routeTree.gen.ts`，改完路由后运行 `pnpm routes:generate`。
- 不要手改 `src/lib/api/generated/**`，改完后端契约后运行 `pnpm openapi:generate`。
- 如果修改登录、设置、会话、流式回复行为，通常要同时检查：
  - `src/routes/`
  - `src/components/workbench/`
  - `src/lib/`
  - `src/mocks/handlers.ts`
- 保持改动聚焦，并执行最小必要验证。

## Key Commands

```bash
pnpm install
pnpm dev
pnpm dev:mock
pnpm routes:generate
pnpm openapi:export
pnpm openapi:check
pnpm openapi:generate
pnpm test:run
pnpm test:e2e
pnpm build
```

## Important Paths

```text
src/routes/                    页面与路由入口
src/components/workbench/      工作台业务组件
src/components/ui/             轻量通用 UI 组件
src/lib/auth.tsx               登录态上下文
src/lib/session.ts             token 持久化
src/lib/sse.ts                 流式事件客户端与断线重连
src/lib/api/config.ts          axios / API 基础配置
src/lib/api/sdk.ts             面向业务的前端 API 封装
src/lib/api/generated/         Orval 生成的 OpenAPI client 与 models
src/mocks/handlers.ts          MSW 本地业务 mock
src/routeTree.gen.ts           TanStack Router 生成文件
tests/components/              组件测试
tests/e2e/                     Playwright E2E
```

## Generated and Derived Files

默认不要手改：

- `src/routeTree.gen.ts`
- `src/lib/api/generated/**`
- `public/mockServiceWorker.js`
- `dist/`
- `dist-pages/`
- `.openapi/`
- `playwright-report/`
- `test-results/`

如果这些内容不正确，优先修改：

- 路由源文件：`src/routes/**`
- OpenAPI 配置和脚本：
  - `openapi.config.mjs`
  - `orval.config.mjs`
  - `scripts/openapi-*.mjs`
- 业务 mock：`src/mocks/handlers.ts`

## Frontend Structure Notes

### 路由层

- `src/routes/login.tsx`：登录页
- `src/routes/register.tsx`：注册页
- `src/routes/app.tsx`：工作台受保护布局
- `src/routes/app.settings.tsx`：Agent 设置页
- `src/routes/app.conversations.$conversationId.tsx`：会话详情页

### 组件层

- `conversation-sidebar.tsx`：侧边栏、用户信息、模式切换
- `conversation-panel.tsx`：消息区、输入框、流式内容
- `agent-settings-form.tsx`：Agent 设置表单

### 运行时基础层

- `auth.tsx`：当前用户与登录态上下文
- `session.ts`：access token 存取
- `sse.ts`：流式连接和自动重连
- `api/sdk.ts`：把生成 client 包装成更稳定的业务调用接口

## Mock and Contract Workflow

### 联调真实后端

1. 先在 `backend/` 启动 API
2. 在前端执行：

```bash
pnpm openapi:generate
pnpm dev
```

### 只用 mock 开发

```bash
pnpm dev:mock
```

当前 mock 覆盖：

- auth
- `/users/me`
- agent settings
- conversation list / detail / messages
- manual reply
- SSE stream demo

Demo 账号：

- email: `demo@echoagent.ai`
- password: `EchoAgent8`

## Verification

按改动范围执行：

- 路由或页面改动：
  - `pnpm routes:generate`
  - `pnpm test:run`
  - `pnpm build`
- OpenAPI / 请求层改动：
  - `pnpm openapi:generate`
  - `pnpm test:run`
  - `pnpm build`
- mock / 交互 / 流式行为改动：
  - `pnpm test:run`
  - `pnpm test:e2e`
- 仅文档改动：
  - 检查 `README.md` 与当前命令、目录说明一致
