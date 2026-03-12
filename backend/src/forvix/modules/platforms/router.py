from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.common.utils import utc_now
from forvix.db.models.platform_connection import PlatformConnection
from forvix.db.session import get_async_session
from forvix.modules.tasks.runtime import AutomatedReplyRuntime

router = APIRouter()
logger = structlog.get_logger(__name__)

NONCE_TTL_SECONDS = 300
TIMESTAMP_SKEW_SECONDS = 300


class WebhookEventPayload(BaseModel):
    connection_id: UUID
    event_id: str = Field(min_length=1, max_length=255)
    message_id: str | None = Field(default=None, max_length=255)
    remote_conversation_id: str = Field(min_length=1, max_length=255)
    conversation_title: str | None = Field(default=None, max_length=255)
    content: str = Field(min_length=1)
    occurred_at: datetime | None = None
    raw_payload: dict[str, Any] | None = None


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
    secret = os.getenv(secret_ref)
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "WEBHOOK_SECRET_NOT_CONFIGURED",
                "reason": f"Missing webhook secret from env ref '{secret_ref}'",
            },
        )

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
