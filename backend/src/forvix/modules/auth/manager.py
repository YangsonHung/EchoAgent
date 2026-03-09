from collections.abc import AsyncGenerator
from typing import Any
from uuid import UUID

import structlog
from fastapi import Depends, Request
from fastapi_users import BaseUserManager, UUIDIDMixin, exceptions
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.core.config import get_settings
from forvix.db.models.user import User
from forvix.db.session import get_async_session
from forvix.modules.auth.validators import validate_password_or_raise

logger = structlog.get_logger(__name__)
settings = get_settings()


async def get_user_db(
    session: AsyncSession = Depends(get_async_session),
) -> AsyncGenerator[SQLAlchemyUserDatabase[User, UUID]]:
    yield SQLAlchemyUserDatabase(session, User)


class UserManager(UUIDIDMixin, BaseUserManager[User, UUID]):
    reset_password_token_secret = settings.auth.secret
    verification_token_secret = settings.auth.secret

    async def validate_password(self, password: str, user: Any) -> None:
        try:
            validate_password_or_raise(password)
        except ValueError as exc:
            raise exceptions.InvalidPasswordException(reason=str(exc)) from exc

    async def on_after_register(self, user: User, request: Request | None = None) -> None:
        logger.info(
            "user_registered",
            user_id=str(user.id),
            email=user.email,
            has_request=request is not None,
        )


async def get_user_manager(
    user_db: SQLAlchemyUserDatabase[User, UUID] = Depends(get_user_db),
) -> AsyncGenerator[UserManager]:
    yield UserManager(user_db)
