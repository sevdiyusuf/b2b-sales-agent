from dataclasses import FrozenInstanceError
from types import MappingProxyType
from uuid import uuid4

import pytest
from app.llm.context import LLMContext


class TestLLMContext:
    def test_request_id_preserved(self) -> None:
        request_id = "test-request-id"
        ctx = LLMContext(request_id=request_id)
        assert ctx.request_id == request_id

    def test_actor_id_preserved(self) -> None:
        actor_id = uuid4()
        ctx = LLMContext(request_id="test", actor_id=actor_id)
        assert ctx.actor_id == actor_id

    def test_default_metadata_independent(self) -> None:
        ctx1 = LLMContext(request_id="test1")
        ctx2 = LLMContext(request_id="test2")
        assert isinstance(ctx1.metadata, MappingProxyType)
        assert isinstance(ctx2.metadata, MappingProxyType)
        assert ctx1.metadata is not ctx2.metadata

    def test_external_metadata_not_affected_by_changes(self) -> None:
        external_metadata = {"key": "value"}
        ctx = LLMContext(request_id="test", metadata=external_metadata)
        external_metadata["key"] = "modified"
        assert ctx.metadata["key"] == "value"

    def test_metadata_cannot_be_modified_directly(self) -> None:
        ctx = LLMContext(request_id="test", metadata={"key": "value"})
        with pytest.raises(TypeError):
            ctx.metadata["key"] = "new-value"

    def test_frozen_fields_cannot_be_reassigned(self) -> None:
        ctx = LLMContext(request_id="test")
        with pytest.raises(FrozenInstanceError):
            ctx.request_id = "new-id"
        with pytest.raises(FrozenInstanceError):
            ctx.actor_id = uuid4()
        with pytest.raises(FrozenInstanceError):
            ctx.metadata = {"new": "value"}
