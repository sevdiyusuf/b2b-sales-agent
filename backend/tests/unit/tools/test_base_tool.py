import pytest
from app.tools.base import BaseTool
from app.tools.context import ToolContext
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


class TestBaseTool:
    def test_base_tool_cannot_be_instantiated(self) -> None:
        with pytest.raises(TypeError):
            BaseTool()

    def test_concrete_tool_can_be_instantiated(self) -> None:
        tool = SuccessfulTool()
        assert tool is not None

    def test_tool_contract_fields_accessible(self) -> None:
        tool = SuccessfulTool()
        assert tool.name == "successful_tool"
        assert tool.description == "A successful tool"
        assert tool.input_model is ExampleInput
        assert tool.output_model is ExampleOutput

    @pytest.mark.asyncio
    async def test_run_returns_typed_output(self) -> None:
        tool = SuccessfulTool()
        ctx = ToolContext(request_id="test")
        result = await tool.run(ExampleInput(value=5), ctx)
        assert isinstance(result, ExampleOutput)
        assert result.doubled == 10
