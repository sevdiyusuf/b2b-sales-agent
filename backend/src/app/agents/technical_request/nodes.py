from collections.abc import Awaitable, Callable

from app.agents.technical_request.state import (
    AgentError,
    AgentStatus,
    TechnicalRequestAgentState,
    TechnicalRequestAgentUpdate,
)
from app.application.services.technical_request_analyzer import TechnicalRequestAnalyzer
from app.core.exceptions import ApplicationError
from app.llm.context import LLMContext
from app.llm.exceptions import LLMError

BEGIN_ANALYSIS_NODE = "begin_analysis"
ANALYZE_TECHNICAL_REQUEST_NODE = "analyze_technical_request"


def begin_analysis_node(
    state: TechnicalRequestAgentState,
) -> TechnicalRequestAgentUpdate:
    return {
        "status": AgentStatus.analyzing,
    }


def create_analyze_technical_request_node(
    *,
    analyzer: TechnicalRequestAnalyzer,
) -> Callable[[TechnicalRequestAgentState], Awaitable[TechnicalRequestAgentUpdate]]:
    async def analyze_technical_request_node(
        state: TechnicalRequestAgentState,
    ) -> TechnicalRequestAgentUpdate:
        context = LLMContext(
            request_id=state["request_id"],
            actor_id=state["actor_id"],
        )

        try:
            response = await analyzer.analyze(
                request_text=state["request_text"],
                context=context,
            )
        except LLMError as error:
            return {
                "status": AgentStatus.failed,
                "analysis": None,
                "llm_meta": None,
                "errors": (
                    AgentError(
                        code=error.code,
                        message=error.message,
                        retryable=error.retryable,
                        node=ANALYZE_TECHNICAL_REQUEST_NODE,
                    ),
                ),
            }
        except ApplicationError as error:
            return {
                "status": AgentStatus.failed,
                "analysis": None,
                "llm_meta": None,
                "errors": (
                    AgentError(
                        code=error.code,
                        message=error.message,
                        retryable=False,
                        node=ANALYZE_TECHNICAL_REQUEST_NODE,
                    ),
                ),
            }

        return {
            "status": AgentStatus.completed,
            "analysis": response.output,
            "llm_meta": response.meta,
        }

    return analyze_technical_request_node
