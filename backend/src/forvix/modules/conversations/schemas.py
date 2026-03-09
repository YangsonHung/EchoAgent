from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

MessageStatus = Literal["received", "queued", "sent", "failed", "generating"]
ConversationStatus = Literal["active", "archived", "error"]


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    platform: str
    remote_conversation_id: str
    title: str | None = None
    last_message_at: datetime
    status: ConversationStatus
    sync_mode: str


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    sender_type: str
    role: str
    content: str
    status: MessageStatus
    occurred_at: datetime
    remote_message_id: str | None = None


class ManualMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class ConversationDetail(BaseModel):
    conversation: ConversationRead
    messages: list[MessageRead]
