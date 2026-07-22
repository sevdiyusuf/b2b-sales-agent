from enum import StrEnum
from typing import Annotated, TypedDict
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from app.application.models.technical_request import TechnicalRequestAnalysis
from app.llm.context import LLMContext
from app.llm.models import LLMResponseMeta


class AgentStatus(StrEnum):
    pending = "pending"
    analyzing = "analyzing"
    completed = "completed"
    failed = "failed"


class AgentError(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str
    retryable: bool = False
    node: str

    @field_validator("code", "message", "node")
    @classmethod
    def validate_non_empty_string(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be empty or whitespace-only")
        return stripped


def append_agent_errors(
    current: tuple[AgentError, ...],
    update: tuple[AgentError, ...],
) -> tuple[AgentError, ...]:
    return current + update


class TechnicalRequestAgentState(TypedDict):
    request_id: str
    actor_id: UUID | None
    request_text: str
    status: AgentStatus
    analysis: TechnicalRequestAnalysis | None
    llm_meta: LLMResponseMeta | None
    errors: Annotated[tuple[AgentError, ...], append_agent_errors]


class TechnicalRequestAgentUpdate(TypedDict, total=False):
    status: AgentStatus
    analysis: TechnicalRequestAnalysis | None
    llm_meta: LLMResponseMeta | None
    errors: tuple[AgentError, ...]


def create_initial_technical_request_state(
    *,
    request_text: str,
    context: LLMContext,
) -> TechnicalRequestAgentState:
    return {
        "request_id": context.request_id,
        "actor_id": context.actor_id,
        "request_text": request_text,
        "status": AgentStatus.pending,
        "analysis": None,
        "llm_meta": None,
        "errors": (),
    }
