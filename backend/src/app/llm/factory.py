from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from openai import AsyncOpenAI

from app.core.config import Settings
from app.llm.base import BaseLLMProvider
from app.llm.exceptions import LLMConfigurationError
from app.llm.providers import OpenAILLMProvider


@asynccontextmanager
async def create_llm_provider(settings: Settings) -> AsyncIterator[BaseLLMProvider]:
    provider_name = settings.llm_provider
    if provider_name != "openai":
        raise LLMConfigurationError("Unsupported LLM provider.")

    api_key = settings.openai_api_key
    api_key_value = api_key.get_secret_value() if api_key is not None else None
    if api_key_value is None or not api_key_value.strip():
        raise LLMConfigurationError("OpenAI API key is not configured.")

    client = AsyncOpenAI(
        api_key=api_key_value,
        timeout=settings.openai_timeout_seconds,
        max_retries=0,
    )

    try:
        yield OpenAILLMProvider(
            client=client,
            model=settings.openai_model,
        )
    finally:
        await client.close()
