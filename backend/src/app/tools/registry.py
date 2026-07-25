import logging
import time
from typing import Any

from pydantic import ValidationError

from app.core.exceptions import ApplicationError
from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.exceptions import DuplicateToolError, ToolNotFoundError
from app.tools.result import ToolError, ToolResult, ToolResultMeta

logger = logging.getLogger(__name__)


def _elapsed_ms(start_time: float) -> float:
    return (time.perf_counter() - start_time) * 1000


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool[Any, Any]] = {}

    def register(self, tool: BaseTool[Any, Any]) -> None:
        if tool.name in self._tools:
            raise DuplicateToolError()
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool[Any, Any]:
        tool = self._tools.get(name)
        if not tool:
            raise ToolNotFoundError()
        return tool

    def list_tools(self) -> list[tuple[str, str]]:
        return sorted((tool.name, tool.description) for tool in self._tools.values())

    async def execute(
        self,
        name: str,
        input_data: dict[str, Any],
        context: ToolContext,
    ) -> ToolResult[Any]:
        start_time = time.perf_counter()

        try:
            tool = self.get(name)
        except ToolNotFoundError as e:
            return self._failure_result(
                name=name,
                context=context,
                start_time=start_time,
                log_message="Tool execution failed",
                error=ToolError(code=e.code, message=e.message),
            )

        try:
            validated_input = tool.input_model(**input_data)
        except ValidationError as e:
            return self._failure_result(
                name=name,
                context=context,
                start_time=start_time,
                log_message="Tool input validation failed",
                error=ToolError(
                    code="TOOL_INPUT_VALIDATION_ERROR",
                    message="Invalid tool input",
                    details=e.errors(),
                ),
            )

        try:
            output = await tool.run(validated_input, context)
            validated_output = tool.output_model.model_validate(output)
        except ApplicationError as e:
            return self._failure_result(
                name=name,
                context=context,
                start_time=start_time,
                log_message="Tool execution failed with application error",
                error=ToolError(
                    code=e.code,
                    message=e.message,
                    details=e.details,
                ),
            )
        except Exception:
            return self._failure_result(
                name=name,
                context=context,
                start_time=start_time,
                log_message="Tool execution failed with unexpected error",
                error=ToolError(
                    code="TOOL_EXECUTION_ERROR",
                    message="An unexpected error occurred during tool execution",
                ),
                log_level=logging.ERROR,
            )

        duration_ms = _elapsed_ms(start_time)
        logger.info(
            "Tool executed successfully",
            extra=self._log_extra(
                name=name,
                context=context,
                duration_ms=duration_ms,
                success=True,
            ),
        )
        return ToolResult(
            success=True,
            tool=name,
            data=validated_output,
            meta=ToolResultMeta(
                request_id=context.request_id,
                duration_ms=duration_ms,
            ),
        )

    def _failure_result(
        self,
        *,
        name: str,
        context: ToolContext,
        start_time: float,
        log_message: str,
        error: ToolError,
        log_level: int = logging.WARNING,
    ) -> ToolResult[Any]:
        duration_ms = _elapsed_ms(start_time)
        logger.log(
            log_level,
            log_message,
            extra=self._log_extra(
                name=name,
                context=context,
                duration_ms=duration_ms,
                success=False,
            ),
        )
        return ToolResult(
            success=False,
            tool=name,
            error=error,
            meta=ToolResultMeta(
                request_id=context.request_id,
                duration_ms=duration_ms,
            ),
        )

    def _log_extra(
        self,
        *,
        name: str,
        context: ToolContext,
        duration_ms: float,
        success: bool,
    ) -> dict[str, Any]:
        return {
            "tool": name,
            "request_id": context.request_id,
            "success": success,
            "duration_ms": duration_ms,
        }
