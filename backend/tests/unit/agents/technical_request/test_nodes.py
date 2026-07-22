import inspect
from typing import Annotated, cast, get_args, get_origin, get_type_hints
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from app.agents import (
    ANALYZE_TECHNICAL_REQUEST_NODE as TOP_ANALYZE_TECHNICAL_REQUEST_NODE,
)
from app.agents import (
    BEGIN_ANALYSIS_NODE as TOP_BEGIN_ANALYSIS_NODE,
)
from app.agents import (
    TechnicalRequestAgentUpdate as TopTechnicalRequestAgentUpdate,
)
from app.agents import (
    begin_analysis_node as top_begin_analysis_node,
)
from app.agents import (
    create_analyze_technical_request_node as top_create_analyze_technical_request_node,
)
from app.agents.technical_request import (
    ANALYZE_TECHNICAL_REQUEST_NODE,
    BEGIN_ANALYSIS_NODE,
    AgentError,
    AgentStatus,
    TechnicalRequestAgentState,
    TechnicalRequestAgentUpdate,
    append_agent_errors,
    begin_analysis_node,
    create_analyze_technical_request_node,
    create_initial_technical_request_state,
)
from app.application.models.technical_request import TechnicalRequestAnalysis
from app.application.services.technical_request_analyzer import TechnicalRequestAnalyzer
from app.core.exceptions import BusinessRuleError, ExternalServiceError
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
from app.llm.models import LLMResponse, LLMResponseMeta, LLMUsage


def create_analysis(summary: str = "Valid technical request summary.") -> TechnicalRequestAnalysis:
    return TechnicalRequestAnalysis(
        summary=summary,
        requirements=(),
        general_constraints=(),
        clarifying_questions=(),
    )


def create_meta(request_id: str = "req-1", provider: str = "fake-provider") -> LLMResponseMeta:
    return LLMResponseMeta(
        request_id=request_id,
        provider=provider,
        model="fake-model",
        duration_ms=12.5,
        usage=LLMUsage(input_tokens=10, output_tokens=5, total_tokens=15),
    )


def create_response(
    *,
    request_id: str = "req-1",
    output: TechnicalRequestAnalysis | None = None,
    meta: LLMResponseMeta | None = None,
) -> LLMResponse[TechnicalRequestAnalysis]:
    resolved_output = output or create_analysis()
    resolved_meta = meta or create_meta(request_id=request_id)
    return LLMResponse(output=resolved_output, meta=resolved_meta)


def create_state(
    *,
    request_id: str = "req-1",
    actor_id: UUID | None = None,
    request_text: str = "Need one PLC",
    status: AgentStatus = AgentStatus.pending,
    analysis: TechnicalRequestAnalysis | None = None,
    llm_meta: LLMResponseMeta | None = None,
    errors: tuple[AgentError, ...] = (),
) -> TechnicalRequestAgentState:
    context = LLMContext(request_id=request_id, actor_id=actor_id)
    state = create_initial_technical_request_state(
        request_text=request_text,
        context=context,
    )
    state["status"] = status
    state["analysis"] = analysis
    state["llm_meta"] = llm_meta
    state["errors"] = errors
    return state


def create_error(
    *,
    code: str = "E_TEST",
    message: str = "Test error",
    retryable: bool = False,
    node: str = "test_node",
) -> AgentError:
    return AgentError(code=code, message=message, retryable=retryable, node=node)


def create_analyzer_mock() -> MagicMock:
    analyzer = MagicMock(spec=TechnicalRequestAnalyzer)
    analyzer.analyze = AsyncMock()
    return analyzer


class TestTechnicalRequestAgentUpdateSchema:
    def test_update_typed_dict_allows_only_optional_workflow_output_fields(self) -> None:
        update_hints = get_type_hints(TechnicalRequestAgentUpdate, include_extras=True)
        state_hints = get_type_hints(TechnicalRequestAgentState, include_extras=True)

        assert TechnicalRequestAgentUpdate.__total__ is False
        assert TechnicalRequestAgentUpdate.__required_keys__ == frozenset()
        assert TechnicalRequestAgentUpdate.__optional_keys__ == frozenset(
            {"status", "analysis", "llm_meta", "errors"}
        )
        assert set(update_hints.keys()) == {"status", "analysis", "llm_meta", "errors"}
        assert "request_id" not in update_hints
        assert "actor_id" not in update_hints
        assert "request_text" not in update_hints

        errors_hint = update_hints["errors"]
        assert get_origin(errors_hint) is tuple
        assert get_args(errors_hint) == (AgentError, Ellipsis)

        full_state_errors_hint = state_hints["errors"]
        assert get_origin(full_state_errors_hint) is Annotated
        full_state_errors_args = get_args(full_state_errors_hint)
        assert full_state_errors_args[1] is append_agent_errors


