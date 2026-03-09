from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.core.config import get_settings
from forvix.db.models.llm_config import LLMConfig
from forvix.modules.llm.errors import LLMConfigurationError
from forvix.modules.llm.schemas import ResolvedModelConfig


class LLMConfigResolver:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.settings = get_settings()

    async def resolve(self, model_key: str) -> ResolvedModelConfig:
        result = await self.session.execute(
            select(LLMConfig).where(
                LLMConfig.model_key == model_key,
                LLMConfig.is_active.is_(True),
            )
        )
        config = result.scalar_one_or_none()

        if config is not None:
            return ResolvedModelConfig(
                model_key=config.model_key,
                provider=config.provider,
                model_name=config.model_name,
                api_key_ref=config.api_key_ref,
                api_base=config.api_base,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                streaming_enabled=config.streaming_enabled,
                fallback_model_key=config.fallback_model_key,
            )

        if model_key == self.settings.llm.default_model_key:
            return ResolvedModelConfig(
                model_key=self.settings.llm.default_model_key,
                provider=self.settings.llm.default_provider,
                model_name=self.settings.llm.default_model_name,
                api_key_ref=self.settings.llm.default_api_key_ref,
                api_base=self.settings.llm.default_api_base,
                temperature=0.7,
                max_tokens=None,
                streaming_enabled=True,
                fallback_model_key=None,
            )

        raise LLMConfigurationError(f"Unknown model key: {model_key}")
