from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.common.utils import utc_now
from forvix.core.config import get_settings
from forvix.db.models.agent_profile import AgentProfile
from forvix.db.models.conversation import Conversation
from forvix.db.models.message import Message
from forvix.db.models.platform_connection import PlatformConnection
from forvix.db.models.user import User
from forvix.db.session import get_async_session
from forvix.modules.auth.backend import current_active_user
from forvix.modules.tasks.runtime import AutomatedReplyRuntime

router = APIRouter()
logger = structlog.get_logger(__name__)

NONCE_TTL_SECONDS = 300
TIMESTAMP_SKEW_SECONDS = 300
SIMULATED_MESSAGE_ID_PREFIX = "simulate-incoming:"
SIMULATED_INCOMING_MESSAGES = [
    "你好，想了解一下你们的服务价格。",
    "我们今天活动截止时间是几点？",
    "我之前咨询过，现在想继续跟进。",
    "可以先给我一个简短方案吗？",
    "如果今天下单，交付周期大概多久？",
    "支持按月订阅还是按年付费？",
    "团队版和个人版有什么区别？",
    "我想先试用，再决定是否购买。",
    "能否安排一个 15 分钟的演示？",
    "好的，我先把需求发你，稍后再沟通。",
]


class WebhookEventPayload(BaseModel):
    connection_id: UUID
    event_id: str = Field(min_length=1, max_length=255)
    message_id: str | None = Field(default=None, max_length=255)
    remote_conversation_id: str = Field(min_length=1, max_length=255)
    conversation_title: str | None = Field(default=None, max_length=255)
    content: str = Field(min_length=1)
    occurred_at: datetime | None = None
    raw_payload: dict[str, Any] | None = None


class WebhookDebugCredentialRead(BaseModel):
    platform: str
    connection_id: UUID
    secret_ref: str
    secret: str
    webhook_url: str


class SimulateIncomingPayload(BaseModel):
    conversation_id: UUID | None = None


class SimulateIncomingResponse(BaseModel):
    conversation_id: UUID
    content: str
    used_message_index: int
    remaining_quota: int
    reply_job_id: UUID | None = None


@router.get("/{platform}/webhook/debug-credentials", response_model=WebhookDebugCredentialRead)
async def get_webhook_debug_credentials(
    platform: str,
    request: Request,
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> WebhookDebugCredentialRead:
    _ensure_debug_endpoint_enabled()

    connection = await _load_active_connection_for_user(
        session=session,
        user_id=user.id,
        platform=platform,
    )
    return WebhookDebugCredentialRead(
        platform=platform,
        connection_id=connection.id,
        secret_ref=connection.rpc_auth_secret_ref,
        secret=_resolve_webhook_secret(connection.rpc_auth_secret_ref),
        webhook_url=str(request.url_for("receive_platform_webhook", platform=platform)),
    )


@router.post("/{platform}/simulate-incoming", response_model=SimulateIncomingResponse)
async def simulate_incoming_message(
    platform: str,
    payload: SimulateIncomingPayload,
    request: Request,
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> SimulateIncomingResponse:
    _ensure_debug_endpoint_enabled()

    connection = await _load_active_connection_for_user(
        session=session,
        user_id=user.id,
        platform=platform,
    )
    profile = await _load_agent_profile_for_user(session=session, user_id=user.id)
    if profile is None or not profile.persona_prompt.strip():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "SIMULATE_PERSONA_REQUIRED",
                "reason": "Please configure persona prompt before using simulation.",
            },
        )
    if not profile.auto_reply_enabled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "SIMULATION_AUTO_REPLY_REQUIRED",
                "reason": "Enable automatic reply mode before simulation.",
            },
        )

    simulated_count = await _count_simulated_messages(
        session=session,
        user_id=user.id,
        platform=platform,
    )
    if simulated_count >= len(SIMULATED_INCOMING_MESSAGES):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "SIMULATE_LIMIT_REACHED",
                "reason": "Built-in simulation messages are exhausted.",
            },
        )

    remote_conversation_id, conversation_title = await _resolve_simulation_conversation(
        session=session,
        user_id=user.id,
        platform=platform,
        conversation_id=payload.conversation_id,
    )
    message_index = simulated_count + 1
    content = SIMULATED_INCOMING_MESSAGES[simulated_count]
    runtime = AutomatedReplyRuntime(session, redis=getattr(request.app.state, "redis", None))
    message, reply_job = await runtime.ingest_webhook_message(
        connection=connection,
        remote_conversation_id=remote_conversation_id,
        conversation_title=conversation_title,
        remote_message_id=f"{SIMULATED_MESSAGE_ID_PREFIX}{message_index}",
        content=content,
        occurred_at=utc_now(),
        raw_payload={"source": "ui_simulate", "message_index": message_index},
    )
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "SIMULATE_MESSAGE_DUPLICATED",
                "reason": "Simulated message was deduplicated unexpectedly.",
            },
        )

    return SimulateIncomingResponse(
        conversation_id=message.conversation_id,
        content=content,
        used_message_index=message_index,
        remaining_quota=len(SIMULATED_INCOMING_MESSAGES) - message_index,
        reply_job_id=reply_job.id if reply_job else None,
    )


