from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.user import User
from forvix.db.session import get_async_session
from forvix.modules.auth.backend import current_active_user
from forvix.modules.conversations.service import ConversationService
from forvix.modules.streaming.subscriber import subscribe_to_conversation_events

router = APIRouter()


@router.get("/{conversation_id}/events")
async def stream_conversation_events(
    conversation_id: UUID,
    request: Request,
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> StreamingResponse:
    service = ConversationService(session)
    await service.get_detail(user, conversation_id)

    redis = getattr(request.app.state, "redis", None)
    if redis is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Streaming backend unavailable",
        )

    async def event_generator():
        async for payload in subscribe_to_conversation_events(redis, str(conversation_id)):
            yield f"data: {payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
