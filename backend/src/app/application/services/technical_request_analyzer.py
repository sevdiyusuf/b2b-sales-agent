from app.application.models.technical_request import TechnicalRequestAnalysis
from app.application.prompts.technical_request import build_technical_request_messages
from app.core.exceptions import BusinessRuleError
from app.llm.base import BaseLLMProvider
from app.llm.context import LLMContext
from app.llm.models import LLMRequest, LLMResponse

MAX_TECHNICAL_REQUEST_LENGTH = 20_000


class TechnicalRequestAnalyzer:
    def __init__(self, provider: BaseLLMProvider) -> None:
        self.provider = provider

    async def analyze(
        self,
        *,
        request_text: str,
        context: LLMContext,
    ) -> LLMResponse[TechnicalRequestAnalysis]:
        normalized_request = request_text.strip()
        if not normalized_request:
            raise BusinessRuleError("Technical request cannot be empty.")
        if len(normalized_request) > MAX_TECHNICAL_REQUEST_LENGTH:
            raise BusinessRuleError(
                f"Technical request cannot exceed {MAX_TECHNICAL_REQUEST_LENGTH} characters."
            )
        messages = build_technical_request_messages(normalized_request)
        llm_request = LLMRequest(messages=messages)
        return await self.provider.generate_structured(
            request=llm_request,
            output_model=TechnicalRequestAnalysis,
            context=context,
        )
