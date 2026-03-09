# AGENTS.md

仓库级指引，供 Codex、Claude Code 和其他会读取 `AGENTS.md` 的 agent 使用。

## 仓库概况

EchoAgent 是一个前后端分离项目，目标是实现：

- 平台消息同步
- 基于 LLM 的自动回复
- 人工接管与手动发送
- 工作台流式展示与任务运行时

仓库主要包含：

- `backend/`：FastAPI + PostgreSQL + Redis + Celery
- `frontend/`：React + TanStack Router/Query
- `PRD/`：产品、技术设计、开发任务文档
- `openspec/`：OpenSpec change artifacts

## 工作规则

- 根目录命令尽量保持最小化，进入对应子项目目录后再执行前端或后端命令。
- 前端使用 `pnpm`。
- 后端使用 `uv`。
- 优先修改源码和配置，不要直接手改生成产物。
- 如果同时改动前后端契约，先更新后端接口，再重新生成前端 OpenAPI client。
- 文档、启动命令和目录说明发生变化时，优先同步：
  - `README.md`
  - `frontend/README.md`
  - `backend/README.md`
  - `backend/README.zh-CN.md`

## 子项目指引

- 前端任务优先查看：[`frontend/AGENTS.md`](frontend/AGENTS.md)
- 后端任务优先查看：[`backend/AGENTS.md`](backend/AGENTS.md)

如果根级指引和子项目指引都适用，优先遵守更靠近目标目录的那份 `AGENTS.md`。

## 常用命令

### 前端

```bash
cd frontend
pnpm install
pnpm openapi:generate
pnpm dev
pnpm dev:mock
pnpm test:run
pnpm test:e2e
pnpm build
```

### 后端

```bash
cd backend
uv sync --dev
uv run alembic upgrade head
uv run uvicorn forvix.main:create_app --factory --reload
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info
uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info
uv run ruff check src tests
uv run pytest -q
```

### 基础依赖

```bash
cd backend
docker compose up -d
```

## 重要路径

```text
backend/src/forvix/     后端主源码
frontend/src/           前端主源码
PRD/                    产品与技术文档
openspec/changes/       OpenSpec change artifacts
README.md               仓库总说明
```

## 生成与缓存文件

默认不要手改以下内容，除非任务明确要求：

- `frontend/src/routeTree.gen.ts`
- `frontend/src/lib/api/generated/**`
- `frontend/public/mockServiceWorker.js`
- `backend/uv.lock`
- `__pycache__/`
- `.pytest_cache/`
- `.ruff_cache/`
- `.mypy_cache/`
- `frontend/.openapi/`
- `frontend/dist/`
- `frontend/playwright-report/`
- `frontend/test-results/`

如果生成结果有问题，优先修正源配置或源代码，再重新生成。

## 变更同步建议

- 改后端接口：
  - 更新后端 schema / router / service
  - 重新执行 `cd frontend && pnpm openapi:generate`
  - 检查前端请求层和页面是否仍然匹配
- 改前端工作台行为：
  - 检查 `frontend/src/routes/`
  - 检查 `frontend/src/components/workbench/`
  - 如涉及 mock 流程，同时更新 `frontend/src/mocks/handlers.ts`
- 改运行方式或部署：
  - 同步更新根 README 和 backend README

## 验证建议

按改动范围执行最小必要验证：

- 仅文档变更：检查文档内容是否与当前命令一致
- 前端代码变更：
  - `cd frontend && pnpm test:run`
  - `cd frontend && pnpm build`
- 前端交互或 mock 变更：
  - `cd frontend && pnpm test:e2e`
- 后端代码变更：
  - `cd backend && uv run ruff check src tests`
  - `cd backend && uv run pytest -q`
