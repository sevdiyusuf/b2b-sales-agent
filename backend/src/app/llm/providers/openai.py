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
    LLMError,
    LLMProviderError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from app.llm.models import LLMRequest, LLMResponse, LLMUsage


class OpenAILLMProvider(BaseLLMProvider):
    display_name = "OpenAI"

    def __init__(self, *, client: AsyncOpenAI, model: str) -> None:
        super().__init__(model=model)
        self._client = client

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
        input_messages = self._build_input_messages(request)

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
            raise self._invalid_structured_output_error() from exc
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
                raise self._invalid_structured_output_error()

            return self._build_response(
                output=output,
                usage=self._extract_usage(response),
                response=response,
                context=context,
                start_time=start_time,
            )
        except LLMError:
            raise
        except ValidationError as exc:
            raise self._invalid_structured_output_error() from exc

    def _extract_usage(self, response: Any) -> LLMUsage:
        usage = getattr(response, "usage", None)
        if usage is None:
            raise self._missing_usage_error()

        input_tokens = getattr(usage, "input_tokens", None)
        output_tokens = getattr(usage, "output_tokens", None)
        total_tokens = getattr(usage, "total_tokens", None)

        if input_tokens is None or output_tokens is None or total_tokens is None:
            raise self._missing_usage_error()

        return LLMUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
        )
