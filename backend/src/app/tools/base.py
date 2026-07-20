from abc import ABC, abstractmethod

from pydantic import BaseModel

from app.tools.context import ToolContext


class BaseTool[InputT: BaseModel, OutputT: BaseModel](ABC):
    name: str
    description: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]

    @abstractmethod
    async def run(
        self,
        validated_input: InputT,
        context: ToolContext,
    ) -> OutputT:
        raise NotImplementedError()
