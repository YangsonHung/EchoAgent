from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.user import User
from forvix.db.session import get_async_session
from forvix.modules.agent_profiles.schemas import AgentProfileRead, AgentProfileUpdate
from forvix.modules.agent_profiles.service import AgentProfileService
from forvix.modules.auth.backend import current_active_user

router = APIRouter()


@router.get("/agent", response_model=AgentProfileRead)
async def get_agent_settings(
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> AgentProfileRead:
    service = AgentProfileService(session)
    return await service.get_for_user(user)


@router.patch("/agent", response_model=AgentProfileRead)
async def update_agent_settings(
    payload: AgentProfileUpdate,
    user: Annotated[User, Depends(current_active_user)],
    session: AsyncSession = Depends(get_async_session),
) -> AgentProfileRead:
    service = AgentProfileService(session)
    return await service.update_for_user(user, payload)