class TestNodeNameConstants:
    def test_node_name_literals_match_contract(self) -> None:
        assert BEGIN_ANALYSIS_NODE == "begin_analysis"
        assert ANALYZE_TECHNICAL_REQUEST_NODE == "analyze_technical_request"


class TestBeginAnalysisNode:
    @pytest.mark.parametrize("actor_id", [uuid4(), None])
    def test_returns_exact_analyzing_update_without_mutating_state(
        self,
        actor_id: UUID | None,
    ) -> None:
        state = create_state(actor_id=actor_id, request_text="  keep whitespace  ")
        original_state = dict(state)

        first = begin_analysis_node(state)
        second = begin_analysis_node(state)

        assert first == {"status": AgentStatus.analyzing}
        assert second == {"status": AgentStatus.analyzing}
        assert set(first.keys()) == {"status"}
        assert "request_id" not in first
        assert "request_text" not in first
        assert "actor_id" not in first
        assert state == original_state


class TestAnalyzeNodeFactory:
    def test_factory_returns_async_callable_without_calling_analyzer(self) -> None:
        analyzer = create_analyzer_mock()

        node = create_analyze_technical_request_node(analyzer=analyzer)

        assert inspect.iscoroutinefunction(node)
        analyzer.analyze.assert_not_called()

    @pytest.mark.asyncio
    async def test_each_created_node_uses_its_own_analyzer(self) -> None:
        analyzer_one = create_analyzer_mock()
        analyzer_two = create_analyzer_mock()
        response_one = create_response(request_id="req-1", output=create_analysis("First"))
        response_two = create_response(request_id="req-2", output=create_analysis("Second"))
        analyzer_one.analyze.return_value = response_one
        analyzer_two.analyze.return_value = response_two
        node_one = create_analyze_technical_request_node(analyzer=analyzer_one)
        node_two = create_analyze_technical_request_node(analyzer=analyzer_two)
        state_one = create_state(request_id="req-1", request_text="one")
        state_two = create_state(request_id="req-2", request_text="two")

        update_one = await node_one(state_one)
        update_two = await node_two(state_two)

        analyzer_one.analyze.assert_awaited_once()
        analyzer_two.analyze.assert_awaited_once()
        assert update_one["analysis"] is response_one.output
        assert update_two["analysis"] is response_two.output


