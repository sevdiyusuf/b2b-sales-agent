from dataclasses import dataclass
from typing import cast

from app.llm.base import BaseLLMProvider
from app.llm.context import LLMContext
from app.llm.exceptions import LLMError, LLMResponseValidationError
from app.llm.models import LLMRequest, LLMResponse, LLMResponseMeta, LLMUsage
from pydantic import BaseModel


@dataclass(frozen=True, slots=True)
class FakeLLMCall:
    request: LLMRequest
    output_model: type[BaseModel]
    context: LLMContext


class FakeLLMProvider(BaseLLMProvider):
    def __init__(
        self,
        output: BaseModel,
        error: LLMError | None = None,
        provider_name: str = "fake",
        model_name: str = "fake-model",
    ) -> None:
        self._output = output
        self._error = error
        self._provider_name = provider_name
        self._model_name = model_name
        self.calls: list[FakeLLMCall] = []

    @property
    def provider_name(self) -> str:
        return self._provider_name

    async def generate_structured[OutputT: BaseModel](
        self,
        *,
        request: LLMRequest,
        output_model: type[OutputT],
        context: LLMContext,
    ) -> LLMResponse[OutputT]:
        self.calls.append(FakeLLMCall(request=request, output_model=output_model, context=context))

        if self._error is not None:
            raise self._error

        if not isinstance(self._output, output_model):
            raise LLMResponseValidationError(
                f"Output type {type(self._output)} does not match expected {output_model}"
            )

        return LLMResponse(
            output=cast(OutputT, self._output),
            meta=LLMResponseMeta(
                request_id=context.request_id,
                provider=self.provider_name,
                model=self._model_name,
                duration_ms=0.0,
                usage=LLMUsage(input_tokens=0, output_tokens=0, total_tokens=0),
            ),
        )
