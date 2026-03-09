import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_login_and_get_current_user(client: AsyncClient) -> None:
    register_response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "password": "StrongPass1",
            "full_name": "Alice",
        },
    )

    assert register_response.status_code == 201
    payload = register_response.json()
    assert payload["email"] == "alice@example.com"
    assert payload["full_name"] == "Alice"

    login_response = await client.post(
        "/api/v1/auth/jwt/login",
        data={
            "username": "alice@example.com",
            "password": "StrongPass1",
        },
    )

    assert login_response.status_code == 200
    token_payload = login_response.json()
    assert token_payload["token_type"] == "bearer"

    me_response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token_payload['access_token']}"},
    )

    assert me_response.status_code == 200
    me_payload = me_response.json()
    assert me_payload["email"] == "alice@example.com"
    assert me_payload["full_name"] == "Alice"


@pytest.mark.asyncio
async def test_register_rejects_duplicate_email(client: AsyncClient) -> None:
    payload = {
        "email": "taken@example.com",
        "password": "StrongPass1",
        "full_name": "Taken User",
    }

    first_response = await client.post("/api/v1/auth/register", json=payload)
    second_response = await client.post("/api/v1/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "REGISTER_USER_ALREADY_EXISTS"


@pytest.mark.asyncio
async def test_register_rejects_invalid_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "StrongPass1",
            "full_name": "Bad Email",
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any(item["loc"][-1] == "email" for item in detail)


@pytest.mark.asyncio
async def test_register_rejects_weak_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak@example.com",
            "password": "weak",
            "full_name": "Weak User",
        },
    )

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail["code"] == "REGISTER_INVALID_PASSWORD"
    assert "Password must be at least 8 characters long." in detail["reason"]


@pytest.mark.asyncio
async def test_login_rejects_invalid_password(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "password": "StrongPass1",
            "full_name": "Alice",
        },
    )

    response = await client.post(
        "/api/v1/auth/jwt/login",
        data={
            "username": "alice@example.com",
            "password": "WrongPass1",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "LOGIN_BAD_CREDENTIALS"


@pytest.mark.asyncio
async def test_login_rejects_unknown_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/jwt/login",
        data={
            "username": "missing@example.com",
            "password": "StrongPass1",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "LOGIN_BAD_CREDENTIALS"
