from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.core.config import get_settings
from forvix.db.models.agent_profile import AgentProfile
from forvix.db.models.conversation import Conversation
from forvix.db.models.message import Message
from forvix.modules.llm.schemas import ChatMessage, GenerateReplyRequest
from forvix.modules.reply_engine.prompt_builder import build_history_messages, build_system_prompt
from forvix.modules.reply_engine.schemas import ReplyContext, ReplyRequestBundle


class ReplyEngineService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.settings = get_settings()

    async def build_request_bundle(
        self,
        user_id: UUID,
        conversation_id: UUID,
        trigger_message_id: UUID | None = None,
        model_key: str | None = None,
    ) -> ReplyRequestBundle:
        conversation = await self._get_conversation(user_id, conversation_id)
        profile = await self._get_profile_or_default(user_id)
        messages = await self._get_messages(conversation_id)
        system_prompt = build_system_prompt(profile, conversation.platform)
        history_messages = build_history_messages(messages)
        prompt_messages = [ChatMessage(role="system", content=system_prompt), *history_messages]
        resolved_model_key = (
            model_key or profile.default_model_key or self.settings.llm.default_model_key
        )
        request = GenerateReplyRequest(
            model_key=resolved_model_key,
            messages=prompt_messages,
            metadata={
                "conversation_id": str(conversation.id),
                "trigger_message_id": str(trigger_message_id) if trigger_message_id else "",
                "platform": conversation.platform,
            },
        )
        context = ReplyContext(
            conversation_id=conversation.id,
            trigger_message_id=trigger_message_id,
            model_key=resolved_model_key,
            messages=prompt_messages,
            system_prompt=system_prompt,
        )
        return ReplyRequestBundle(context=context, request=request)

    async def _get_conversation(self, user_id: UUID, conversation_id: UUID) -> Conversation:
        result = await self.session.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        return result.scalar_one()

    async def _get_messages(self, conversation_id: UUID) -> list[Message]:
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.occurred_at.asc(), Message.created_at.asc())
        )
        return list(result.scalars().all())

    async def _get_profile_or_default(self, user_id: UUID) -> AgentProfile:
        result = await self.session.execute(
            select(AgentProfile).where(AgentProfile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()
        if profile is not None:
            return profile
        return AgentProfile(
            user_id=user_id,
            persona_prompt="",
            style_prompt="",
            active_platform="wechat",
            auto_reply_enabled=True,
            default_model_key=self.settings.llm.default_model_key,
        )
