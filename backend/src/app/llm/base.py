from abc import ABC, abstractmethod

from pydantic import BaseModel

from app.llm.context import LLMContext
from app.llm.models import LLMRequest, LLMResponse


class BaseLLMProvider(ABC):
    @property
    @abstractmethod
    def provider_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    async def generate_structured[OutputT: BaseModel](
        self,
        *,
        request: LLMRequest,
        output_model: type[OutputT],
        context: LLMContext,
    ) -> LLMResponse[OutputT]:
        raise NotImplementedError()
