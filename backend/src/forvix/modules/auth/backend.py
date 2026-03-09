from uuid import UUID

from fastapi_users import FastAPIUsers
from fastapi_users.authentication import AuthenticationBackend, BearerTransport, JWTStrategy

from forvix.core.config import get_settings
from forvix.db.models.user import User
from forvix.modules.auth.manager import get_user_manager

settings = get_settings()
bearer_transport = BearerTransport(tokenUrl="api/v1/auth/jwt/login")


def get_jwt_strategy() -> JWTStrategy[User, UUID]:
    return JWTStrategy(
        secret=settings.auth.secret,
        lifetime_seconds=settings.auth.token_lifetime_seconds,
    )


auth_backend = AuthenticationBackend[User, UUID](
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

fastapi_users = FastAPIUsers[User, UUID](
    get_user_manager,
    [auth_backend],
)

current_active_user = fastapi_users.current_user(active=True)
