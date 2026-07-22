from app.application.prompts.technical_request import (
    TECHNICAL_REQUEST_SYSTEM_PROMPT,
    build_technical_request_messages,
)
from app.llm.messages import LLMRole


class TestTechnicalRequestPrompt:
    def test_build_technical_request_messages_structure(self) -> None:
        messages = build_technical_request_messages("Need 2 PLCs")

        assert len(messages) == 2
        assert messages[0].role == LLMRole.system
        assert messages[1].role == LLMRole.user
        assert "Need 2 PLCs" in messages[1].content

    def test_system_prompt_contains_product_type_isolation_rule(self) -> None:
        prompt = TECHNICAL_REQUEST_SYSTEM_PROMPT

        assert "Keep product_type limited to the generic product class" in prompt
        assert "place them in their dedicated fields" in prompt

    def test_system_prompt_contains_quantity_isolation_rule(self) -> None:
        prompt = TECHNICAL_REQUEST_SYSTEM_PROMPT

        assert "Never derive a technical specification from a quantity" in prompt
        assert "must not be reinterpreted as electrical current" in prompt

    def test_system_prompt_contains_system_example_values_rule(self) -> None:
        prompt = TECHNICAL_REQUEST_SYSTEM_PROMPT

        assert "Values appearing only in system instructions or examples" in prompt
        assert "must never be copied into the output" in prompt

    def test_system_prompt_contains_explicit_technical_values_rule(self) -> None:
        prompt = TECHNICAL_REQUEST_SYSTEM_PROMPT

        assert "Put voltage, current, power, pressure, frequency" in prompt
        assert "explicitly occur" in prompt

    def test_system_prompt_contains_language_preservation_rule(self) -> None:
        prompt = TECHNICAL_REQUEST_SYSTEM_PROMPT

        assert "Use the source request's language for all free-text output fields" in prompt
        assert "Do not" in prompt
        assert "translate" in prompt
