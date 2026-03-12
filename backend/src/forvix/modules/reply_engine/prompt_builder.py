from __future__ import annotations

from forvix.db.models.agent_profile import AgentProfile
from forvix.db.models.message import Message
from forvix.modules.llm.schemas import ChatMessage


def build_system_prompt(profile: AgentProfile, platform: str) -> str:
    persona = (
        profile.persona_prompt.strip()
        or "You are a helpful assistant replying on behalf of the user."
    )
    style = (
        profile.style_prompt.strip()
        or "Keep replies concise, natural, and aligned with the ongoing chat."
    )
    return (
        f"Platform: {platform}\n"
        f"Persona: {persona}\n"
        f"Style: {style}\n"
        "Output plain text only. Do not use Markdown formatting.\n"
        "Reply in a way that continues the conversation naturally "
        "and avoids exposing internal logic."
    )


def build_history_messages(messages: list[Message]) -> list[ChatMessage]:
    history: list[ChatMessage] = []
    for item in messages:
        role = item.role if item.role in {"system", "user", "assistant"} else "user"
        history.append(ChatMessage(role=role, content=item.content))
    return history
