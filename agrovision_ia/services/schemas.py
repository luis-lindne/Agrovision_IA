from typing import Literal

from pydantic import BaseModel, Field, field_validator


MAX_CHAT_MESSAGE_LENGTH = 500
MAX_HISTORY_MESSAGES = 8


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Mensagem vazia nao e permitida.")
        return cleaned


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_CHAT_MESSAGE_LENGTH)
    history: list[Message] = Field(default_factory=list)

    @field_validator("history")
    @classmethod
    def validate_history(cls, value: list[Message]) -> list[Message]:
        if len(value) > MAX_HISTORY_MESSAGES:
            raise ValueError(f"Historico deve ter no maximo {MAX_HISTORY_MESSAGES} mensagens.")
        return value
