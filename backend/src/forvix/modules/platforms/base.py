from __future__ import annotations

from typing import Protocol

from forvix.db.models.platform_connection import PlatformConnection
from forvix.modules.platforms.types import FetchMessagesResult, RemoteConversation, SendReplyResult


class PlatformAdapter(Protocol):
    async def list_conversations(
        self,
        connection: PlatformConnection,
    ) -> list[RemoteConversation]: ...

    async def fetch_messages(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        sync_mode: str,
        cursor: str | None,
    ) -> FetchMessagesResult: ...

    async def send_reply(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        content: str,
        dedupe_key: str,
    ) -> SendReplyResult: ...
