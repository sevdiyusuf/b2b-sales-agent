from dataclasses import FrozenInstanceError
from types import MappingProxyType
from uuid import uuid4

import pytest
from app.tools.context import ToolContext
from app.tools.result import ToolError, ToolResult, ToolResultMeta
from pydantic import ValidationError


class TestToolContext:
    def test_request_id_preserved(self) -> None:
        request_id = "test-request-id"
        ctx = ToolContext(request_id=request_id)
        assert ctx.request_id == request_id

    def test_actor_id_preserved(self) -> None:
        actor_id = uuid4()
        ctx = ToolContext(request_id="test", actor_id=actor_id)
        assert ctx.actor_id == actor_id

    def test_default_metadata_independent(self) -> None:
        ctx1 = ToolContext(request_id="test1")
        ctx2 = ToolContext(request_id="test2")
        assert isinstance(ctx1.metadata, MappingProxyType)
        assert isinstance(ctx2.metadata, MappingProxyType)
        assert ctx1.metadata is not ctx2.metadata

    def test_external_metadata_not_affected_by_changes(self) -> None:
        external_metadata = {"key": "value"}
        ctx = ToolContext(request_id="test", metadata=external_metadata)
        external_metadata["key"] = "modified"
        assert ctx.metadata["key"] == "value"

    def test_metadata_cannot_be_modified_directly(self) -> None:
        ctx = ToolContext(request_id="test", metadata={"key": "value"})
        with pytest.raises(TypeError):
            ctx.metadata["key"] = "new-value"

    def test_frozen_fields_cannot_be_reassigned(self) -> None:
        ctx = ToolContext(request_id="test")
        with pytest.raises(FrozenInstanceError):
            ctx.request_id = "new-id"
        with pytest.raises(FrozenInstanceError):
            ctx.actor_id = uuid4()
        with pytest.raises(FrozenInstanceError):
            ctx.metadata = {"new": "value"}


class TestToolResult:
    def test_success_result_accepted(self) -> None:
        result = ToolResult(
            success=True,
            tool="test_tool",
            data={"key": "value"},
            meta=ToolResultMeta(request_id="test", duration_ms=100.0),
        )
        assert result.success is True
        assert result.data == {"key": "value"}
        assert result.error is None

    def test_failure_result_accepted(self) -> None:
        result = ToolResult(
            success=False,
            tool="test_tool",
            error=ToolError(code="ERROR", message="message"),
            meta=ToolResultMeta(request_id="test", duration_ms=100.0),
        )
        assert result.success is False
        assert result.error is not None
        assert result.data is None

    def test_success_with_error_fails_validation(self) -> None:
        with pytest.raises(ValidationError):
            ToolResult(
                success=True,
                tool="test_tool",
                data={"key": "value"},
                error=ToolError(code="ERROR", message="message"),
                meta=ToolResultMeta(request_id="test", duration_ms=100.0),
            )

    def test_failure_with_data_fails_validation(self) -> None:
        with pytest.raises(ValidationError):
            ToolResult(
                success=False,
                tool="test_tool",
                data={"key": "value"},
                error=ToolError(code="ERROR", message="message"),
                meta=ToolResultMeta(request_id="test", duration_ms=100.0),
            )

    def test_success_without_data_fails_validation(self) -> None:
        with pytest.raises(ValidationError):
            ToolResult(
                success=True,
                tool="test_tool",
                meta=ToolResultMeta(request_id="test", duration_ms=100.0),
            )

    def test_failure_without_error_fails_validation(self) -> None:
        with pytest.raises(ValidationError):
            ToolResult(
                success=False,
                tool="test_tool",
                meta=ToolResultMeta(request_id="test", duration_ms=100.0),
            )

    def test_meta_fields_preserved(self) -> None:
        request_id = "test-request-id"
        duration = 123.45
        meta = ToolResultMeta(request_id=request_id, duration_ms=duration)
        result = ToolResult(
            success=True,
            tool="test",
            data={},
            meta=meta,
        )
        assert result.meta.request_id == request_id
        assert result.meta.duration_ms == duration
