from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

PlatformType = Literal["douyin", "xiaohongshu", "wechat"]


class AgentProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | None = None
    persona_prompt: str = ""
    style_prompt: str = ""
    preset_name: str | None = None
    active_platform: PlatformType = "wechat"
    auto_reply_enabled: bool = True
    default_model_key: str = "reply-primary"


class AgentProfileUpdate(BaseModel):
    persona_prompt: str = Field(default="")
    style_prompt: str = Field(default="")
    preset_name: str | None = None
    active_platform: PlatformType = "wechat"
    auto_reply_enabled: bool = True
    default_model_key: str = Field(min_length=1, max_length=120)
