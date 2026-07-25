import time
from abc import ABC, abstractmethod

from pydantic import BaseModel

from app.llm.context import LLMContext
from app.llm.exceptions import LLMConfigurationError, LLMResponseValidationError
from app.llm.models import LLMRequest, LLMResponse, LLMResponseMeta, LLMUsage


class BaseLLMProvider(ABC):
    display_name: str = "LLM"

    def __init__(self, *, model: str) -> None:
        normalized_model = model.strip()
        if not normalized_model:
            raise LLMConfigurationError(f"{self.display_name} model cannot be empty.")

        self._model = normalized_model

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

    @staticmethod
    def _build_input_messages(request: LLMRequest) -> list[dict[str, str]]:
        return [
            {
                "role": message.role.value,
                "content": message.content,
            }
            for message in request.messages
        ]

    def _build_response[OutputT: BaseModel](
        self,
        *,
        output: OutputT,
        usage: LLMUsage,
        response: object,
        context: LLMContext,
        start_time: float,
    ) -> LLMResponse[OutputT]:
        response_model = getattr(response, "model", None)
        normalized_response_model = (
            response_model.strip() if isinstance(response_model, str) else ""
        )

        return LLMResponse[OutputT](
            output=output,
            meta=LLMResponseMeta(
                request_id=context.request_id,
                provider=self.provider_name,
                model=normalized_response_model or self._model,
                duration_ms=(time.perf_counter() - start_time) * 1000,
                usage=usage,
            ),
        )

    def _invalid_structured_output_error(self) -> LLMResponseValidationError:
        return LLMResponseValidationError(
            f"{self.display_name} did not return valid structured output."
        )

    def _missing_usage_error(self) -> LLMResponseValidationError:
        return LLMResponseValidationError(f"{self.display_name} did not return usage information.")
