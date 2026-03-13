# Forvix

[![Python 3.14](https://img.shields.io/badge/Python-3.14-3776ab?logo=python&logoColor=white)](#-tech-stack)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135-009688?logo=fastapi&logoColor=white)](#-tech-stack)
[![SQLAlchemy 2.0](https://img.shields.io/badge/SQLAlchemy-2.0-d71f00?logo=sqlalchemy&logoColor=white)](#-tech-stack)
[![Celery 5.6](https://img.shields.io/badge/Celery-5.6-37814a?logo=celery&logoColor=white)](#-tech-stack)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791?logo=postgresql&logoColor=white)](#-tech-stack)
[![MIT License](https://img.shields.io/badge/License-MIT-16a34a)](#-license)
[![CI Status](https://github.com/YangsonHung/forvix/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/YangsonHung/forvix/actions/workflows/ci.yml)

**English** | [中文](README.zh-CN.md)

Forvix is a production-grade FastAPI starter repository for teams that want a reusable backend baseline with modern defaults already in place. It combines FastAPI, Pydantic Settings, SQLAlchemy 2.0 async ORM, Alembic, PostgreSQL, Celery, Redis, fastapi-users, LiteLLM-ready configuration, testing, linting, and type checking into a clean starter that is ready to extend rather than hand-assemble.

## Why Forvix

- Start from an opinionated FastAPI starter instead of wiring auth, tasks, migrations, and testing from scratch
- Use Python 3.14, strict typing, and async-first infrastructure as the project baseline
- Keep API, database, settings, tasks, and tests aligned from the first commit
- Reuse a backend template that already includes auth, health checks, Celery worker wiring, and Alembic migrations
- Give new projects a predictable structure that contributors can navigate quickly

## 🚀 Quick Start

1. Copy the environment file.
2. Check whether local PostgreSQL / Redis ports are already occupied.
3. Start PostgreSQL and Redis, or reuse your existing local services.
4. Install dependencies.
5. Run migrations.
6. Start the API.
7. Start the Celery worker and beat scheduler in separate terminals.

```bash
cp .env.example .env
uv sync --dev
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
docker compose up -d
uv run alembic upgrade head
uv run uvicorn forvix.main:create_app --factory --reload
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info
uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info
```

Open `http://127.0.0.1:8000/docs`.
Readiness check: `http://127.0.0.1:8000/api/v1/health/ready`.

### Local Infra Notes

Before `docker compose up -d`, check whether ports `5432` and `6379` are already in use:

```bash
lsof -nP -iTCP:5432 -sTCP:LISTEN || true
lsof -nP -iTCP:6379 -sTCP:LISTEN || true
```

If one of those ports is occupied, you have two valid options:

- stop the local PostgreSQL / Redis instance and keep using the default `.env.example`
- keep your local services and update `.env` so `DATABASE__URL` and `REDIS__URL` point to them

If you reuse a local PostgreSQL instance, make sure the target database already exists
and the user in `DATABASE__URL` has permissions to run Alembic migrations.

### EchoAgent Runtime Services

- `api`: exposes email auth, agent settings, conversation APIs, and SSE endpoints
- `worker`: runs message sync, reply generation, delivery, and retry tasks
- `beat`: schedules `sync_active_connections` so new remote messages keep flowing into local conversations
- `postgres`: stores the durable business state for users, settings, conversations, messages, reply jobs, and model configs
- `redis`: backs Celery and the pub/sub stream used by the workbench SSE endpoint

To run automated replies locally, set the provider secret referenced by `LLM__DEFAULT_API_KEY_REF`. The default examples use `DEEPSEEK_API_KEY` and `deepseek-reasoner`.

For WeChat outbound reply delivery, run a bridge service (for example `/Users/yangsonhung/Downloads/wxauto/echoagent_bridge.py`) and point `WECHAT_RPC_BASE_URL` to it. The bridge endpoint defaults to `/messages/send`.

## 🐳 Deploy Everything With Docker Compose

Use `docker-compose.prod.yml` when you want to run the whole stack in containers:
API, Celery worker, Celery Beat, PostgreSQL, and Redis.

1. Copy the container-oriented environment file.
2. Build the image and start all services.
3. Check that the `migrate` job completed successfully.
4. Open the API docs.

```bash
cp .env.docker.example .env.docker
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs migrate
```

Open `http://127.0.0.1:8000/docs`.

The production compose file includes these services:

- `postgres`: PostgreSQL 17 with a persistent named volume
- `redis`: Redis 8 used by Celery as broker and result backend
- `migrate`: one-shot Alembic migration job that must succeed before app services start
- `api`: FastAPI served by `uvicorn`
- `worker`: Celery worker process
- `beat`: Celery Beat scheduler

The local development file `docker-compose.yml` is still limited to infrastructure dependencies.
Use `docker-compose.prod.yml` for full-stack container deployment.

## 🧬 Use This Starter

### Option 1: Use GitHub Template

1. Open the repository on GitHub.
2. Click `Use this template`.
3. Create a new repository under your account or organization.
4. Clone the generated repository locally.

```bash
git clone <your-new-repo-url>
cd <your-project>
uv sync --dev
```

### Option 2: Clone Directly

```bash
git clone git@github.com:YangsonHung/forvix.git <your-project>
cd <your-project>
uv sync --dev
```

### Suggested Next Steps

1. Rename the package and project metadata if you do not want to keep `forvix`.
2. Replace the example async task and example scheduled task with domain-specific behavior.
3. Add your own feature modules under `src/forvix/modules/`.
4. Keep the existing testing and CI setup as the backend baseline.

## 🧱 Features

- FastAPI application factory with versioned API routing
- Pydantic Settings configuration with `.env` support
- SQLAlchemy 2.0 async ORM baseline
- Alembic migration setup
- PostgreSQL-ready persistence layer
- fastapi-users integration for registration, JWT login, and `/users/me`
- Celery worker wiring plus a Beat schedule for active connection synchronization
- Redis-backed task queue setup
- Health checks for liveness and readiness
- pytest, pytest-asyncio, Ruff, and mypy already configured
- Docker Compose for local PostgreSQL and Redis
- Optional full-stack Docker Compose deployment for API, worker, beat, PostgreSQL, and Redis

## 🧩 Tech Stack

| Category | Technology |
| --- | --- |
| Language | Python 3.14 |
| API Framework | FastAPI |
| Settings | Pydantic Settings |
| ORM | SQLAlchemy 2.0 Async |
| Migrations | Alembic |
| Database | PostgreSQL |
| Task Queue | Celery |
| Broker / Backend | Redis |
| Auth | fastapi-users |
| Testing | pytest, pytest-asyncio, httpx |
| Quality | Ruff, mypy, pre-commit |
| Runtime Tooling | uv, uvicorn |

## 🖥 Requirements

- Python 3.14
- `uv`
- Docker and Docker Compose

## 🛠 Commands

### Make Targets

```bash
make install     # Install runtime and dev dependencies
make install-hooks  # Install pre-commit and commit-msg hooks
make dev         # Run the FastAPI app with reload
make worker      # Start the Celery worker
make beat        # Start Celery Beat
make lint        # Run Ruff and mypy
make test        # Run the test suite with coverage
make upgrade     # Apply Alembic migrations
make downgrade   # Roll back the latest Alembic migration
```

### Direct Development Checks

Use these commands when you want to run the underlying checks directly instead
of going through `make`.

```bash
uv run ruff check .      # Lint the project
uv run mypy src tests    # Run static type checks
uv run pytest -q         # Run the test suite
uv run cz check --message "feat(api): add example endpoint"  # Validate a commit message manually
```

## 🪝 Commit Conventions

- Forvix uses Conventional Commits enforced by a `commit-msg` git hook
- Install hooks once per clone with `make install-hooks`
- Recommended format: `type(scope): short summary`
- Common types: `feat`, `fix`, `docs`, `refactor`, `test`, `build`, `ci`, `chore`

```text
feat(auth): add password reset endpoint
fix(tasks): handle broker connection timeout
docs(readme): explain how to install hooks
```

## ⚙️ Environment Variables

| Variable | Description |
| --- | --- |
| `APP__NAME` | Application name |
| `APP__ENV` | Runtime environment such as `local`, `test`, or `production` |
| `APP__DEBUG` | Enable or disable debug mode |
| `APP__HOST` | FastAPI bind host |
| `APP__PORT` | FastAPI bind port |
| `DATABASE__URL` | PostgreSQL connection string |
| `REDIS__URL` | Redis connection string |
| `AUTH__SECRET` | JWT signing secret |
| `AUTH__TOKEN_LIFETIME_SECONDS` | JWT lifetime |
| `TASK__QUEUE_NAME` | Default Celery queue name |
| `TASK__EAGER` | Run tasks synchronously, useful in tests |
| `TASK__HEARTBEAT_MINUTE` | Minute field for the `sync_active_connections` Beat schedule |
| `LLM__DEFAULT_MODEL_KEY` | Internal model key used for automated replies |
| `LLM__DEFAULT_PROVIDER` | Default LiteLLM provider name |
| `LLM__DEFAULT_MODEL_NAME` | Provider model name used when no DB override exists, defaulting to `deepseek-reasoner` |
| `LLM__DEFAULT_API_KEY_REF` | Environment variable name that stores the provider secret |
| `DEEPSEEK_API_KEY` | Example provider secret referenced by `LLM__DEFAULT_API_KEY_REF` |
| `LLM__DEFAULT_API_BASE` | Optional custom provider base URL. DeepSeek examples use `https://api.deepseek.com` |
| `LLM__REQUEST_TIMEOUT_SECONDS` | Timeout for reply generation requests |
| `RPC__SYNC_INTERVAL_SECONDS` | Incremental sync cadence used by workers and mocks |
| `RPC__REQUEST_TIMEOUT_SECONDS` | Timeout for platform RPC calls |
| `WECHAT_WEBHOOK_SECRET` | HMAC secret used to verify inbound WeChat webhook signatures |
| `WECHAT_RPC_BASE_URL` | Optional override for the WeChat bridge base URL used by outbound reply delivery |
| `WECHAT_RPC_SEND_PATH` | Optional override for WeChat bridge send endpoint path (default `/messages/send`) |
| `STREAM__REDIS_CHANNEL_PREFIX` | Redis pub/sub prefix for conversation stream events |
| `LOGGING__LEVEL` | Application log level |
| `LOGGING__JSON_LOGS` | Emit JSON logs when enabled |

For container deployment, start from `.env.docker.example` so database and Redis URLs
point to the Compose service names instead of `localhost`.

## 🔌 API Baseline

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
- `GET /api/v1/platforms/{platform}/webhook/debug-credentials` (requires Bearer auth, debug bootstrap for webhook signing)
- `POST /api/v1/platforms/{platform}/simulate-incoming` (requires Bearer auth, local/test only, built-in 10 simulation messages)
- `POST /api/v1/platforms/{platform}/webhook` (requires `X-Signature`, `X-Timestamp`, `X-Nonce`)

## 🗺 Project Structure

```text
forvix/
├── src/forvix/   # Main application source package
│   ├── api/      # API router composition and versioned routes
│   ├── core/     # Settings, logging, lifespan, exceptions, security helpers
│   ├── db/       # Engine, session handling, model base, database models
│   ├── modules/  # Feature modules grouped by business domain
│   └── common/   # Shared schemas and reusable helpers
├── tests/        # API, integration, and task tests
├── alembic/      # Database migration environment and revision scripts
├── .github/      # CI workflow and repository automation
├── Dockerfile
├── docker-compose.prod.yml
├── pyproject.toml
├── docker-compose.yml
└── README.md
```

## 📦 Where To Put Your Code

- New business features: `src/forvix/modules/`
- New API routes: define them inside the module and register them via `src/forvix/api/`
- New database models: `src/forvix/db/models/` or module-level model files with a shared import path
- New settings: `src/forvix/core/config.py`
- New async or scheduled tasks: `src/forvix/modules/tasks/`
- New tests: `tests/` under the matching category

For most projects, the main development area is:

```text
src/forvix/modules/
```

## 🧭 Recommended Conventions

- Keep `core/` focused on infrastructure, not product-specific business logic
- Keep `modules/` as the primary home for domain code
- Use `api/` to compose routers instead of registering routes directly in `main.py`
- Keep `common/` limited to genuinely reusable cross-module utilities

## ➕ Adding a New Feature Module

Here is the recommended minimal flow using an `orders` module.

### 1. Create the module directory

```text
src/forvix/modules/orders/
├── __init__.py
├── router.py
└── schemas.py
```

### 2. Define the module router

```python
# src/forvix/modules/orders/router.py
from fastapi import APIRouter

router = APIRouter()


@router.get("/orders")
async def list_orders() -> list[dict[str, str]]:
    return [{"id": "order_1", "status": "pending"}]
```

### 3. Register it in the API layer

```python
# src/forvix/api/v1/routes.py
from forvix.modules.orders.router import router as orders_router

router.include_router(orders_router, tags=["orders"])
```

### Recommended Pattern

- Keep each module self-contained with files such as `router.py`, `schemas.py`, and `service.py`
- Keep route handlers thin and move business logic into module services
- Register modules through `src/forvix/api/` instead of scattering route registration in `main.py`
- If a module owns models or tasks, add `models.py` or `tasks.py` inside that module

## ⏱ Celery Examples

- `forvix.tasks.example_async_task` is a starter-level async task example
- `forvix.tasks.example_scheduled_task` is a starter-level scheduled task example
- Celery Beat runs the example scheduled task every 5 minutes by default
- Replace both examples with your own domain tasks when building a real product

## 🧪 Testing

```bash
uv run pytest --cov
```

## 🤝 Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## 🛡 Code of Conduct

This project follows [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## 🔒 Security

Please review [SECURITY.md](SECURITY.md) for vulnerability reporting guidance.

## 📝 Changelog

All notable changes are tracked in [CHANGELOG.md](CHANGELOG.md).

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
