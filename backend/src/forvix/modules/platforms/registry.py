from __future__ import annotations

from fastapi import HTTPException, status

from forvix.modules.platforms.base import PlatformAdapter
from forvix.modules.platforms.mock_adapter import MockPlatformAdapter
from forvix.modules.platforms.wechat_adapter import WechatPlatformAdapter

_REGISTRY: dict[str, PlatformAdapter] = {
    "douyin": MockPlatformAdapter(),
    "xiaohongshu": MockPlatformAdapter(),
    "wechat": WechatPlatformAdapter(),
}


def get_platform_adapter(platform: str) -> PlatformAdapter:
    adapter = _REGISTRY.get(platform)
    if adapter is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "UNSUPPORTED_PLATFORM",
                "reason": f"Unsupported platform: {platform}",
            },
        )
    return adapter
