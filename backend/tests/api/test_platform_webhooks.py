from __future__ import annotations

import hashlib
import hmac
import json
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.message import Message
from forvix.db.models.reply_job import ReplyJob
from forvix.db.models.user import User
from forvix.modules.tasks import jobs
from tests.helpers.auth import register_and_login
from tests.helpers.factories import (
    create_agent_profile,
    create_conversation,
    create_message,
    create_platform_connection,
)


def _build_signature(secret: str, timestamp: str, nonce: str, body: bytes) -> str:
    payload = f"{timestamp}.{nonce}.".encode() + body
    digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


@pytest.mark.asyncio
async def test_get_webhook_debug_credentials_returns_secret_and_connection_id(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    token = await register_and_login(client, email="webhook-debug@example.com")
    result = await session.execute(select(User).where(User.email == "webhook-debug@example.com"))
    user = result.scalar_one()
    connection = await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_auth_secret_ref="WEBHOOK_SECRET_DEBUG",
    )
    monkeypatch.setenv("WEBHOOK_SECRET_DEBUG", "secret-debug")

    response = await client.get(
        "/api/v1/platforms/wechat/webhook/debug-credentials",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["platform"] == "wechat"
    assert payload["connection_id"] == str(connection.id)
    assert payload["secret_ref"] == "WEBHOOK_SECRET_DEBUG"
    assert payload["secret"] == "secret-debug"
    assert payload["webhook_url"].endswith("/api/v1/platforms/wechat/webhook")


@pytest.mark.asyncio
async def test_get_webhook_debug_credentials_requires_active_connection(
    client,
) -> None:
    token = await register_and_login(client, email="webhook-missing-connection@example.com")

    response = await client.get(
        "/api/v1/platforms/wechat/webhook/debug-credentials",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "PLATFORM_CONNECTION_NOT_FOUND"


@pytest.mark.asyncio
async def test_simulate_incoming_message_creates_reply_job(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    token = await register_and_login(client, email="simulate-success@example.com")
    result = await session.execute(select(User).where(User.email == "simulate-success@example.com"))
    user = result.scalar_one()
    await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_auth_secret_ref="WEBHOOK_SECRET_SIMULATE_OK",
    )
    await create_agent_profile(
        session,
        user.id,
        persona_prompt="你是一个专业销售顾问。",
        auto_reply_enabled=True,
    )
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)

    response = await client.post(
        "/api/v1/platforms/wechat/simulate-incoming",
        json={},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["used_message_index"] == 1
    assert payload["remaining_quota"] == 9
    assert payload["reply_job_id"] is not None

    message_count = await session.scalar(select(func.count()).select_from(Message))
    reply_job_count = await session.scalar(select(func.count()).select_from(ReplyJob))
    assert message_count == 1
    assert reply_job_count == 1


@pytest.mark.asyncio
async def test_simulate_incoming_message_requires_persona(
    client,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client, email="simulate-no-persona@example.com")
    result = await session.execute(
        select(User).where(User.email == "simulate-no-persona@example.com")
    )
    user = result.scalar_one()
    await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_auth_secret_ref="WEBHOOK_SECRET_SIMULATE_PERSONA",
    )

    response = await client.post(
        "/api/v1/platforms/wechat/simulate-incoming",
        json={},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "SIMULATE_PERSONA_REQUIRED"


@pytest.mark.asyncio
async def test_simulate_incoming_message_limit_reached(
    client,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client, email="simulate-limit@example.com")
    result = await session.execute(select(User).where(User.email == "simulate-limit@example.com"))
    user = result.scalar_one()
    await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_auth_secret_ref="WEBHOOK_SECRET_SIMULATE_LIMIT",
    )
    await create_agent_profile(
        session,
        user.id,
        persona_prompt="你是一个客服助手。",
        auto_reply_enabled=True,
    )
    conversation = await create_conversation(
        session,
        user.id,
        platform="wechat",
        remote_conversation_id="simulate-seeded-conversation",
    )
    for index in range(1, 11):
        await create_message(
            session,
            conversation.id,
            sender_type="platform_user",
            role="user",
            remote_message_id=f"simulate-incoming:{index}",
            content=f"seed-{index}",
        )

    response = await client.post(
        "/api/v1/platforms/wechat/simulate-incoming",
        json={},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "SIMULATE_LIMIT_REACHED"


@pytest.mark.asyncio
async def test_platform_webhook_creates_message_and_reply_job(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await register_and_login(client, email="webhook@example.com")
    result = await session.execute(select(User).where(User.email == "webhook@example.com"))
    user = result.scalar_one()
    connection = await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_auth_secret_ref="WEBHOOK_SECRET_TEST",
    )

    monkeypatch.setenv("WEBHOOK_SECRET_TEST", "secret-123")
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)

    payload = {
        "connection_id": str(connection.id),
        "event_id": "evt-1001",
        "message_id": "msg-1001",
        "remote_conversation_id": "wx-conv-1",
        "content": "你好，我要咨询下价格",
        "occurred_at": datetime.now(UTC).isoformat(),
        "raw_payload": {"source": "third-party"},
    }
    body = json.dumps(payload).encode("utf-8")
    timestamp = str(int(datetime.now(UTC).timestamp()))
    nonce = "nonce-1"

    response = await client.post(
        "/api/v1/platforms/wechat/webhook",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Timestamp": timestamp,
            "X-Nonce": nonce,
            "X-Signature": _build_signature("secret-123", timestamp, nonce, body),
        },
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["duplicated"] is False
    assert response.json()["reply_job_id"] is not None

    message_count = await session.scalar(select(func.count()).select_from(Message))
    reply_job_count = await session.scalar(select(func.count()).select_from(ReplyJob))
    assert message_count == 1
    assert reply_job_count == 1


@pytest.mark.asyncio
async def test_platform_webhook_rejects_nonce_replay(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await register_and_login(client, email="webhook-replay@example.com")
    result = await session.execute(
        select(User).where(User.email == "webhook-replay@example.com")
    )
    user = result.scalar_one()
    connection = await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_auth_secret_ref="WEBHOOK_SECRET_REPLAY",
    )

    monkeypatch.setenv("WEBHOOK_SECRET_REPLAY", "secret-456")
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)

    payload = {
        "connection_id": str(connection.id),
        "event_id": "evt-2001",
        "remote_conversation_id": "wx-conv-2",
        "content": "测试重放",
    }
    body = json.dumps(payload).encode("utf-8")
    timestamp = str(int(datetime.now(UTC).timestamp()))
    nonce = "nonce-replay"
    signature = _build_signature("secret-456", timestamp, nonce, body)
    headers = {
        "Content-Type": "application/json",
        "X-Timestamp": timestamp,
        "X-Nonce": nonce,
        "X-Signature": signature,
    }

    first = await client.post("/api/v1/platforms/wechat/webhook", content=body, headers=headers)
    second = await client.post("/api/v1/platforms/wechat/webhook", content=body, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "WEBHOOK_REPLAY_DETECTED"


@pytest.mark.asyncio
async def test_platform_webhook_duplicate_message_id_is_idempotent(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await register_and_login(client, email="webhook-idempotent@example.com")
    result = await session.execute(
        select(User).where(User.email == "webhook-idempotent@example.com")
    )
    user = result.scalar_one()
    connection = await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_auth_secret_ref="WEBHOOK_SECRET_IDEMPOTENT",
    )

    monkeypatch.setenv("WEBHOOK_SECRET_IDEMPOTENT", "secret-789")
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)

    payload = {
        "connection_id": str(connection.id),
        "event_id": "evt-3001",
        "message_id": "msg-3001",
        "remote_conversation_id": "wx-conv-3",
        "content": "同一条消息推送两次",
    }
    body = json.dumps(payload).encode("utf-8")
    timestamp = str(int(datetime.now(UTC).timestamp()))

    headers_1 = {
        "Content-Type": "application/json",
        "X-Timestamp": timestamp,
        "X-Nonce": "nonce-idempotent-1",
        "X-Signature": _build_signature("secret-789", timestamp, "nonce-idempotent-1", body),
    }
    headers_2 = {
        "Content-Type": "application/json",
        "X-Timestamp": timestamp,
        "X-Nonce": "nonce-idempotent-2",
        "X-Signature": _build_signature("secret-789", timestamp, "nonce-idempotent-2", body),
    }

    first = await client.post("/api/v1/platforms/wechat/webhook", content=body, headers=headers_1)
    second = await client.post("/api/v1/platforms/wechat/webhook", content=body, headers=headers_2)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["duplicated"] is True

    message_count = await session.scalar(select(func.count()).select_from(Message))
    assert message_count == 1
