# ruff: noqa: E402

import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TEST_DB_PATH = Path(__file__).resolve().parent / ".test.db"

os.environ.setdefault("APP__NAME", "Forvix Test")
os.environ.setdefault("APP__ENV", "test")
os.environ.setdefault("APP__DEBUG", "false")
os.environ.setdefault("DATABASE__URL", f"sqlite+aiosqlite:///{TEST_DB_PATH}")
os.environ.setdefault("REDIS__URL", "redis://localhost:6379/15")
os.environ.setdefault("AUTH__SECRET", "test-secret-with-at-least-32-chars")
os.environ.setdefault("TASK__QUEUE_NAME", "forvix:test:queue")
os.environ.setdefault("TASK__EAGER", "true")

from forvix.db import models as _models  # noqa: F401
from forvix.db.base import Base
from forvix.db.session import dispose_engine, get_engine, get_session_factory
from forvix.main import create_app


class DummyRedis:
    def __init__(self) -> None:
        self._values: dict[str, str] = {}

    async def ping(self) -> bool:
        return True

    async def set(
        self,
        key: str,
        value: str,
        ex: int | None = None,
        nx: bool = False,
    ) -> bool:
        if nx and key in self._values:
            return False
        self._values[key] = value
        return True

    async def aclose(self) -> None:
        return None


@pytest.fixture(scope="session", autouse=True)
async def setup_database() -> AsyncIterator[None]:
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()

    engine = get_engine()
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)

    await dispose_engine()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture(autouse=True)
async def clear_users_table() -> AsyncIterator[None]:
    yield
    engine = get_engine()
    async with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            await connection.execute(text(f"DELETE FROM {table.name}"))


@pytest.fixture
async def app() -> AsyncIterator[Any]:
    application = create_app()
    application.state.redis = DummyRedis()
    yield application


@pytest.fixture
async def client(app: Any) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    session_factory = get_session_factory()
    async with session_factory() as async_session:
        yield async_session
