import pytest
from app.core.exceptions import ResourceNotFoundError
from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.exceptions import DuplicateToolError, ToolNotFoundError
from app.tools.registry import ToolRegistry
from pydantic import BaseModel, Field


class ExampleInput(BaseModel):
    value: int = Field(gt=0)


class ExampleOutput(BaseModel):
    doubled: int


class SuccessfulTool(BaseTool[ExampleInput, ExampleOutput]):
    name = "successful_tool"
    description = "A successful tool"
    input_model = ExampleInput
    output_model = ExampleOutput

    async def run(
        self,
        validated_input: ExampleInput,
        context: ToolContext,
    ) -> ExampleOutput:
        return ExampleOutput(doubled=validated_input.value * 2)


class ApplicationErrorTool(BaseTool[ExampleInput, ExampleOutput]):
    name = "app_error_tool"
    description = "A tool that raises ApplicationError"
    input_model = ExampleInput
    output_model = ExampleOutput

    async def run(
        self,
        validated_input: ExampleInput,
        context: ToolContext,
    ) -> ExampleOutput:
        raise ResourceNotFoundError(
            message="Test resource not found",
            details={"resource_id": "123"},
        )


class UnexpectedErrorTool(BaseTool[ExampleInput, ExampleOutput]):
    name = "unexpected_error_tool"
    description = "A tool that raises unexpected error"
    input_model = ExampleInput
    output_model = ExampleOutput

    async def run(
        self,
        validated_input: ExampleInput,
        context: ToolContext,
    ) -> ExampleOutput:
        raise RuntimeError("Sensitive internal detail: db_password=12345")


class InvalidOutputTool(BaseTool[ExampleInput, ExampleOutput]):
    name = "invalid_output_tool"
    description = "A tool that returns invalid output"
    input_model = ExampleInput
    output_model = ExampleOutput

    async def run(
        self,
        validated_input: ExampleInput,
        context: ToolContext,
    ) -> dict[str, str]:
        return {"wrong_field": "value"}


class TestToolRegistry:
    def test_register_tool_successfully(self) -> None:
        registry = ToolRegistry()
        tool = SuccessfulTool()
        registry.register(tool)
        assert "successful_tool" in registry._tools

    def test_get_returns_same_instance(self) -> None:
        registry = ToolRegistry()
        tool = SuccessfulTool()
        registry.register(tool)
        retrieved = registry.get("successful_tool")
        assert retrieved is tool

    def test_list_tools_deterministic(self) -> None:
        registry = ToolRegistry()
        tool1 = SuccessfulTool()
        tool2 = ApplicationErrorTool()
        registry.register(tool2)
        registry.register(tool1)
        result = registry.list_tools()
        assert result == [
            ("app_error_tool", "A tool that raises ApplicationError"),
            ("successful_tool", "A successful tool"),
        ]

    def test_list_tools_result_cannot_modify_registry(self) -> None:
        registry = ToolRegistry()
        registry.register(SuccessfulTool())
        result = registry.list_tools()
        result.append(("new_tool", "desc"))
        assert len(registry.list_tools()) == 1

    def test_duplicate_tool_registration_raises_error(self) -> None:
        registry = ToolRegistry()
        registry.register(SuccessfulTool())
        with pytest.raises(DuplicateToolError):
            registry.register(SuccessfulTool())

    def test_get_unknown_tool_raises_error(self) -> None:
        registry = ToolRegistry()
        with pytest.raises(ToolNotFoundError):
            registry.get("unknown")

    @pytest.mark.asyncio
    async def test_execute_unknown_tool_returns_failure(self) -> None:
        registry = ToolRegistry()
        ctx = ToolContext(request_id="test-request")
        result = await registry.execute("unknown", {}, ctx)
        assert result.success is False
        assert result.tool == "unknown"
        assert result.error is not None
        assert result.error.code == "TOOL_NOT_FOUND"
        assert result.data is None
        assert result.meta.request_id == "test-request"

    @pytest.mark.asyncio
    async def test_execute_valid_input_returns_success(self) -> None:
        registry = ToolRegistry()
        registry.register(SuccessfulTool())
        ctx = ToolContext(request_id="test-request")
        result = await registry.execute(
            "successful_tool",
            {"value": 5},
            ctx,
        )
        assert result.success is True
        assert result.tool == "successful_tool"
        assert result.data is not None
        assert result.data.doubled == 10
        assert result.error is None
        assert result.meta.request_id == "test-request"
        assert result.meta.duration_ms >= 0.0

    @pytest.mark.asyncio
    async def test_execute_invalid_input_returns_validation_error(self) -> None:
        registry = ToolRegistry()
        registry.register(SuccessfulTool())
        ctx = ToolContext(request_id="test-request")
        result = await registry.execute(
            "successful_tool",
            {"value": -5},
            ctx,
        )
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "TOOL_INPUT_VALIDATION_ERROR"
        assert result.error.details is not None

    @pytest.mark.asyncio
    async def test_execute_application_error_preserves_code_message(self) -> None:
        registry = ToolRegistry()
        registry.register(ApplicationErrorTool())
        ctx = ToolContext(request_id="test-request")
        result = await registry.execute(
            "app_error_tool",
            {"value": 5},
            ctx,
        )
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "RESOURCE_NOT_FOUND"
        assert result.error.message == "Test resource not found"
        assert result.error.details == {"resource_id": "123"}

    @pytest.mark.asyncio
    async def test_execute_unexpected_error_returns_generic_error(self) -> None:
        registry = ToolRegistry()
        registry.register(UnexpectedErrorTool())
        ctx = ToolContext(request_id="test-request")
        result = await registry.execute(
            "unexpected_error_tool",
            {"value": 5},
            ctx,
        )
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "TOOL_EXECUTION_ERROR"
        assert "Sensitive" not in str(result.error.message)
        assert "db_password" not in str(result.error)

    @pytest.mark.asyncio
    async def test_execute_invalid_output_returns_error(self) -> None:
        registry = ToolRegistry()
        registry.register(InvalidOutputTool())
        ctx = ToolContext(request_id="test-request")
        result = await registry.execute(
            "invalid_output_tool",
            {"value": 5},
            ctx,
        )
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "TOOL_EXECUTION_ERROR"

    @pytest.mark.asyncio
    async def test_request_id_preserved_in_result(self) -> None:
        registry = ToolRegistry()
        registry.register(SuccessfulTool())
        request_id = "preserve-this-id"
        ctx = ToolContext(request_id=request_id)
        result = await registry.execute(
            "successful_tool",
            {"value": 5},
            ctx,
        )
        assert result.meta.request_id == request_id

    def test_registry_instances_independent(self) -> None:
        reg1 = ToolRegistry()
        reg2 = ToolRegistry()
        reg1.register(SuccessfulTool())
        with pytest.raises(ToolNotFoundError):
            reg2.get("successful_tool")
