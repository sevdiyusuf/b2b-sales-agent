import json

import pytest
from app.application.models.technical_request import (
    TechnicalRequestAnalysis,
    TechnicalRequirement,
    TechnicalSpecification,
)
from app.application.services.technical_request_analyzer import (
    MAX_TECHNICAL_REQUEST_LENGTH,
    TechnicalRequestAnalyzer,
)
from app.core.exceptions import BusinessRuleError
from app.llm.context import LLMContext
from app.llm.exceptions import LLMRateLimitError

from tests.unit.llm._fake_provider import FakeLLMProvider


def valid_analysis_output() -> TechnicalRequestAnalysis:
    return TechnicalRequestAnalysis(
        summary="Customer needs one PLC and one power supply.",
        requirements=(
            TechnicalRequirement(
                product_type="PLC",
                quantity=1.0,
                unit="piece",
                preferred_manufacturer="Siemens",
                model_number="S7-1200",
                specifications=(
                    TechnicalSpecification(name="Voltage", value="24", unit="V"),
                    TechnicalSpecification(name="Protection", value="IP65", unit=None),
                ),
                notes=("Mount inside panel",),
                confidence=0.95,
            ),
        ),
        general_constraints=("CE compliant",),
        clarifying_questions=("What delivery date is required?",),
    )


class TestTechnicalRequestAnalyzer:
    @pytest.mark.asyncio
    async def test_successful_analysis_preserves_provider_response_and_call_contract(self) -> None:
        output = valid_analysis_output()
        provider = FakeLLMProvider(
            output=output,
            provider_name="fake-provider",
            model_name="fake-model",
        )
        analyzer = TechnicalRequestAnalyzer(provider)
        context = LLMContext(request_id="req-123")

        response = await analyzer.analyze(
            request_text="  Need 1 PLC with 24V input.  ",
            context=context,
        )

        assert len(provider.calls) == 1
        assert response.output == output
        assert response.meta.request_id == "req-123"
        assert response.meta.provider == "fake-provider"
        assert response.meta.model == "fake-model"
        assert response.meta.duration_ms == 0.0
        assert response.meta.usage.input_tokens == 0
        assert response.meta.usage.output_tokens == 0
        assert response.meta.usage.total_tokens == 0

        recorded_call = provider.calls[0]
        assert recorded_call.output_model is TechnicalRequestAnalysis
        assert recorded_call.context is context
        assert len(recorded_call.request.messages) == 2
        assert recorded_call.request.messages[0].role.value == "system"
        assert recorded_call.request.messages[1].role.value == "user"

        payload = json.loads(recorded_call.request.messages[1].content.splitlines()[-1])
        assert payload == {"request_text": "Need 1 PLC with 24V input."}

    @pytest.mark.asyncio
    async def test_empty_string_raises_business_rule_error_without_provider_call(self) -> None:
        provider = FakeLLMProvider(output=valid_analysis_output())
        analyzer = TechnicalRequestAnalyzer(provider)

        with pytest.raises(BusinessRuleError) as exc_info:
            await analyzer.analyze(request_text="", context=LLMContext(request_id="req-1"))

        assert exc_info.value.code == "BUSINESS_RULE_VIOLATION"
        assert provider.calls == []

    @pytest.mark.asyncio
    async def test_whitespace_only_string_raises_business_rule_error_without_provider_call(
        self,
    ) -> None:
        provider = FakeLLMProvider(output=valid_analysis_output())
        analyzer = TechnicalRequestAnalyzer(provider)

        with pytest.raises(BusinessRuleError) as exc_info:
            await analyzer.analyze(request_text="   \n\t  ", context=LLMContext(request_id="req-1"))

        assert exc_info.value.code == "BUSINESS_RULE_VIOLATION"
        assert provider.calls == []

    @pytest.mark.asyncio
    async def test_max_length_input_accepted_and_provider_called(self) -> None:
        provider = FakeLLMProvider(output=valid_analysis_output())
        analyzer = TechnicalRequestAnalyzer(provider)
        exact_length_request = "a" * MAX_TECHNICAL_REQUEST_LENGTH

        await analyzer.analyze(
            request_text=exact_length_request,
            context=LLMContext(request_id="req-1"),
        )

        assert len(provider.calls) == 1
        payload = json.loads(provider.calls[0].request.messages[1].content.splitlines()[-1])
        assert payload == {"request_text": exact_length_request}

    @pytest.mark.asyncio
    async def test_over_max_length_raises_business_rule_error_without_provider_call(self) -> None:
        provider = FakeLLMProvider(output=valid_analysis_output())
        analyzer = TechnicalRequestAnalyzer(provider)
        too_long_request = "a" * (MAX_TECHNICAL_REQUEST_LENGTH + 1)

        with pytest.raises(BusinessRuleError) as exc_info:
            await analyzer.analyze(
                request_text=too_long_request,
                context=LLMContext(request_id="req-1"),
            )

        assert exc_info.value.code == "BUSINESS_RULE_VIOLATION"
        assert provider.calls == []

    @pytest.mark.asyncio
    async def test_provider_llm_error_is_propagated_unchanged(self) -> None:
        error = LLMRateLimitError("rate limited")
        provider = FakeLLMProvider(output=valid_analysis_output(), error=error)
        analyzer = TechnicalRequestAnalyzer(provider)

        with pytest.raises(LLMRateLimitError) as exc_info:
            await analyzer.analyze(
                request_text="Need 1 PLC",
                context=LLMContext(request_id="req-1"),
            )

        assert exc_info.value is error
        assert not isinstance(exc_info.value, BusinessRuleError)
        assert len(provider.calls) == 1
