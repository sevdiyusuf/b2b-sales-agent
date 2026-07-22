import pytest
from app.llm.messages import LLMMessage, LLMRole
from pydantic import ValidationError


class TestLLMRole:
    def test_role_values(self) -> None:
        assert LLMRole.system == "system"
        assert LLMRole.user == "user"
        assert LLMRole.assistant == "assistant"


class TestLLMMessage:
    def test_valid_message_accepted(self) -> None:
        msg = LLMMessage(role=LLMRole.user, content="Hello world")
        assert msg.role == LLMRole.user
        assert msg.content == "Hello world"

    def test_content_stripped(self) -> None:
        msg = LLMMessage(role=LLMRole.user, content="  Hello world  ")
        assert msg.content == "Hello world"

    def test_empty_content_rejected(self) -> None:
        with pytest.raises(ValidationError):
            LLMMessage(role=LLMRole.user, content="")

    def test_whitespace_only_content_rejected(self) -> None:
        with pytest.raises(ValidationError):
            LLMMessage(role=LLMRole.user, content="   \n  \t  ")

    def test_invalid_role_rejected(self) -> None:
        with pytest.raises(ValidationError):
            LLMMessage(role="invalid", content="Hello")

    def test_frozen_fields_cannot_be_modified(self) -> None:
        msg = LLMMessage(role=LLMRole.user, content="Hello")
        with pytest.raises(ValidationError):
            msg.content = "New content"
        with pytest.raises(ValidationError):
            msg.role = LLMRole.assistant
