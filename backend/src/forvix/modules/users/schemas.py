from uuid import UUID

from fastapi_users import schemas
from pydantic import ConfigDict


class UserRead(schemas.BaseUser[UUID]):
    full_name: str | None = None


class UserCreate(schemas.BaseUserCreate):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = None
