from typing import Annotated

from fastapi import APIRouter, Depends

from forvix.db.models.user import User
from forvix.modules.auth.backend import current_active_user
from forvix.modules.users.schemas import UserRead

router = APIRouter()


@router.get("/me", response_model=UserRead)
async def read_current_user(user: Annotated[User, Depends(current_active_user)]) -> User:
    return user
