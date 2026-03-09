from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class RemoteConversation:
    remote_conversation_id: str
    title: str | None = None
    last_message_at: datetime | None = None


@dataclass(slots=True)
class RemoteMessage:
    remote_message_id: str | None
    sender_type: str
    role: str
    content: str
    occurred_at: datetime
    raw_payload: dict[str, object] | None = None


@dataclass(slots=True)
class FetchMessagesResult:
    messages: list[RemoteMessage] = field(default_factory=list)
    next_cursor: str | None = None


@dataclass(slots=True)
class SendReplyResult:
    remote_message_id: str | None
    status: str
    raw_payload: dict[str, object] | None = None
