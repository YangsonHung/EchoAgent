from __future__ import annotations

import re
from datetime import datetime
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

import structlog
from redis.asyncio import Redis
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.common.utils import utc_now
from forvix.db.models.agent_profile import AgentProfile
from forvix.db.models.conversation import Conversation
from forvix.db.models.message import Message
from forvix.db.models.platform_connection import PlatformConnection
from forvix.db.models.reply_job import ReplyJob
from forvix.modules.llm.base import LLMGateway
from forvix.modules.llm.litellm_adapter import LiteLLMGateway
from forvix.modules.platforms.registry import get_platform_adapter
from forvix.modules.platforms.types import RemoteConversation, RemoteMessage
from forvix.modules.reply_engine.service import ReplyEngineService
from forvix.modules.streaming.publisher import publish_stream_event
from forvix.modules.streaming.schemas import StreamEvent

logger = structlog.get_logger(__name__)


class AutomatedReplyRuntime:
    def __init__(
        self,
        session: AsyncSession,
        *,
        redis: Redis | None = None,
        llm_gateway: LLMGateway | None = None,
    ) -> None:
        self.session = session
        self.redis = redis
        self.llm_gateway = llm_gateway

    async def sync_active_connections(self) -> list[UUID]:
        result = await self.session.execute(
            select(PlatformConnection).where(PlatformConnection.is_active.is_(True))
        )
        connections = list(result.scalars().all())
        new_messages: list[UUID] = []
        for connection in connections:
            new_messages.extend(await self.sync_connection(connection.id))
        return new_messages

    async def sync_connection(self, connection_id: UUID) -> list[UUID]:
        connection = await self.session.get(PlatformConnection, connection_id)
        if connection is None:
            return []

        adapter = get_platform_adapter(connection.platform)
        remote_conversations = await adapter.list_conversations(connection)
        created_messages: list[UUID] = []

        for remote_conversation in remote_conversations:
            conversation = await self._upsert_conversation(connection, remote_conversation)
            fetch_result = await adapter.fetch_messages(
                connection=connection,
                remote_conversation_id=conversation.remote_conversation_id,
                sync_mode=conversation.sync_mode,
                cursor=conversation.last_remote_cursor,
            )
            for remote_message in fetch_result.messages:
                created = await self._store_remote_message(conversation, remote_message)
                if created is None:
                    continue
                created_messages.append(created.id)
                await self.create_reply_job_for_message(created.id)

            conversation.last_remote_cursor = fetch_result.next_cursor
            conversation.updated_at = utc_now()

        await self.session.commit()
        return created_messages

    async def ingest_webhook_message(
        self,
        *,
        connection: PlatformConnection,
        remote_conversation_id: str,
        conversation_title: str | None,
        remote_message_id: str | None,
        content: str,
        occurred_at: datetime,
        raw_payload: dict[str, Any] | None,
    ) -> tuple[Message | None, ReplyJob | None]:
        conversation = await self._upsert_conversation(
            connection,
            RemoteConversation(
                remote_conversation_id=remote_conversation_id,
                title=conversation_title or f"{connection.platform} conversation",
                last_message_at=occurred_at,
            ),
        )
        message = await self._store_remote_message(
            conversation,
            RemoteMessage(
                remote_message_id=remote_message_id,
                sender_type="platform_user",
                role="user",
                content=content,
                occurred_at=occurred_at,
                raw_payload=raw_payload,
            ),
        )
        await self.session.commit()
        if message is None:
            return None, None

        reply_job = await self.create_reply_job_for_message(message.id)
        return message, reply_job

    async def create_reply_job_for_message(self, message_id: UUID) -> ReplyJob | None:
        message = await self.session.get(Message, message_id)
        if message is None or message.sender_type != "platform_user":
            return None

        conversation = await self.session.get(Conversation, message.conversation_id)
        if conversation is None:
            return None

        profile = await self._get_agent_profile(conversation.user_id)
        if not profile.auto_reply_enabled:
            return None

        bundle = await ReplyEngineService(self.session).build_request_bundle(
            conversation.user_id,
            conversation.id,
            message.id,
            profile.default_model_key,
        )
        reply_job = ReplyJob(
            id=uuid4(),
            conversation_id=conversation.id,
            trigger_message_id=message.id,
            mode="auto",
            status="queued",
            model_key=bundle.context.model_key,
            prompt_snapshot=self._serialize_prompt(bundle.request.messages),
            retry_count=0,
        )
        self.session.add(reply_job)
        await self.session.commit()
        await self.session.refresh(reply_job)

        from forvix.modules.tasks.jobs import generate_reply_for_job

        generate_reply_for_job.delay(str(reply_job.id))
        logger.info("dispatched_generate_reply", reply_job_id=str(reply_job.id))
        return reply_job

    async def generate_reply(self, reply_job_id: UUID) -> ReplyJob:
        reply_job = await self._get_reply_job(reply_job_id)
        conversation = await self.session.get(Conversation, reply_job.conversation_id)
        assert conversation is not None

        bundle = await ReplyEngineService(self.session).build_request_bundle(
            conversation.user_id,
            conversation.id,
            reply_job.trigger_message_id,
            reply_job.model_key,
        )

        reply_job.status = "generating"
        reply_job.started_at = utc_now()
        reply_job.prompt_snapshot = self._serialize_prompt(bundle.request.messages)
        await self.session.commit()

        await publish_stream_event(
            self.redis,
            StreamEvent(
                event="message_started",
                conversation_id=conversation.id,
                reply_job_id=reply_job.id,
                status=reply_job.status,
            ),
        )

        llm_gateway = self.llm_gateway or LiteLLMGateway(self.session)
        chunks = await llm_gateway.stream(bundle.request)
        content_parts: list[str] = []
        try:
            async for chunk in chunks:
                if chunk.delta:
                    content_parts.append(chunk.delta)
                    await publish_stream_event(
                        self.redis,
                        StreamEvent(
                            event="message_delta",
                            conversation_id=conversation.id,
                            reply_job_id=reply_job.id,
                            content=chunk.delta,
                            status="generating",
                        ),
                    )
            reply_text = self._normalize_reply_text("".join(content_parts))
            reply_job.response_text = reply_text
            reply_job.status = "sending"
            await self._store_generated_reply(reply_job, reply_text)
            await self.session.commit()
            await publish_stream_event(
                self.redis,
                StreamEvent(
                    event="message_completed",
                    conversation_id=conversation.id,
                    reply_job_id=reply_job.id,
                    content=reply_text,
                    status=reply_job.status,
                ),
            )
            return reply_job
        except Exception as exc:
            reply_job.status = "failed"
            reply_job.error_code = "REPLY_GENERATION_FAILED"
            reply_job.error_message = str(exc)
            reply_job.finished_at = utc_now()
            await self.session.commit()
            await publish_stream_event(
                self.redis,
                StreamEvent(
                    event="message_failed",
                    conversation_id=conversation.id,
                    reply_job_id=reply_job.id,
                    error=str(exc),
                    status=reply_job.status,
                ),
            )
            logger.exception(
                "reply_generation_failed",
                reply_job_id=str(reply_job.id),
                error=str(exc),
            )
            raise

    async def send_reply(self, reply_job_id: UUID) -> ReplyJob:
        reply_job = await self._get_reply_job(reply_job_id)
        conversation = await self.session.get(Conversation, reply_job.conversation_id)
        assert conversation is not None
        connection = await self._get_active_connection(conversation.user_id, conversation.platform)
        adapter = get_platform_adapter(conversation.platform)
        reply_message = await self._find_generated_reply_message(reply_job)
        if reply_message is None:
            raise RuntimeError("Generated reply message not found")

        try:
            result = await adapter.send_reply(
                connection=connection,
                remote_conversation_id=conversation.remote_conversation_id,
                content=reply_job.response_text or "",
                dedupe_key=str(reply_job.id),
            )
            reply_message.status = result.status
            reply_message.remote_message_id = result.remote_message_id
            reply_message.raw_payload = result.raw_payload
            reply_job.status = "sent"
            reply_job.finished_at = utc_now()
            await self.session.commit()
            await publish_stream_event(
                self.redis,
                StreamEvent(
                    event="job_status",
                    conversation_id=conversation.id,
                    reply_job_id=reply_job.id,
                    status=reply_job.status,
                ),
            )
            return reply_job
        except Exception as exc:
            reply_job.status = "failed"
            reply_job.error_code = "REPLY_DELIVERY_FAILED"
            reply_job.error_message = str(exc)
            await self.session.commit()
            await publish_stream_event(
                self.redis,
                StreamEvent(
                    event="message_failed",
                    conversation_id=conversation.id,
                    reply_job_id=reply_job.id,
                    error=str(exc),
                    status=reply_job.status,
                ),
            )
            logger.exception(
                "reply_delivery_failed",
                reply_job_id=str(reply_job.id),
                error=str(exc),
            )
            raise

    async def retry_reply_delivery(self, reply_job_id: UUID) -> ReplyJob:
        reply_job = await self._get_reply_job(reply_job_id)
        reply_job.retry_count += 1
        await self.session.commit()
        return await self.send_reply(reply_job_id)

    async def _upsert_conversation(
        self,
        connection: PlatformConnection,
        remote: RemoteConversation,
    ) -> Conversation:
        result = await self.session.execute(
            select(Conversation).where(
                Conversation.user_id == connection.user_id,
                Conversation.platform == connection.platform,
                Conversation.remote_conversation_id == remote.remote_conversation_id,
            )
        )
        conversation = result.scalar_one_or_none()
        if conversation is None:
            conversation = Conversation(
                id=uuid4(),
                user_id=connection.user_id,
                platform_connection_id=connection.id,
                platform=connection.platform,
                remote_conversation_id=remote.remote_conversation_id,
                title=remote.title,
                last_message_at=remote.last_message_at or utc_now(),
                sync_mode=connection.sync_mode,
                status="active",
            )
            self.session.add(conversation)
        else:
            conversation.title = remote.title
            conversation.last_message_at = remote.last_message_at or conversation.last_message_at
        await self.session.flush()
        return conversation

    async def _store_remote_message(
        self,
        conversation: Conversation,
        remote_message: RemoteMessage,
    ) -> Message | None:
        fingerprint = self._message_fingerprint(conversation, remote_message)
        filters = [
            Message.message_fingerprint == fingerprint,
        ]
        if remote_message.remote_message_id is not None:
            filters.append(
                Message.remote_message_id == remote_message.remote_message_id,
            )
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .where(or_(*filters))
        )
        if result.scalar_one_or_none() is not None:
            return None

        message = Message(
            id=uuid4(),
            conversation_id=conversation.id,
            remote_message_id=remote_message.remote_message_id,
            message_fingerprint=fingerprint,
            sender_type=remote_message.sender_type,
            role=remote_message.role,
            content=remote_message.content,
            raw_payload=remote_message.raw_payload,
            status="received",
            occurred_at=remote_message.occurred_at,
        )
        self.session.add(message)
        conversation.last_message_at = remote_message.occurred_at
        await self.session.flush()
        return message

    async def _store_generated_reply(self, reply_job: ReplyJob, reply_text: str) -> Message:
        message = Message(
            id=uuid4(),
            conversation_id=reply_job.conversation_id,
            remote_message_id=None,
            message_fingerprint=f"reply-job:{reply_job.id}",
            sender_type="agent",
            role="assistant",
            content=reply_text,
            raw_payload={"reply_job_id": str(reply_job.id)},
            status="queued",
            occurred_at=utc_now(),
        )
        self.session.add(message)
        await self.session.flush()
        return message

    async def _find_generated_reply_message(self, reply_job: ReplyJob) -> Message | None:
        result = await self.session.execute(
            select(Message)
            .where(
                Message.conversation_id == reply_job.conversation_id,
                Message.role == "assistant",
            )
            .order_by(Message.created_at.desc())
        )
        for message in result.scalars().all():
            payload = message.raw_payload or {}
            if payload.get("reply_job_id") == str(reply_job.id):
                return message
        return None

    async def _get_agent_profile(self, user_id: UUID) -> AgentProfile:
        result = await self.session.execute(
            select(AgentProfile).where(AgentProfile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()
        if profile is not None:
            return profile
        return AgentProfile(
            id=uuid4(),
            user_id=user_id,
            persona_prompt="",
            style_prompt="",
            active_platform="wechat",
            auto_reply_enabled=True,
            default_model_key="reply-primary",
        )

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
            raise RuntimeError(f"No active platform connection for {platform}")
        return connection

    async def _get_reply_job(self, reply_job_id: UUID) -> ReplyJob:
        reply_job = await self.session.get(ReplyJob, reply_job_id)
        if reply_job is None:
            raise RuntimeError("Reply job not found")
        return reply_job

    @staticmethod
    def _message_fingerprint(conversation: Conversation, remote_message: RemoteMessage) -> str:
        raw = "|".join(
            [
                conversation.platform,
                conversation.remote_conversation_id,
                remote_message.remote_message_id or "",
                remote_message.sender_type,
                remote_message.role,
                remote_message.occurred_at.isoformat(),
                remote_message.content,
            ]
        )
        return sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _serialize_prompt(messages: list[Any]) -> str:
        return "\n".join(f"{message.role}: {message.content}" for message in messages)

    @staticmethod
    def _normalize_reply_text(raw_text: str) -> str:
        text = raw_text.strip()
        if not text:
            return ""

        text = re.sub(
            r"```(?:[^\n]*\n)?([\s\S]*?)```",
            lambda match: match.group(1).strip(),
            text,
        )
        text = re.sub(r"`([^`]+)`", r"\1", text)
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.MULTILINE)
        text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"(\*\*|__|\*|_|~~)", "", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
