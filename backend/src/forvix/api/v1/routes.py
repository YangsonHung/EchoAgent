from fastapi import APIRouter

from forvix.modules.agent_profiles.router import router as agent_profiles_router
from forvix.modules.auth.backend import auth_backend, fastapi_users
from forvix.modules.conversations.router import router as conversations_router
from forvix.modules.health.router import router as health_router
from forvix.modules.platforms.router import router as platforms_router
from forvix.modules.streaming.router import router as streaming_router
from forvix.modules.users.router import router as users_router
from forvix.modules.users.schemas import UserCreate, UserRead

router = APIRouter()
router.include_router(health_router, prefix="/health", tags=["health"])
router.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/auth/jwt",
    tags=["auth"],
)
router.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/auth",
    tags=["auth"],
)
router.include_router(agent_profiles_router, prefix="/settings", tags=["settings"])
router.include_router(platforms_router, prefix="/platforms", tags=["platforms"])
router.include_router(conversations_router, prefix="/conversations", tags=["conversations"])
router.include_router(streaming_router, prefix="/conversations", tags=["streaming"])
router.include_router(users_router, prefix="/users", tags=["users"])
