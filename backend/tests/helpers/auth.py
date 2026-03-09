from httpx import AsyncClient


async def register_and_login(client: AsyncClient, email: str = "alice@example.com") -> str:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPass1",
            "full_name": "Alice",
        },
    )
    response = await client.post(
        "/api/v1/auth/jwt/login",
        data={
            "username": email,
            "password": "StrongPass1",
        },
    )
    return response.json()["access_token"]
