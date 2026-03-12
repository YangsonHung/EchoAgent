# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

EchoAgent is a "message sync + auto-reply + human takeover" monorepo with:
- **backend**: FastAPI + PostgreSQL + Redis + Celery auto-reply engine
- **frontend**: React + TanStack Router/Query workbench

## Common Commands

### Backend (in `backend/`)

```bash
uv sync --dev                              # Install dependencies
uv run alembic upgrade head                # Run DB migrations
uv run uvicorn forvix.main:create_app --factory --reload  # Start API
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info  # Start worker
uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info     # Start beat scheduler
uv run pytest -q                           # Run tests
uv run ruff check src tests                # Lint
uv run mypy src tests                      # Type check
docker compose up -d                       # Start PostgreSQL + Redis
```

### Frontend (in `frontend/`)

```bash
pnpm install                               # Install dependencies
pnpm openapi:generate                      # Generate API client from backend OpenAPI
pnpm dev                                   # Start dev server (proxies to localhost:8000)
pnpm dev:mock                              # Start with MSW mocks (no backend needed)
pnpm test:run                              # Run unit tests
pnpm test:e2e                              # Run Playwright e2e tests
pnpm build                                 # Production build
```

## Architecture

### Backend Data Flow

```
Platform (mock) → sync task → conversation/message tables → reply_job
                                                    ↓
                            reply_engine (prompt builder) → llm gateway (litellm)
                                                    ↓
                            send_reply task → platform adapter → SSE streaming
```

### Key Backend Modules (`backend/src/forvix/modules/`)

| Module | Responsibility |
|--------|----------------|
| `auth` | fastapi-users + email authentication |
| `agent_profiles` | Agent persona, style, auto-reply settings |
| `conversations` | Conversation/message CRUD, human message sending |
| `platforms` | Platform adapter abstraction (currently mock) |
| `llm` | Model gateway with LiteLLM implementation |
| `reply_engine` | Prompt assembly, context building |
| `streaming` | Redis pub/sub + SSE event forwarding |
| `tasks` | Celery jobs: sync, generate_reply, send_reply |

### Frontend Structure (`frontend/src/`)

| Path | Purpose |
|------|---------|
| `routes/` | TanStack Router pages (auth-protected under `app.*`) |
| `components/workbench/` | Core workbench components |
| `lib/auth.tsx` | Auth context |
| `lib/sse.ts` | SSE client with reconnect |
| `lib/api/generated/` | OpenAPI-generated client (do not edit) |
| `mocks/handlers.ts` | MSW handlers for dev:mock mode |

## OpenSpec Workflow

This project uses OpenSpec for change management. Use slash commands:
- `/opsx:propose` - Create a new change with proposal, design, tasks
- `/opsx:apply` - Implement tasks from a change
- `/opsx:archive` - Archive completed change

Changes live in `openspec/changes/`, specs in `openspec/specs/`.

## Working Rules

- **Backend**: Use `uv` for all commands. Python package is `forvix`.
- **Frontend**: Use `pnpm`. Do not edit generated files in `lib/api/generated/`.
- **API changes**: Update backend first, then run `pnpm openapi:generate` in frontend.
- **Database**: All business state lives in PostgreSQL. Redis is for Celery + SSE pub/sub only.
- **LLM config**: Database configs override defaults from `backend/src/forvix/core/config.py`.

## Important Files

| Path | Purpose |
|------|---------|
| `backend/src/forvix/main.py` | FastAPI app factory |
| `backend/src/forvix/core/config.py` | Environment config, default LLM settings |
| `backend/src/forvix/modules/llm/litellm_adapter.py` | LLM gateway implementation |
| `backend/src/forvix/modules/tasks/runtime.py` | Celery job runtime |
| `frontend/src/routes/app.tsx` | Protected workbench layout |
| `frontend/src/lib/sse.ts` | SSE client implementation |

## Environment

Backend `.env` must include:
- `DATABASE__URL` - PostgreSQL connection
- `REDIS__URL` - Redis connection
- `AUTH__SECRET` - JWT secret
- `DEEPSEEK_API_KEY` - LLM API key (or set `LLM__DEFAULT_API_KEY_REF` to another env var)

## Generated/Cache Files (Do Not Edit)

- `frontend/src/routeTree.gen.ts`
- `frontend/src/lib/api/generated/**`
- `frontend/public/mockServiceWorker.js`
- `backend/uv.lock`
- `**/__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/`