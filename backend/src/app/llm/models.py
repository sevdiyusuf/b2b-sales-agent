from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.llm.messages import LLMMessage


class LLMRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    messages: tuple[LLMMessage, ...]

    @field_validator("messages")
    @classmethod
    def validate_messages(cls, v: tuple[LLMMessage, ...]) -> tuple[LLMMessage, ...]:
        if len(v) < 1:
            raise ValueError("At least one message is required")
        return v


class LLMUsage(BaseModel):
    model_config = ConfigDict(frozen=True)

    input_tokens: int
    output_tokens: int
    total_tokens: int

    @field_validator("input_tokens", "output_tokens", "total_tokens")
    @classmethod
    def validate_non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Token counts cannot be negative")
        return v

    @model_validator(mode="after")
    def validate_total_tokens(self) -> "LLMUsage":
        if self.total_tokens != self.input_tokens + self.output_tokens:
            raise ValueError("Total tokens must equal input + output tokens")
        return self


class LLMResponseMeta(BaseModel):
    model_config = ConfigDict(frozen=True)

    request_id: str
    provider: str
    model: str
    duration_ms: float
    usage: LLMUsage

    @field_validator("provider", "model")
    @classmethod
    def validate_non_empty_string(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Provider and model cannot be empty or only whitespace")
        return stripped

    @field_validator("duration_ms")
    @classmethod
    def validate_duration(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Duration cannot be negative")
        return v


class LLMResponse[OutputT: BaseModel](BaseModel):
    model_config = ConfigDict(frozen=True)

    output: OutputT
    meta: LLMResponseMeta
