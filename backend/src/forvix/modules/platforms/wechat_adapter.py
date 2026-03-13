from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

import httpx

from forvix.core.config import get_settings
from forvix.db.models.platform_connection import PlatformConnection
from forvix.modules.platforms.types import (
    FetchMessagesResult,
    RemoteConversation,
    SendReplyResult,
)


class WechatPlatformAdapter:
    def __init__(
        self,
        *,
        client_factory: Callable[[float], httpx.AsyncClient] | None = None,
    ) -> None:
        self.settings = get_settings()
        self._client_factory = client_factory or self._default_client_factory

    async def list_conversations(
        self,
        connection: PlatformConnection,
    ) -> list[RemoteConversation]:
        # Wechat inbound messages are delivered through webhook pushes.
        _ = connection
        return []

    async def fetch_messages(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        sync_mode: str,
        cursor: str | None,
    ) -> FetchMessagesResult:
        # Wechat inbound messages are delivered through webhook pushes.
        _ = (connection, remote_conversation_id, sync_mode)
        return FetchMessagesResult(messages=[], next_cursor=cursor)

    async def send_reply(
        self,
        connection: PlatformConnection,
        remote_conversation_id: str,
        content: str,
        dedupe_key: str,
    ) -> SendReplyResult:
        endpoint = self._build_send_endpoint(connection.rpc_base_url)
        headers = self._build_headers(connection)
        payload = {
            "remote_conversation_id": remote_conversation_id,
            "content": content,
            "dedupe_key": dedupe_key,
        }
        timeout = float(self.settings.rpc.request_timeout_seconds)

        try:
            async with self._client_factory(timeout) as client:
                response = await client.post(endpoint, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise RuntimeError(
                f"Failed to call wechat bridge endpoint '{endpoint}': {exc}"
            ) from exc

        if response.status_code >= 400:
            raise RuntimeError(
                "Wechat bridge rejected message delivery: "
                f"status={response.status_code}, body={response.text[:400]}"
            )

        data = self._parse_json_response(response)
        remote_message_id_raw = data.get("remote_message_id")
        status = str(data.get("status") or "sent")
        raw_payload = data.get("raw_payload")
        normalized_payload: dict[str, object] | None
        if isinstance(raw_payload, dict):
            normalized_payload = raw_payload
        elif raw_payload is None:
            normalized_payload = None
        else:
            normalized_payload = {"bridge_raw_payload": str(raw_payload)}

        return SendReplyResult(
            remote_message_id=str(remote_message_id_raw)
            if remote_message_id_raw is not None
            else None,
            status=status,
            raw_payload=normalized_payload,
        )

    @staticmethod
    def _default_client_factory(timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=timeout)

    @staticmethod
    def _parse_json_response(response: httpx.Response) -> dict[str, Any]:
        try:
            data: Any = response.json()
        except ValueError as exc:
            raise RuntimeError("Wechat bridge returned non-JSON response") from exc
        if not isinstance(data, dict):
            raise RuntimeError("Wechat bridge returned invalid JSON payload")
        return data

    @staticmethod
    def _join_url(base_url: str, path: str) -> str:
        return f"{base_url.rstrip('/')}/{path.lstrip('/')}"

    def _build_send_endpoint(self, connection_rpc_base_url: str) -> str:
        configured_base = connection_rpc_base_url.strip()
        override_base = os.getenv("WECHAT_RPC_BASE_URL", "").strip()
        base_url = override_base or configured_base
        if not base_url:
            raise RuntimeError("Wechat rpc_base_url is empty")
        send_path = os.getenv("WECHAT_RPC_SEND_PATH", "/messages/send")
        return self._join_url(base_url, send_path)

    def _build_headers(self, connection: PlatformConnection) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
        }
        auth_type = connection.rpc_auth_type.lower().strip()
        if auth_type in {"", "none"}:
            return headers
        if auth_type != "bearer":
            raise RuntimeError(f"Unsupported wechat rpc auth type: {connection.rpc_auth_type}")

        token = os.getenv(connection.rpc_auth_secret_ref)
        if not token:
            raise RuntimeError(
                f"Missing wechat rpc bearer token from env ref '{connection.rpc_auth_secret_ref}'"
            )
        headers["Authorization"] = f"Bearer {token}"
        return headers
