from __future__ import annotations

from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.core.config import get_settings
from forvix.db.models.llm_config import LLMConfig
from forvix.db.models.platform_connection import PlatformConnection
from forvix.db.models.user import User
from forvix.modules.agent_profiles.repository import AgentProfileRepository
from forvix.modules.agent_profiles.schemas import AgentProfileRead, AgentProfileUpdate


class AgentProfileService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = AgentProfileRepository(session)
        self.settings = get_settings()

    async def get_for_user(self, user: User) -> AgentProfileRead:
        profile = await self.repository.get_by_user_id(user.id)
        if profile is None:
            return AgentProfileRead(default_model_key=self.settings.llm.default_model_key)
        return AgentProfileRead.model_validate(profile)

    async def update_for_user(self, user: User, payload: AgentProfileUpdate) -> AgentProfileRead:
        await self._validate_model_key(payload.default_model_key)
        profile = await self.repository.upsert(
            user.id,
            {
                "persona_prompt": payload.persona_prompt,
                "style_prompt": payload.style_prompt,
                "preset_name": payload.preset_name,
                "active_platform": payload.active_platform,
                "auto_reply_enabled": payload.auto_reply_enabled,
                "default_model_key": payload.default_model_key,
            },
        )
        await self._ensure_platform_connection(user.id, payload.active_platform)
        return AgentProfileRead.model_validate(profile)

    async def _ensure_platform_connection(self, user_id, platform: str) -> None:
        """Auto-create a mock PlatformConnection for dev/demo when none exists."""
        result = await self.session.execute(
            select(PlatformConnection).where(
                PlatformConnection.user_id == user_id,
                PlatformConnection.platform == platform,
                PlatformConnection.is_active.is_(True),
            )
        )
        if result.scalar_one_or_none() is not None:
            return
        connection = PlatformConnection(
            id=uuid4(),
            user_id=user_id,
            platform=platform,
            rpc_base_url="http://mock-platform.local",
            rpc_auth_type="bearer",
            rpc_auth_secret_ref=self._default_rpc_auth_secret_ref(platform),
            sync_mode="incremental",
            is_active=True,
        )
        self.session.add(connection)
        await self.session.commit()

    @staticmethod
    def _default_rpc_auth_secret_ref(platform: str) -> str:
        if platform == "wechat":
            return "WECHAT_WEBHOOK_SECRET"
        return "mock-secret"

    async def _validate_model_key(self, model_key: str) -> None:
        if model_key == self.settings.llm.default_model_key:
            return

        result = await self.session.execute(
            select(LLMConfig).where(
                LLMConfig.model_key == model_key,
                LLMConfig.is_active.is_(True),
            )
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail={
                    "code": "INVALID_MODEL_KEY",
                    "reason": f"Unknown model key: {model_key}",
                },
            )
