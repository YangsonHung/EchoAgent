from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.platform_connection import PlatformConnection
from forvix.db.models.user import User
from tests.helpers.auth import register_and_login
from tests.helpers.factories import create_llm_config


@pytest.mark.asyncio
async def test_get_agent_settings_returns_defaults(client: AsyncClient) -> None:
    token = await register_and_login(client)

    response = await client.get(
        "/api/v1/settings/agent",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": None,
        "persona_prompt": "",
        "style_prompt": "",
        "preset_name": None,
        "active_platform": "wechat",
        "auto_reply_enabled": True,
        "default_model_key": "reply-primary",
    }


@pytest.mark.asyncio
async def test_patch_agent_settings_persists_changes(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client)
    await create_llm_config(session, model_key="sales-model")

    response = await client.patch(
        "/api/v1/settings/agent",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "persona_prompt": "Warm and helpful",
            "style_prompt": "Short and direct",
            "preset_name": "sales",
            "active_platform": "xiaohongshu",
            "auto_reply_enabled": False,
            "default_model_key": "sales-model",
        },
    )

    assert response.status_code == 200
    assert response.json()["persona_prompt"] == "Warm and helpful"
    assert response.json()["active_platform"] == "xiaohongshu"
    assert response.json()["auto_reply_enabled"] is False
    assert response.json()["default_model_key"] == "sales-model"


@pytest.mark.asyncio
async def test_patch_agent_settings_rejects_unknown_model_key(client: AsyncClient) -> None:
    token = await register_and_login(client)

    response = await client.patch(
        "/api/v1/settings/agent",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "persona_prompt": "",
            "style_prompt": "",
            "preset_name": None,
            "active_platform": "wechat",
            "auto_reply_enabled": True,
            "default_model_key": "unknown-model",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_MODEL_KEY"


@pytest.mark.asyncio
async def test_patch_agent_settings_creates_profile_record(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client, email="profile@example.com")

    response = await client.patch(
        "/api/v1/settings/agent",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "persona_prompt": "Persona",
            "style_prompt": "Style",
            "preset_name": "demo",
            "active_platform": "wechat",
            "auto_reply_enabled": True,
            "default_model_key": "reply-primary",
        },
    )

    assert response.status_code == 200

    result = await session.execute(select(User).where(User.email == "profile@example.com"))
    user = result.scalar_one()
    profile_response = await client.get(
        "/api/v1/settings/agent",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile_response.status_code == 200
    assert profile_response.json()["id"] is not None
    assert profile_response.json()["persona_prompt"] == "Persona"
    assert user.email == "profile@example.com"

    connection_result = await session.execute(
        select(PlatformConnection).where(
            PlatformConnection.user_id == user.id,
            PlatformConnection.platform == "wechat",
            PlatformConnection.is_active.is_(True),
        )
    )
    connection = connection_result.scalar_one()
    assert connection.rpc_auth_secret_ref == "WECHAT_WEBHOOK_SECRET"
