from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.modules.llm.errors import LLMConfigurationError
from forvix.modules.llm.service import LLMConfigResolver
from tests.helpers.factories import create_llm_config


@pytest.mark.asyncio
async def test_resolve_uses_default_settings(session: AsyncSession) -> None:
    resolver = LLMConfigResolver(session)

    resolved = await resolver.resolve("reply-primary")

    assert resolved.model_key == "reply-primary"
    assert resolved.provider == "deepseek"
    assert resolved.model_name == "deepseek-reasoner"


@pytest.mark.asyncio
async def test_resolve_uses_database_model_config(session: AsyncSession) -> None:
    await create_llm_config(
        session,
        model_key="sales-model",
        provider="anthropic",
        model_name="claude-sonnet-4-20250514",
    )
    resolver = LLMConfigResolver(session)

    resolved = await resolver.resolve("sales-model")

    assert resolved.provider == "anthropic"
    assert resolved.model_name == "claude-sonnet-4-20250514"


@pytest.mark.asyncio
async def test_resolve_rejects_unknown_model_key(session: AsyncSession) -> None:
    resolver = LLMConfigResolver(session)

    with pytest.raises(LLMConfigurationError):
        await resolver.resolve("missing-model")
