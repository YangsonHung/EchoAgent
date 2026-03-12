from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from forvix.db.models.platform_connection import PlatformConnection
from forvix.modules.platforms.types import (
    FetchMessagesResult,
    RemoteConversation,
    RemoteMessage,
    SendReplyResult,
)

_MOCK_CONVERSATIONS: dict[str, str] = {
    "douyin": "抖音潜在客户",
    "xiaohongshu": "小红书咨询用户",
}

_MOCK_USER_MESSAGES: list[str] = [
    "明天去哪里玩",
    "晚上吃了吗",
    "中午的饭还在吗",
    "周六有空吗",
    "代码写完了吗",
]


class MockPlatformAdapter:
    async def list_conversations(
        self,
        connection: PlatformConnection,
    ) -> list[RemoteConversation]:
        if connection.platform == "wechat":
            # Wechat inbound messages are now delivered via webhook.
            return []
        title = _MOCK_CONVERSATIONS.get(
            connection.platform, f"{connection.platform} demo conversation"
        )
        return [
            RemoteConversation(
                remote_conversation_id=f"{connection.platform}-demo",
                title=title,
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
        if connection.platform == "wechat":
            return FetchMessagesResult(messages=[], next_cursor=cursor)
        counter = 0
        if cursor is not None:
            parts = cursor.rsplit(":", 1)
            counter = int(parts[-1]) if parts[-1].isdigit() else 0

        if counter >= len(_MOCK_USER_MESSAGES):
            return FetchMessagesResult(messages=[], next_cursor=cursor)

        now = datetime.now(UTC)
        msg = RemoteMessage(
            remote_message_id=f"mock-{remote_conversation_id}-{counter}",
            sender_type="platform_user",
            role="user",
            content=_MOCK_USER_MESSAGES[counter],
            occurred_at=now - timedelta(seconds=len(_MOCK_USER_MESSAGES) - counter),
        )
        next_cursor = f"{connection.platform}:{remote_conversation_id}:{counter + 1}"
        return FetchMessagesResult(messages=[msg], next_cursor=next_cursor)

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
