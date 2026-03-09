# AGENTS.md

Repository instructions for Codex, Claude Code, and other agents that read `AGENTS.md`.

## Project Profile

Forvix is a production-grade FastAPI starter with:

- FastAPI + Pydantic Settings
- SQLAlchemy 2.0 async ORM + Alembic
- PostgreSQL + Redis
- Celery worker and Beat examples
- fastapi-users authentication baseline
- Ruff, mypy, pytest, and Docker Compose

## Working Rules

- Use `uv` for dependency management and command execution.
- Prefer editing source files over editing generated or cached files.
- Keep public-facing copy aligned across:
  - `README.md`
  - `README.zh-CN.md`
  - `CHANGELOG.md`
  - `CONTRIBUTING.md`
- Preserve bilingual README behavior. `README.md` is the canonical English version.
- When changing starter positioning, setup flow, or community policy, update both README files in the same pass.

## Key Commands

```bash
uv sync --dev
uv run uvicorn forvix.main:create_app --factory --reload
uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info
uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info
uv run alembic upgrade head
docker compose -f docker-compose.prod.yml up -d --build

uv run ruff check .
uv run mypy src tests
uv run pytest -q
```

## Important Paths

```text
src/forvix/api/         API router composition
src/forvix/core/        Settings, logging, lifespan, exceptions, security helpers
src/forvix/db/          Engine, sessions, model base, and database models
src/forvix/modules/     Primary feature development area
src/forvix/modules/tasks/
                        Celery app, task queue helpers, and example tasks
tests/                  API, integration, and task tests
alembic/                Migration environment and revision scripts
.github/workflows/      CI workflow definitions
Dockerfile              Container image for API, worker, beat, and migrations
docker-compose.prod.yml Full-stack Docker Compose deployment
```

## Generated and Derived Files

Do not hand-edit generated or cache artifacts unless the task explicitly requires it.

- `uv.lock`
- `.mypy_cache/`
- `.pytest_cache/`
- `.ruff_cache/`
- `__pycache__/`

If generated output is wrong, fix the source configuration or source code first.

## Docs and Starter Sync

When changing any of the following, update all relevant surfaces in the same pass:

- starter positioning
- quick-start commands
- environment variables
- task queue behavior
- community and security policy
- repository usage instructions

Relevant files:

- `README.md`
- `README.zh-CN.md`
- `CHANGELOG.md`
- `CONTRIBUTING.md`
- `.env.docker.example`
- `CODE_OF_CONDUCT.md`
- `SECURITY.md`
- `AGENTS.md`

## Verification

Run the smallest useful verification set for the change:

- docs/community-only changes: `uv run ruff check . && uv run mypy src tests && uv run pytest -q`
- Python code changes: `uv run ruff check . && uv run mypy src tests && uv run pytest -q`
- dependency or workflow changes: `uv sync --dev && uv run ruff check . && uv run mypy src tests && uv run pytest -q`

## Repository Notes

- `README.md` should stay in English
- `README.zh-CN.md` should remain the Chinese translation
- Example tasks are intentionally starter-neutral and should not drift into product-specific business behavior
- If the package name or import root changes from `forvix`, update:
  - `pyproject.toml`
  - `src/forvix/`
  - Alembic imports
  - README examples
  - CI commands
