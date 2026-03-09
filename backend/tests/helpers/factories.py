from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from forvix.common.utils import utc_now
from forvix.db.models.agent_profile import AgentProfile
from forvix.db.models.conversation import Conversation
from forvix.db.models.llm_config import LLMConfig
from forvix.db.models.message import Message
from forvix.db.models.platform_connection import PlatformConnection
from forvix.db.models.reply_job import ReplyJob


async def create_agent_profile(
    session: AsyncSession,
    user_id: UUID,
    **overrides: object,
) -> AgentProfile:
    payload: dict[str, object] = {
        "id": uuid4(),
        "user_id": user_id,
        "persona_prompt": "Helpful persona",
        "style_prompt": "Short and warm",
        "preset_name": None,
        "active_platform": "wechat",
        "auto_reply_enabled": True,
        "default_model_key": "reply-primary",
    }
    payload.update(overrides)
    profile = AgentProfile(**payload)
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


async def create_platform_connection(
    session: AsyncSession,
    user_id: UUID,
    **overrides: object,
) -> PlatformConnection:
    payload: dict[str, object] = {
        "id": uuid4(),
        "user_id": user_id,
        "platform": "wechat",
        "rpc_base_url": "https://mock.rpc.local",
        "rpc_auth_type": "bearer",
        "rpc_auth_secret_ref": "MOCK_RPC_TOKEN",
        "sync_mode": "incremental",
        "is_active": True,
    }
    payload.update(overrides)
    connection = PlatformConnection(**payload)
    session.add(connection)
    await session.commit()
    await session.refresh(connection)
    return connection


async def create_conversation(
    session: AsyncSession,
    user_id: UUID,
    **overrides: object,
) -> Conversation:
    payload: dict[str, object] = {
        "id": uuid4(),
        "user_id": user_id,
        "platform": "wechat",
        "remote_conversation_id": str(uuid4()),
        "title": "Demo conversation",
        "last_message_at": utc_now(),
        "sync_mode": "incremental",
        "status": "active",
    }
    payload.update(overrides)
    conversation = Conversation(**payload)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return conversation


async def create_message(
    session: AsyncSession,
    conversation_id: UUID,
    **overrides: object,
) -> Message:
    payload: dict[str, object] = {
        "id": uuid4(),
        "conversation_id": conversation_id,
        "remote_message_id": None,
        "message_fingerprint": str(uuid4()),
        "sender_type": "platform_user",
        "role": "user",
        "content": "Hello",
        "status": "received",
        "occurred_at": utc_now(),
        "raw_payload": None,
    }
    payload.update(overrides)
    message = Message(**payload)
    session.add(message)
    await session.commit()
    await session.refresh(message)
    return message


async def create_llm_config(
    session: AsyncSession,
    **overrides: object,
) -> LLMConfig:
    payload: dict[str, object] = {
        "id": uuid4(),
        "model_key": "alt-model",
        "provider": "openai",
        "model_name": "gpt-4o-mini",
        "api_base": None,
        "api_key_ref": "OPENAI_API_KEY",
        "temperature": 0.7,
        "max_tokens": 512,
        "streaming_enabled": True,
        "fallback_model_key": None,
        "is_active": True,
    }
    payload.update(overrides)
    config = LLMConfig(**payload)
    session.add(config)
    await session.commit()
    await session.refresh(config)
    return config


async def create_reply_job(
    session: AsyncSession,
    conversation_id: UUID,
    trigger_message_id: UUID,
    **overrides: object,
) -> ReplyJob:
    payload: dict[str, object] = {
        "id": uuid4(),
        "conversation_id": conversation_id,
        "trigger_message_id": trigger_message_id,
        "mode": "auto",
        "status": "queued",
        "model_key": "reply-primary",
        "prompt_snapshot": "",
        "retry_count": 0,
    }
    payload.update(overrides)
    reply_job = ReplyJob(**payload)
    session.add(reply_job)
    await session.commit()
    await session.refresh(reply_job)
    return reply_job
