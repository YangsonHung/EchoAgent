from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Literal

from pydantic import BaseModel, Field

MessageRole = Literal["system", "user", "assistant"]


class ChatMessage(BaseModel):
    role: MessageRole
    content: str = Field(min_length=1)


class ResolvedModelConfig(BaseModel):
    model_key: str
    provider: str
    model_name: str
    api_key_ref: str
    api_base: str | None = None
    temperature: float = 0.7
    max_tokens: int | None = None
    streaming_enabled: bool = True
    fallback_model_key: str | None = None


class GenerateReplyRequest(BaseModel):
    model_key: str
    messages: list[ChatMessage]
    temperature: float | None = None
    max_tokens: int | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class GenerateReplyResult(BaseModel):
    text: str
    provider: str
    model: str
    finish_reason: str | None = None
    usage: dict[str, int | float | None] | None = None


class StreamChunk(BaseModel):
    delta: str = ""
    provider: str
    model: str
    finish_reason: str | None = None
    usage: dict[str, int | float | None] | None = None


StreamReply = AsyncIterator[StreamChunk]
