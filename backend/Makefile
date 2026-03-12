PYTHON ?= python3

.PHONY: install install-hooks dev lint test run worker beat migrate upgrade downgrade

install:
	uv sync --dev

install-hooks:
	uv run pre-commit install --hook-type pre-commit --hook-type commit-msg

dev:
	uv run uvicorn forvix.main:create_app --reload --factory --port 9000

run:
	uv run uvicorn forvix.main:create_app --factory

worker:
	uv run celery -A forvix.modules.tasks.worker.celery_app worker -l info

beat:
	uv run celery -A forvix.modules.tasks.worker.celery_app beat -l info

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src tests

test:
	uv run pytest --cov

migrate:
	uv run alembic revision --autogenerate -m "$(m)"

upgrade:
	uv run alembic upgrade head

downgrade:
	uv run alembic downgrade -1
