from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.agent_profile import AgentProfile


class AgentProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> AgentProfile | None:
        result = await self.session.execute(
            select(AgentProfile).where(AgentProfile.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def upsert(self, user_id: UUID, payload: dict[str, object]) -> AgentProfile:
        profile = await self.get_by_user_id(user_id)
        if profile is None:
            profile = AgentProfile(id=uuid4(), user_id=user_id, **payload)
            self.session.add(profile)
        else:
            for key, value in payload.items():
                setattr(profile, key, value)

        await self.session.commit()
        await self.session.refresh(profile)
        return profile
