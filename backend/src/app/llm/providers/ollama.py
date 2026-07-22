import time

from httpx import TimeoutException
from ollama import AsyncClient, RequestError, ResponseError
from pydantic import BaseModel, ValidationError

from app.llm.base import BaseLLMProvider
from app.llm.context import LLMContext
from app.llm.exceptions import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMProviderError,
    LLMRateLimitError,
    LLMResponseValidationError,
    LLMTimeoutError,
)
from app.llm.models import LLMRequest, LLMResponse, LLMResponseMeta, LLMUsage


class OllamaLLMProvider(BaseLLMProvider):
    def __init__(
        self,
        *,
        client: AsyncClient,
        model: str,
    ) -> None:
        normalized_model = model.strip()
        if not normalized_model:
            raise LLMConfigurationError("Ollama model cannot be empty.")

        self._client = client
        self._model = normalized_model

    @property
    def provider_name(self) -> str:
        return "ollama"

    async def generate_structured[OutputT: BaseModel](
        self,
        *,
        request: LLMRequest,
        output_model: type[OutputT],
        context: LLMContext,
    ) -> LLMResponse[OutputT]:
        start_time = time.perf_counter()
        input_messages = [
            {
                "role": message.role.value,
                "content": message.content,
            }
            for message in request.messages
        ]

        response = await self._chat(
            input_messages=input_messages,
            output_model=output_model,
        )

        try:
            message = getattr(response, "message", None)
            content = getattr(message, "content", None)
            if content is None or not isinstance(content, str) or not content.strip():
                raise LLMResponseValidationError("Ollama did not return valid structured output.")

            output = output_model.model_validate_json(content)
            if not isinstance(output, output_model):
                raise LLMResponseValidationError("Ollama did not return valid structured output.")

            usage = self._extract_usage(response)
            duration_ms = (time.perf_counter() - start_time) * 1000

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
                    duration_ms=duration_ms,
                    usage=usage,
                ),
            )
        except LLMError:
            raise
        except ValidationError as exc:
            raise LLMResponseValidationError(
                "Ollama did not return valid structured output."
            ) from exc

    async def _chat[OutputT: BaseModel](
        self,
        *,
        input_messages: list[dict[str, str]],
        output_model: type[OutputT],
    ) -> object:
        try:
            return await self._client.chat(
                model=self._model,
                messages=input_messages,
                stream=False,
                format=output_model.model_json_schema(),
                options={
                    "temperature": 0,
                },
            )
        except LLMError:
            raise
        except TimeoutException as exc:
            raise LLMTimeoutError("Ollama request timed out.") from exc
        except ConnectionError as exc:
            raise LLMProviderError(
                "Ollama connection failed.",
                retryable=True,
            ) from exc
        except ResponseError as exc:
            raise self._map_response_error(exc) from exc
        except RequestError as exc:
            raise LLMProviderError(
                "Ollama provider request failed.",
                retryable=False,
            ) from exc
        except ValidationError as exc:
            raise LLMResponseValidationError(
                "Ollama did not return valid structured output."
            ) from exc

    def _extract_usage(self, response: object) -> LLMUsage:
        input_tokens = getattr(response, "prompt_eval_count", None)
        output_tokens = getattr(response, "eval_count", None)

        if not self._is_valid_token_count(input_tokens) or not self._is_valid_token_count(
            output_tokens
        ):
            raise LLMResponseValidationError("Ollama did not return usage information.")

        try:
            return LLMUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
            )
        except ValidationError as exc:
            raise LLMResponseValidationError("Ollama did not return usage information.") from exc

    def _map_response_error(self, error: ResponseError) -> LLMError:
        status_code = getattr(error, "status_code", None)
        normalized_status_code = (
            status_code
            if isinstance(status_code, int) and not isinstance(status_code, bool)
            else None
        )

        if normalized_status_code in {401, 403}:
            return LLMAuthenticationError("Ollama authentication failed.")
        if normalized_status_code == 408:
            return LLMTimeoutError("Ollama request timed out.")
        if normalized_status_code == 429:
            return LLMRateLimitError("Ollama rate limit exceeded.")

        retryable = normalized_status_code == 409 or (
            normalized_status_code is not None and normalized_status_code >= 500
        )
        return LLMProviderError(
            "Ollama provider request failed.",
            retryable=retryable,
        )

    def _is_valid_token_count(self, value: object) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0