@router.post("/{platform}/webhook")
async def receive_platform_webhook(
    platform: str,
    request: Request,
    session: AsyncSession = Depends(get_async_session),
) -> dict[str, object]:
    raw_body = await request.body()
    payload = _parse_payload(raw_body)
    connection = await _load_active_connection(
        session=session,
        connection_id=payload.connection_id,
        platform=platform,
    )

    signature = request.headers.get("X-Signature")
    timestamp = request.headers.get("X-Timestamp")
    nonce = request.headers.get("X-Nonce")
    _validate_signature_headers(signature=signature, timestamp=timestamp, nonce=nonce)

    assert signature is not None
    assert timestamp is not None
    assert nonce is not None

    _validate_timestamp(timestamp)
    await _check_nonce_replay(
        request=request,
        platform=platform,
        connection_id=connection.id,
        nonce=nonce,
    )
    _verify_hmac_signature(
        raw_body=raw_body,
        signature=signature,
        timestamp=timestamp,
        nonce=nonce,
        secret_ref=connection.rpc_auth_secret_ref,
    )

    runtime = AutomatedReplyRuntime(session, redis=getattr(request.app.state, "redis", None))
    message, reply_job = await runtime.ingest_webhook_message(
        connection=connection,
        remote_conversation_id=payload.remote_conversation_id,
        conversation_title=payload.conversation_title,
        remote_message_id=payload.message_id or payload.event_id,
        content=payload.content,
        occurred_at=payload.occurred_at or utc_now(),
        raw_payload=payload.raw_payload,
    )

    duplicated = message is None
    logger.info(
        "platform_webhook_received",
        platform=platform,
        connection_id=str(connection.id),
        remote_conversation_id=payload.remote_conversation_id,
        remote_message_id=payload.message_id or payload.event_id,
        duplicated=duplicated,
        reply_job_id=str(reply_job.id) if reply_job else None,
    )
    return {
        "ok": True,
        "duplicated": duplicated,
        "message_id": str(message.id) if message else None,
        "reply_job_id": str(reply_job.id) if reply_job else None,
    }


def _parse_payload(raw_body: bytes) -> WebhookEventPayload:
    try:
        return WebhookEventPayload.model_validate_json(raw_body)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_WEBHOOK_PAYLOAD",
                "reason": exc.errors(),
            },
        ) from exc


async def _load_active_connection(
    *,
    session: AsyncSession,
    connection_id: UUID,
    platform: str,
) -> PlatformConnection:
    result = await session.execute(
        select(PlatformConnection).where(
            PlatformConnection.id == connection_id,
            PlatformConnection.platform == platform,
            PlatformConnection.is_active.is_(True),
        )
    )
    connection = result.scalar_one_or_none()
    if connection is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PLATFORM_CONNECTION_NOT_FOUND",
                "reason": f"Active connection not found for platform '{platform}'",
            },
        )
    return connection


async def _load_active_connection_for_user(
    *,
    session: AsyncSession,
    user_id: UUID,
    platform: str,
) -> PlatformConnection:
    result = await session.execute(
        select(PlatformConnection).where(
            PlatformConnection.user_id == user_id,
            PlatformConnection.platform == platform,
            PlatformConnection.is_active.is_(True),
        )
    )
    connection = result.scalars().first()
    if connection is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PLATFORM_CONNECTION_NOT_FOUND",
                "reason": f"Active connection not found for platform '{platform}'",
            },
        )
    return connection


