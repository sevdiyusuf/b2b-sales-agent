import time
from typing import Any

from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    RateLimitError,
)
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


class OpenAILLMProvider(BaseLLMProvider):
    def __init__(self, *, client: AsyncOpenAI, model: str) -> None:
        normalized_model = model.strip()
        if not normalized_model:
            raise LLMConfigurationError("OpenAI model cannot be empty.")

        self._client = client
        self._model = normalized_model

    @property
    def provider_name(self) -> str:
        return "openai"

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

        try:
            response = await self._client.responses.parse(
                model=self._model,
                input=input_messages,
                text_format=output_model,
            )
        except AuthenticationError as exc:
            raise LLMAuthenticationError("OpenAI authentication failed.") from exc
        except RateLimitError as exc:
            raise LLMRateLimitError("OpenAI rate limit exceeded.") from exc
        except APITimeoutError as exc:
            raise LLMTimeoutError("OpenAI request timed out.") from exc
        except APIConnectionError as exc:
            raise LLMProviderError(
                "OpenAI connection failed.",
                retryable=True,
            ) from exc
        except APIStatusError as exc:
            status_code = getattr(exc, "status_code", None)
            retryable = isinstance(status_code, int) and (
                status_code in {408, 409, 429} or status_code >= 500
            )
            raise LLMProviderError(
                "OpenAI provider request failed.",
                retryable=retryable,
            ) from exc
        except ValidationError as exc:
            raise LLMResponseValidationError(
                "OpenAI did not return valid structured output."
            ) from exc
        except APIError as exc:
            raise LLMProviderError(
                "OpenAI provider request failed.",
                retryable=False,
            ) from exc
        except LLMError:
            raise

        try:
            output = getattr(response, "output_parsed", None)
            if output is None or not isinstance(output, output_model):
                raise LLMResponseValidationError("OpenAI did not return valid structured output.")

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
                "OpenAI did not return valid structured output."
            ) from exc

    def _extract_usage(self, response: Any) -> LLMUsage:
        usage = getattr(response, "usage", None)
        if usage is None:
            raise LLMResponseValidationError("OpenAI did not return usage information.")

        input_tokens = getattr(usage, "input_tokens", None)
        output_tokens = getattr(usage, "output_tokens", None)
        total_tokens = getattr(usage, "total_tokens", None)

        if input_tokens is None or output_tokens is None or total_tokens is None:
            raise LLMResponseValidationError("OpenAI did not return usage information.")

        return LLMUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
        )
