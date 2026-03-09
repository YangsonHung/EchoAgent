from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from forvix.db.models.platform_connection import PlatformConnection
from forvix.modules.platforms.types import FetchMessagesResult, RemoteConversation, SendReplyResult


class MockPlatformAdapter:
    async def list_conversations(
        self,
        connection: PlatformConnection,
    ) -> list[RemoteConversation]:
        return [
            RemoteConversation(
                remote_conversation_id=f"{connection.platform}-demo",
                title=f"{connection.platform} demo conversation",
                last_message_at=datetime.now(UTC),
            )
        ]

    async def fetch_messages(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        sync_mode: str,
        cursor: str | None,
    ) -> FetchMessagesResult:
        next_cursor = cursor or f"{connection.platform}:{remote_conversation_id}:0"
        return FetchMessagesResult(messages=[], next_cursor=next_cursor)

    async def send_reply(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        content: str,
        dedupe_key: str,
    ) -> SendReplyResult:
        return SendReplyResult(
            remote_message_id=str(uuid4()),
            status="sent",
            raw_payload={
                "platform": connection.platform,
                "remote_conversation_id": remote_conversation_id,
                "content": content,
                "dedupe_key": dedupe_key,
            },
        )