def _validate_signature_headers(
    *,
    signature: str | None,
    timestamp: str | None,
    nonce: str | None,
) -> None:
    if signature and timestamp and nonce:
        return
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={
            "code": "MISSING_WEBHOOK_SIGNATURE_HEADERS",
            "reason": "X-Signature, X-Timestamp and X-Nonce are required",
        },
    )


def _validate_timestamp(timestamp: str) -> None:
    try:
        request_ts = int(timestamp)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_WEBHOOK_TIMESTAMP",
                "reason": "X-Timestamp must be unix seconds",
            },
        ) from exc

    now_ts = int(datetime.now(UTC).timestamp())
    if abs(now_ts - request_ts) > TIMESTAMP_SKEW_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "WEBHOOK_TIMESTAMP_EXPIRED",
                "reason": "Timestamp is outside accepted skew window",
            },
        )


async def _check_nonce_replay(
    *,
    request: Request,
    platform: str,
    connection_id: UUID,
    nonce: str,
) -> None:
    redis = getattr(request.app.state, "redis", None)
    if redis is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "WEBHOOK_REPLAY_PROTECTION_UNAVAILABLE",
                "reason": "Redis is unavailable for replay protection",
            },
        )

    key = f"platform-webhook:{platform}:{connection_id}:{nonce}"
    accepted = await redis.set(key, "1", ex=NONCE_TTL_SECONDS, nx=True)
    if not accepted:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "WEBHOOK_REPLAY_DETECTED",
                "reason": "Nonce already used",
            },
        )


def _verify_hmac_signature(
    *,
    raw_body: bytes,
    signature: str,
    timestamp: str,
    nonce: str,
    secret_ref: str,
) -> None:
    secret = _resolve_webhook_secret(secret_ref)

    received = signature[7:] if signature.startswith("sha256=") else signature
    signing_payload = f"{timestamp}.{nonce}.".encode() + raw_body
    expected = hmac.new(
        secret.encode("utf-8"),
        signing_payload,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, received):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_WEBHOOK_SIGNATURE",
                "reason": "Signature verification failed",
            },
        )


def _resolve_webhook_secret(secret_ref: str) -> str:
    secret = os.getenv(secret_ref)
    if secret:
        return secret
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail={
            "code": "WEBHOOK_SECRET_NOT_CONFIGURED",
            "reason": f"Missing webhook secret from env ref '{secret_ref}'",
        },
    )


def _ensure_debug_endpoint_enabled() -> None:
    settings = get_settings()
    if settings.app.env in {"local", "test"}:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={
            "code": "WEBHOOK_DEBUG_ENDPOINT_DISABLED",
            "reason": "Debug credential endpoint is only available in local/test env.",
        },
    )


async def _load_agent_profile_for_user(
    *,
    session: AsyncSession,
    user_id: UUID,
) -> AgentProfile | None:
    result = await session.execute(select(AgentProfile).where(AgentProfile.user_id == user_id))
    return result.scalar_one_or_none()


async def _count_simulated_messages(
    *,
    session: AsyncSession,
    user_id: UUID,
    platform: str,
) -> int:
    count = await session.scalar(
        select(func.count(Message.id))
        .select_from(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            Conversation.user_id == user_id,
            Conversation.platform == platform,
            Message.sender_type == "platform_user",
            Message.remote_message_id.like(f"{SIMULATED_MESSAGE_ID_PREFIX}%"),
        )
    )
    return int(count or 0)


async def _resolve_simulation_conversation(
    *,
    session: AsyncSession,
    user_id: UUID,
    platform: str,
    conversation_id: UUID | None,
) -> tuple[str, str]:
    if conversation_id is not None:
        conversation = await session.get(Conversation, conversation_id)
        if (
            conversation is None
            or conversation.user_id != user_id
            or conversation.platform != platform
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "CONVERSATION_NOT_FOUND",
                    "reason": "Conversation not found for current user/platform.",
                },
            )
        return (
            conversation.remote_conversation_id,
            conversation.title or "模拟会话",
        )

    result = await session.execute(
        select(Conversation)
        .where(
            Conversation.user_id == user_id,
            Conversation.platform == platform,
        )
        .order_by(Conversation.last_message_at.desc())
        .limit(1)
    )
    latest = result.scalar_one_or_none()
    if latest is not None:
        return latest.remote_conversation_id, latest.title or "模拟会话"

    return f"simulate-{platform}-{str(user_id)[:8]}", "模拟会话"
