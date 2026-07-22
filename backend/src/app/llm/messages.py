from enum import StrEnum

from pydantic import BaseModel, ConfigDict, field_validator


class LLMRole(StrEnum):
    system = "system"
    user = "user"
    assistant = "assistant"


class LLMMessage(BaseModel):
    model_config = ConfigDict(frozen=True)

    role: LLMRole
    content: str

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Content cannot be empty or only whitespace")
        return stripped
