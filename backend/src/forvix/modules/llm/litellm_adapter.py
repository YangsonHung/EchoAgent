from __future__ import annotations

import os
from typing import Any, cast

import structlog
from litellm import acompletion
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.core.config import get_settings
from forvix.modules.llm.errors import LLMConfigurationError
from forvix.modules.llm.schemas import (
    GenerateReplyRequest,
    GenerateReplyResult,
    ResolvedModelConfig,
    StreamChunk,
    StreamReply,
)
from forvix.modules.llm.service import LLMConfigResolver

logger = structlog.get_logger(__name__)


class LiteLLMGateway:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.settings = get_settings()
        self.resolver = LLMConfigResolver(session)

    async def resolve_model(self, model_key: str) -> ResolvedModelConfig:
        return await self.resolver.resolve(model_key)

    async def generate(self, request: GenerateReplyRequest) -> GenerateReplyResult:
        resolved = await self.resolve_model(request.model_key)
        logger.info(
            "llm_generate_started",
            model_key=resolved.model_key,
            provider=resolved.provider,
            model=resolved.model_name,
            api_base=resolved.api_base,
        )
        logger.debug(
            "llm_generate_params",
            request_model_key=request.model_key,
            request_timeout_seconds=self.settings.llm.request_timeout_seconds,
            override_temperature=request.temperature,
            override_max_tokens=request.max_tokens,
        )
        temperature = (
            request.temperature if request.temperature is not None else resolved.temperature
        )
        max_tokens = request.max_tokens if request.max_tokens is not None else resolved.max_tokens
        response = await acompletion(
            model=self._model_identifier(resolved),
            messages=[message.model_dump() for message in request.messages],
            timeout=self.settings.llm.request_timeout_seconds,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=resolved.api_base,
            api_key=self._api_key(resolved),
        )

        text = self._extract_message_text(response)
        finish_reason = self._extract_finish_reason(response)
        usage = self._serialize_usage(getattr(response, "usage", None))
        return GenerateReplyResult(
            text=text,
            provider=resolved.provider,
            model=resolved.model_name,
            finish_reason=finish_reason,
            usage=usage,
        )

    async def stream(self, request: GenerateReplyRequest) -> StreamReply:
        resolved = await self.resolve_model(request.model_key)
        logger.info(
            "llm_stream_started",
            model_key=resolved.model_key,
            provider=resolved.provider,
            model=resolved.model_name,
            api_base=resolved.api_base,
        )
        logger.debug(
            "llm_stream_params",
            request_model_key=request.model_key,
            request_timeout_seconds=self.settings.llm.request_timeout_seconds,
            override_temperature=request.temperature,
            override_max_tokens=request.max_tokens,
        )
        temperature = (
            request.temperature if request.temperature is not None else resolved.temperature
        )
        max_tokens = request.max_tokens if request.max_tokens is not None else resolved.max_tokens
        stream = await acompletion(
            model=self._model_identifier(resolved),
            messages=[message.model_dump() for message in request.messages],
            timeout=self.settings.llm.request_timeout_seconds,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            base_url=resolved.api_base,
            api_key=self._api_key(resolved),
        )

        async def iterate() -> StreamReply:
            async for chunk in cast(Any, stream):
                delta = self._extract_delta_text(chunk)
                finish_reason = self._extract_finish_reason(chunk)
                usage = self._serialize_usage(getattr(chunk, "usage", None))
                if not delta and finish_reason is None and usage is None:
                    continue
                yield StreamChunk(
                    delta=delta,
                    provider=resolved.provider,
                    model=resolved.model_name,
                    finish_reason=finish_reason,
                    usage=usage,
                )

        return iterate()

    def _api_key(self, resolved: ResolvedModelConfig) -> str:
        api_key = os.getenv(resolved.api_key_ref)
        if not api_key:
            raise LLMConfigurationError(
                f"Missing API key for model '{resolved.model_key}' via env '{resolved.api_key_ref}'"
            )
        return api_key

    @staticmethod
    def _model_identifier(resolved: ResolvedModelConfig) -> str:
        if "/" in resolved.model_name:
            return resolved.model_name
        return f"{resolved.provider}/{resolved.model_name}"

    @staticmethod
    def _extract_message_text(response: Any) -> str:
        choice = response.choices[0]
        message = getattr(choice, "message", None)
        if message is not None:
            return getattr(message, "content", "") or ""
        if isinstance(choice, dict):
            return choice.get("message", {}).get("content", "") or ""
        return ""

    @staticmethod
    def _extract_delta_text(chunk: Any) -> str:
        choice = chunk.choices[0]
        delta = getattr(choice, "delta", None)
        if delta is not None:
            return getattr(delta, "content", "") or ""
        if isinstance(choice, dict):
            return choice.get("delta", {}).get("content", "") or ""
        return ""

    @staticmethod
    def _extract_finish_reason(response: Any) -> str | None:
        choice = response.choices[0]
        finish_reason = getattr(choice, "finish_reason", None)
        if finish_reason is not None:
            return str(finish_reason)
        if isinstance(choice, dict):
            value = choice.get("finish_reason")
            return str(value) if value is not None else None
        return None

    @staticmethod
    def _serialize_usage(usage: Any) -> dict[str, int | float | None] | None:
        if usage is None:
            return None
        if hasattr(usage, "model_dump"):
            return usage.model_dump()
        if isinstance(usage, dict):
            return usage
        return None
