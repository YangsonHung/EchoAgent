from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from fastapi_users.jwt import decode_jwt
from jwt import PyJWTError

from forvix.db.models.user import User
from forvix.db.session import get_session_factory
from forvix.modules.auth.backend import get_jwt_strategy
from forvix.modules.conversations.service import ConversationService
from forvix.modules.streaming.subscriber import subscribe_to_conversation_events

router = APIRouter()
SSE_KEEPALIVE_FRAME = ": keep-alive\n\n"


@router.get("/{conversation_id}/events")
async def stream_conversation_events(
    conversation_id: UUID,
    request: Request,
) -> StreamingResponse:
    await ensure_stream_access(request, conversation_id)

    redis = getattr(request.app.state, "redis", None)
    if redis is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Streaming backend unavailable",
        )

    async def event_generator():
        # Emit an initial comment frame so browsers and dev proxies flush headers
        # before the first business event arrives.
        yield SSE_KEEPALIVE_FRAME
        async for payload in subscribe_to_conversation_events(redis, str(conversation_id)):
            yield f"data: {payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


async def ensure_stream_access(request: Request, conversation_id: UUID) -> None:
    user_id = parse_user_id_from_authorization(request)
    session_factory = get_session_factory()

    async with session_factory() as session:
        user = await session.get(User, user_id)
        if user is None or not user.is_active:
            raise unauthorized_exception()

        service = ConversationService(session)
        await service.get_detail(user, conversation_id)


def parse_user_id_from_authorization(request: Request) -> UUID:
    authorization = request.headers.get("Authorization")
    if not authorization:
        raise unauthorized_exception()

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise unauthorized_exception()

    strategy = get_jwt_strategy()
    try:
        payload = decode_jwt(
            token,
            strategy.decode_key,
            strategy.token_audience,
            algorithms=[strategy.algorithm],
        )
        return UUID(str(payload["sub"]))
    except (KeyError, PyJWTError, TypeError, ValueError) as exc:
        raise unauthorized_exception() from exc


def unauthorized_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized",
    )
