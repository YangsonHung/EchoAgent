from __future__ import annotations

from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.core.config import get_settings
from forvix.db.models.agent_profile import AgentProfile
from forvix.db.models.platform_connection import PlatformConnection
from forvix.db.models.user import User
from forvix.modules.conversations.repository import ConversationRepository
from forvix.modules.conversations.schemas import (
    ConversationDetail,
    ConversationRead,
    ManualMessageCreate,
    MessageRead,
)
from forvix.modules.platforms.registry import get_platform_adapter


class ConversationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = ConversationRepository(session)
        self.settings = get_settings()

    async def list_for_user(self, user: User) -> list[ConversationRead]:
        conversations = await self.repository.list_for_user(user.id)
        return [ConversationRead.model_validate(item) for item in conversations]

    async def get_detail(self, user: User, conversation_id: UUID) -> ConversationDetail:
        conversation = await self._get_conversation_or_404(user.id, conversation_id)
        messages = await self.repository.list_messages(conversation.id)
        return ConversationDetail(
            conversation=ConversationRead.model_validate(conversation),
            messages=[MessageRead.model_validate(item) for item in messages],
        )

    async def list_messages(self, user: User, conversation_id: UUID) -> list[MessageRead]:
        conversation = await self._get_conversation_or_404(user.id, conversation_id)
        messages = await self.repository.list_messages(conversation.id)
        return [MessageRead.model_validate(item) for item in messages]

    async def create_manual_message(
        self,
        user: User,
        conversation_id: UUID,
        payload: ManualMessageCreate,
    ) -> MessageRead:
        conversation = await self._get_conversation_or_404(user.id, conversation_id)
        profile = await self._get_agent_profile_or_default(user.id)
        if profile.auto_reply_enabled:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "AUTO_REPLY_ENABLED",
                    "reason": "Disable automatic reply before sending a manual message.",
                },
            )

        connection = await self._get_active_connection(user.id, conversation.platform)
        adapter = get_platform_adapter(conversation.platform)
        send_result = await adapter.send_reply(
            connection=connection,
            remote_conversation_id=conversation.remote_conversation_id,
            content=payload.content,
            dedupe_key=str(uuid4()),
        )
        message = await self.repository.create_message(
            conversation_id=conversation.id,
            sender_type="human",
            role="assistant",
            content=payload.content,
            status=send_result.status,
            remote_message_id=send_result.remote_message_id,
            raw_payload=send_result.raw_payload,
        )
        return MessageRead.model_validate(message)

    async def _get_conversation_or_404(self, user_id: UUID, conversation_id: UUID):
        conversation = await self.repository.get_for_user(user_id, conversation_id)
        if conversation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        return conversation

    async def _get_agent_profile_or_default(self, user_id: UUID) -> AgentProfile:
        result = await self.session.execute(
            select(AgentProfile).where(AgentProfile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()
        if profile is None:
            return AgentProfile(
                user_id=user_id,
                persona_prompt="",
                style_prompt="",
                active_platform="wechat",
                auto_reply_enabled=True,
                default_model_key=self.settings.llm.default_model_key,
            )
        return profile

    async def _get_active_connection(self, user_id: UUID, platform: str) -> PlatformConnection:
        result = await self.session.execute(
            select(PlatformConnection).where(
                PlatformConnection.user_id == user_id,
                PlatformConnection.platform == platform,
                PlatformConnection.is_active.is_(True),
            )
        )
        connection = result.scalar_one_or_none()
        if connection is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "PLATFORM_CONNECTION_REQUIRED",
                    "reason": f"No active platform connection configured for {platform}.",
                },
            )
        return connection
