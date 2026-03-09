from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.user import User
from forvix.db.session import get_async_session
from forvix.modules.auth.backend import current_active_user
from forvix.modules.conversations.schemas import (
    ConversationDetail,
    ConversationRead,
    ManualMessageCreate,
    MessageRead,
)
from forvix.modules.conversations.service import ConversationService

router = APIRouter()


@router.get("", response_model=list[ConversationRead])
async def list_conversations(
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> list[ConversationRead]:
    service = ConversationService(session)
    return await service.list_for_user(user)


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> ConversationDetail:
    service = ConversationService(session)
    return await service.get_detail(user, conversation_id)


@router.get("/{conversation_id}/messages", response_model=list[MessageRead])
async def list_conversation_messages(
    conversation_id: UUID,
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> list[MessageRead]:
    service = ConversationService(session)
    return await service.list_messages(user, conversation_id)


@router.post("/{conversation_id}/messages", response_model=MessageRead, status_code=201)
async def create_manual_message(
    conversation_id: UUID,
    payload: ManualMessageCreate,
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> MessageRead:
    service = ConversationService(session)
    return await service.create_manual_message(user, conversation_id, payload)
