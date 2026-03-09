from __future__ import annotations

from typing import Protocol

from forvix.modules.llm.schemas import (
    GenerateReplyRequest,
    GenerateReplyResult,
    ResolvedModelConfig,
    StreamReply,
)


class LLMGateway(Protocol):
    async def resolve_model(self, model_key: str) -> ResolvedModelConfig: ...

    async def generate(self, request: GenerateReplyRequest) -> GenerateReplyResult: ...

    async def stream(self, request: GenerateReplyRequest) -> StreamReply: ...
