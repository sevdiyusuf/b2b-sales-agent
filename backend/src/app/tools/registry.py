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
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.warning(
                "Tool execution failed",
                extra={
                    "tool": name,
                    "request_id": context.request_id,
                    "success": False,
                    "duration_ms": duration_ms,
                    "error_code": e.code,
                    "error_message": e.message,
                },
            )
            return ToolResult(
                success=False,
                tool=name,
                error=ToolError(code=e.code, message=e.message),
                meta=ToolResultMeta(
                    request_id=context.request_id,
                    duration_ms=duration_ms,
                ),
            )

        try:
            validated_input = tool.input_model(**input_data)
        except ValidationError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.warning(
                "Tool input validation failed",
                extra={
                    "tool": name,
                    "request_id": context.request_id,
                    "success": False,
                    "duration_ms": duration_ms,
                    "error_code": "TOOL_INPUT_VALIDATION_ERROR",
                    "validation_errors": e.errors(),
                },
            )
            return ToolResult(
                success=False,
                tool=name,
                error=ToolError(
                    code="TOOL_INPUT_VALIDATION_ERROR",
                    message="Invalid tool input",
                    details=e.errors(),
                ),
                meta=ToolResultMeta(
                    request_id=context.request_id,
                    duration_ms=duration_ms,
                ),
            )

        try:
            output = await tool.run(validated_input, context)
            validated_output = tool.output_model.model_validate(output)
        except ApplicationError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.warning(
                "Tool execution failed with application error",
                extra={
                    "tool": name,
                    "request_id": context.request_id,
                    "success": False,
                    "duration_ms": duration_ms,
                    "error_code": e.code,
                    "error_message": e.message,
                },
            )
            return ToolResult(
                success=False,
                tool=name,
                error=ToolError(
                    code=e.code,
                    message=e.message,
                    details=e.details,
                ),
                meta=ToolResultMeta(
                    request_id=context.request_id,
                    duration_ms=duration_ms,
                ),
            )
        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.exception(
                "Tool execution failed with unexpected error",
                extra={
                    "tool": name,
                    "request_id": context.request_id,
                    "success": False,
                    "duration_ms": duration_ms,
                    "exception_type": type(e).__name__,
                },
            )
            return ToolResult(
                success=False,
                tool=name,
                error=ToolError(
                    code="TOOL_EXECUTION_ERROR",
                    message="An unexpected error occurred during tool execution",
                ),
                meta=ToolResultMeta(
                    request_id=context.request_id,
                    duration_ms=duration_ms,
                ),
            )

        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.info(
            "Tool executed successfully",
            extra={
                "tool": name,
                "request_id": context.request_id,
                "success": True,
                "duration_ms": duration_ms,
            },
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