class TestSuccessfulAnalyzeNode:
    @pytest.mark.asyncio
    async def test_success_maps_response_and_reconstructs_context(self) -> None:
        actor_id = uuid4()
        initial_context = LLMContext(
            request_id="req-1", actor_id=actor_id, metadata={"ignored": True}
        )
        state = create_initial_technical_request_state(
            request_text="  keep whitespace  ",
            context=initial_context,
        )
        original_state = dict(state)
        analyzer = create_analyzer_mock()
        response = create_response(request_id="req-1")
        analyzer.analyze.return_value = response
        node = create_analyze_technical_request_node(analyzer=analyzer)

        update = await node(state)

        analyzer.analyze.assert_awaited_once()
        call_kwargs = analyzer.analyze.await_args.kwargs
        assert call_kwargs["request_text"] == "  keep whitespace  "
        context = call_kwargs["context"]
        assert isinstance(context, LLMContext)
        assert context is not initial_context
        assert context.request_id == "req-1"
        assert context.actor_id == actor_id
        assert dict(context.metadata) == {}
        assert update == {
            "status": AgentStatus.completed,
            "analysis": response.output,
            "llm_meta": response.meta,
        }
        assert update["analysis"] is response.output
        assert update["llm_meta"] is response.meta
        assert "errors" not in update
        assert "request_id" not in update
        assert "request_text" not in update
        assert "actor_id" not in update
        assert state == original_state

    @pytest.mark.asyncio
    @pytest.mark.parametrize("actor_id", [uuid4(), None])
    async def test_context_reconstruction_preserves_actor_id(
        self,
        actor_id: UUID | None,
    ) -> None:
        state = create_state(request_id="req-actor", actor_id=actor_id)
        analyzer = create_analyzer_mock()
        analyzer.analyze.return_value = create_response(request_id="req-actor")
        node = create_analyze_technical_request_node(analyzer=analyzer)

        await node(state)

        context = analyzer.analyze.await_args.kwargs["context"]
        assert isinstance(context, LLMContext)
        assert context.request_id == "req-actor"
        assert context.actor_id == actor_id

    @pytest.mark.asyncio
    async def test_success_does_not_copy_existing_errors_or_stale_outputs(self) -> None:
        stale_analysis = create_analysis("Stale analysis")
        stale_meta = create_meta(request_id="stale-req", provider="stale-provider")
        stale_errors = (create_error(code="STALE_ERROR"),)
        state = create_state(
            request_id="req-1",
            request_text="Need one PLC",
            status=AgentStatus.analyzing,
            analysis=stale_analysis,
            llm_meta=stale_meta,
            errors=stale_errors,
        )
        original_state = dict(state)
        fresh_response = create_response(
            request_id="req-1",
            output=create_analysis("Fresh analysis"),
            meta=create_meta(request_id="req-1", provider="fresh-provider"),
        )
        analyzer = create_analyzer_mock()
        analyzer.analyze.return_value = fresh_response
        node = create_analyze_technical_request_node(analyzer=analyzer)

        update = await node(state)

        assert update == {
            "status": AgentStatus.completed,
            "analysis": fresh_response.output,
            "llm_meta": fresh_response.meta,
        }
        assert "errors" not in update
        assert state == original_state


class TestControlledErrorMapping:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "error",
        [
            LLMError("generic llm failure"),
            LLMConfigurationError("bad config"),
            LLMAuthenticationError("bad auth"),
            LLMRateLimitError("rate limit"),
            LLMTimeoutError("timed out"),
            LLMProviderError("provider failure", retryable=False),
            LLMProviderError("retryable provider failure", retryable=True),
            LLMResponseValidationError("bad response"),
        ],
    )
    async def test_llm_errors_map_to_failed_update_without_leaking_exception(
        self,
        error: LLMError,
    ) -> None:
        state = create_state(
            request_id="req-1",
            actor_id=uuid4(),
            request_text="  keep whitespace  ",
        )
        original_state = dict(state)
        analyzer = create_analyzer_mock()
        analyzer.analyze.side_effect = error
        node = create_analyze_technical_request_node(analyzer=analyzer)

        update = await node(state)

        analyzer.analyze.assert_awaited_once()
        assert set(update.keys()) == {"status", "analysis", "llm_meta", "errors"}
        assert update["status"] == AgentStatus.failed
        assert update["analysis"] is None
        assert update["llm_meta"] is None
        assert update["errors"] == (
            AgentError(
                code=error.code,
                message=error.message,
                retryable=error.retryable,
                node=ANALYZE_TECHNICAL_REQUEST_NODE,
            ),
        )
        mapped_error = update["errors"][0]
        assert mapped_error.code == error.code
        assert mapped_error.message == error.message
        assert mapped_error.retryable is error.retryable
        assert mapped_error.node == ANALYZE_TECHNICAL_REQUEST_NODE
        assert mapped_error is not error
        assert error not in update.values()
        assert state == original_state

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "error",
        [
            BusinessRuleError(
                "Business rule violated",
                details={"secret": "must-not-leak"},
            ),
            ExternalServiceError(
                "External service unavailable",
                details={"secret": "must-not-leak"},
            ),
        ],
    )
    async def test_application_errors_map_to_failed_update_without_leaking_details(
        self,
        error: BusinessRuleError | ExternalServiceError,
    ) -> None:
        state = create_state(request_id="req-1", request_text="Need one PLC")
        original_state = dict(state)
        analyzer = create_analyzer_mock()
        analyzer.analyze.side_effect = error
        node = create_analyze_technical_request_node(analyzer=analyzer)

        update = await node(state)

        analyzer.analyze.assert_awaited_once()
        assert set(update.keys()) == {"status", "analysis", "llm_meta", "errors"}
        assert update["status"] == AgentStatus.failed
        assert update["analysis"] is None
        assert update["llm_meta"] is None
        assert len(update["errors"]) == 1
        mapped_error = update["errors"][0]
        assert mapped_error.code == error.code
        assert mapped_error.message == error.message
        assert mapped_error.retryable is False
        assert mapped_error.node == ANALYZE_TECHNICAL_REQUEST_NODE
        assert mapped_error is not error
        assert "details" not in mapped_error.model_dump()
        assert "must-not-leak" not in mapped_error.model_dump_json()
        assert error not in update.values()
        assert state == original_state

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "error",
        [
            LLMRateLimitError("rate limited"),
            BusinessRuleError("Invalid request", details={"secret": "must-not-leak"}),
        ],
    )
    async def test_failure_clears_stale_outputs_and_does_not_manually_merge_errors(
        self,
        error: LLMError | BusinessRuleError,
    ) -> None:
        stale_analysis = create_analysis("Stale analysis")
        stale_meta = create_meta(request_id="stale-req", provider="stale-provider")
        stale_errors = (
            create_error(code="STALE_ONE", node="old_node"),
            create_error(code="STALE_TWO", node="old_node"),
        )
        state = create_state(
            request_id="req-1",
            request_text="Need one PLC",
            status=AgentStatus.analyzing,
            analysis=stale_analysis,
            llm_meta=stale_meta,
            errors=stale_errors,
        )
        original_state = dict(state)
        analyzer = create_analyzer_mock()
        analyzer.analyze.side_effect = error
        node = create_analyze_technical_request_node(analyzer=analyzer)

        update = await node(state)

        assert update["analysis"] is None
        assert update["llm_meta"] is None
        assert len(update["errors"]) == 1
        assert update["errors"] != stale_errors
        assert state["analysis"] is stale_analysis
        assert state["llm_meta"] is stale_meta
        assert state["errors"] == stale_errors
        assert state == original_state


