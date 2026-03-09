from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel

StreamEventType = Literal[
    "message_started",
    "message_delta",
    "message_completed",
    "message_failed",
    "job_status",
]


class StreamEvent(BaseModel):
    event: StreamEventType
    conversation_id: UUID
    reply_job_id: UUID | None = None
    content: str | None = None
    status: str | None = None
    error: str | None = None
