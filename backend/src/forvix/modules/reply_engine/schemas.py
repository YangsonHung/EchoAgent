from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel

from forvix.modules.llm.schemas import ChatMessage, GenerateReplyRequest


class ReplyContext(BaseModel):
    conversation_id: UUID
    trigger_message_id: UUID | None = None
    model_key: str
    messages: list[ChatMessage]
    system_prompt: str


class ReplyRequestBundle(BaseModel):
    context: ReplyContext
    request: GenerateReplyRequest