class TestUnexpectedExceptionPropagation:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "expected_error",
        [
            RuntimeError("boom"),
            TypeError("bad type"),
            KeyError("missing"),
        ],
    )
    async def test_unexpected_exceptions_propagate_unchanged(
        self,
        expected_error: RuntimeError | TypeError | KeyError,
    ) -> None:
        state = create_state(request_id="req-1", request_text="Need one PLC")
        original_state = dict(state)
        analyzer = create_analyzer_mock()
        analyzer.analyze.side_effect = expected_error
        node = create_analyze_technical_request_node(analyzer=analyzer)

        with pytest.raises(type(expected_error)) as captured:
            await node(state)

        assert captured.value is expected_error
        analyzer.analyze.assert_awaited_once()
        assert state == original_state


class TestMissingStateKeys:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("missing_key", ["request_id", "actor_id", "request_text"])
    async def test_missing_required_input_key_raises_key_error(
        self,
        missing_key: str,
    ) -> None:
        analyzer = create_analyzer_mock()
        analyzer.analyze.return_value = create_response()
        node = create_analyze_technical_request_node(analyzer=analyzer)
        incomplete_state = dict(create_state())
        del incomplete_state[missing_key]

        with pytest.raises(KeyError):
            await node(cast(TechnicalRequestAgentState, incomplete_state))


class TestPublicExports:
    def test_technical_request_package_exports_are_accessible(self) -> None:
        assert BEGIN_ANALYSIS_NODE == "begin_analysis"
        assert ANALYZE_TECHNICAL_REQUEST_NODE == "analyze_technical_request"
        assert begin_analysis_node is not None
        assert create_analyze_technical_request_node is not None
        assert TechnicalRequestAgentUpdate is not None

    def test_top_level_agents_reexports_are_accessible(self) -> None:
        assert TOP_BEGIN_ANALYSIS_NODE == BEGIN_ANALYSIS_NODE
        assert TOP_ANALYZE_TECHNICAL_REQUEST_NODE == ANALYZE_TECHNICAL_REQUEST_NODE
        assert top_begin_analysis_node is begin_analysis_node
        assert top_create_analyze_technical_request_node is create_analyze_technical_request_node
        assert TopTechnicalRequestAgentUpdate is TechnicalRequestAgentUpdate
