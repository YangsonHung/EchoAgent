from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.common.utils import utc_now
from forvix.db.models.conversation import Conversation
from forvix.db.models.message import Message


class ConversationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_user(self, user_id: UUID) -> list[Conversation]:
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.last_message_at.desc())
        )
        return list(result.scalars().all())

    async def get_for_user(self, user_id: UUID, conversation_id: UUID) -> Conversation | None:
        result = await self.session.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_messages(self, conversation_id: UUID) -> list[Message]:
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.occurred_at.asc(), Message.created_at.asc())
        )
        return list(result.scalars().all())

    async def create_message(
        self,
        conversation_id: UUID,
        sender_type: str,
        role: str,
        content: str,
        status: str,
        remote_message_id: str | None,
        raw_payload: dict[str, object] | None,
    ) -> Message:
        message = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            remote_message_id=remote_message_id,
            message_fingerprint=str(uuid4()),
            sender_type=sender_type,
            role=role,
            content=content,
            raw_payload=raw_payload,
            status=status,
            occurred_at=utc_now(),
        )
        self.session.add(message)

        conversation = await self.session.get(Conversation, conversation_id)
        if conversation is not None:
            conversation.last_message_at = message.occurred_at

        await self.session.commit()
        await self.session.refresh(message)
        return message
