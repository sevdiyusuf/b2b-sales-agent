from typing import cast
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from app.agents import create_technical_request_graph as top_create_technical_request_graph
from app.agents.technical_request import (
    ANALYZE_TECHNICAL_REQUEST_NODE,
    BEGIN_ANALYSIS_NODE,
    AgentError,
    AgentStatus,
    TechnicalRequestAgentState,
    create_initial_technical_request_state,
    create_technical_request_graph,
)
from app.application.models.technical_request import TechnicalRequestAnalysis
from app.application.services.technical_request_analyzer import TechnicalRequestAnalyzer
from app.llm.context import LLMContext
from app.llm.exceptions import LLMRateLimitError
from app.llm.models import LLMResponseMeta, LLMUsage
from langgraph.graph.state import CompiledStateGraph

from tests.unit.llm._fake_provider import FakeLLMProvider


def create_analysis() -> TechnicalRequestAnalysis:
    return TechnicalRequestAnalysis(
        summary="Need one PLC.",
        requirements=(),
        general_constraints=(),
        clarifying_questions=(),
    )


def create_meta(*, request_id: str = "stale-req") -> LLMResponseMeta:
    return LLMResponseMeta(
        request_id=request_id,
        provider="stale-provider",
        model="stale-model",
        duration_ms=1.0,
        usage=LLMUsage(input_tokens=1, output_tokens=1, total_tokens=2),
    )


def create_initial_state(
    *,
    request_id: str = "req-1",
    actor_id: UUID | None = None,
    request_text: str = "Need one PLC",
) -> TechnicalRequestAgentState:
    return create_initial_technical_request_state(
        request_text=request_text,
        context=LLMContext(request_id=request_id, actor_id=actor_id),
    )


def create_success_setup(
    *,
    output: TechnicalRequestAnalysis | None = None,
    provider_name: str = "fake-provider",
    model_name: str = "fake-model",
) -> tuple[FakeLLMProvider, TechnicalRequestAnalyzer, CompiledStateGraph]:
    resolved_output = output or create_analysis()
    provider = FakeLLMProvider(
        output=resolved_output,
        provider_name=provider_name,
        model_name=model_name,
    )
    analyzer = TechnicalRequestAnalyzer(provider)
    graph = create_technical_request_graph(analyzer=analyzer)
    return provider, analyzer, graph


class TestGraphFactoryCompilation:
    def test_factory_returns_compiled_graph_without_provider_call(self) -> None:
        output = create_analysis()
        provider = FakeLLMProvider(output=output)
        analyzer = TechnicalRequestAnalyzer(provider)

        graph = create_technical_request_graph(analyzer=analyzer)

        assert isinstance(graph, CompiledStateGraph)
        assert provider.calls == []

    def test_each_factory_call_returns_independent_compiled_graph_instance(self) -> None:
        provider = FakeLLMProvider(output=create_analysis())
        analyzer = TechnicalRequestAnalyzer(provider)

        graph1 = create_technical_request_graph(analyzer=analyzer)
        graph2 = create_technical_request_graph(analyzer=analyzer)

        assert graph1 is not graph2
        assert provider.calls == []


class TestSuccessfulEndToEndGraph:
    @pytest.mark.asyncio
    async def test_success_final_state_and_provider_call_contract(self) -> None:
        actor_id = uuid4()
        output = create_analysis()
        provider, _analyzer, graph = create_success_setup(
            output=output,
            provider_name="p",
            model_name="m",
        )
        initial_state = create_initial_state(
            request_id="req-123",
            actor_id=actor_id,
            request_text="  Keep whitespace  ",
        )
        snapshot = dict(initial_state)

        result = await graph.ainvoke(initial_state)

        assert initial_state == snapshot
        assert set(result.keys()) == {
            "request_id",
            "actor_id",
            "request_text",
            "status",
            "analysis",
            "llm_meta",
            "errors",
        }
        assert result["status"] == AgentStatus.completed
        assert result["analysis"] == output
        assert result["llm_meta"] is not None
        assert result["errors"] == ()
        assert result["request_id"] == "req-123"
        assert result["actor_id"] == actor_id
        assert result["request_text"] == "  Keep whitespace  "

        assert len(provider.calls) == 1
        call = provider.calls[0]
        assert call.output_model is TechnicalRequestAnalysis
        assert call.context.request_id == "req-123"
        assert call.context.actor_id == actor_id
        assert len(call.request.messages) == 2
        assert call.request.messages[0].role.value == "system"
        assert call.request.messages[1].role.value == "user"

    @pytest.mark.asyncio
    async def test_metadata_propagation_preserved(self) -> None:
        provider, _analyzer, graph = create_success_setup(
            provider_name="provider-x", model_name="model-y"
        )
        initial_state = create_initial_state(
            request_id="req-meta", actor_id=None, request_text="Need one PLC"
        )

        result = await graph.ainvoke(initial_state)

        meta = result["llm_meta"]
        assert meta is not None
        assert meta.request_id == "req-meta"
        assert meta.provider == "provider-x"
        assert meta.model == "model-y"
        assert meta.duration_ms == 0.0
        assert meta.usage.input_tokens == 0
        assert meta.usage.output_tokens == 0
        assert meta.usage.total_tokens == 0


class TestNodeExecutionOrder:
    @pytest.mark.asyncio
    async def test_astream_updates_follow_begin_then_analyze(self) -> None:
        provider, _analyzer, graph = create_success_setup()
        initial_state = create_initial_state(
            request_id="req-order", actor_id=None, request_text="Need one PLC"
        )
        assert provider.calls == []

        updates: list[tuple[str, dict[str, object]]] = []
        async for event in graph.astream(initial_state, stream_mode="updates"):
            if not isinstance(event, dict):
                continue
            for node_name, payload in event.items():
                if node_name not in {BEGIN_ANALYSIS_NODE, ANALYZE_TECHNICAL_REQUEST_NODE}:
                    continue
                if not isinstance(payload, dict):
                    continue
                updates.append((node_name, payload))

        assert [name for name, _payload in updates] == [
            BEGIN_ANALYSIS_NODE,
            ANALYZE_TECHNICAL_REQUEST_NODE,
        ]
        assert updates[0][1]["status"] == AgentStatus.analyzing
        assert updates[1][1]["status"] == AgentStatus.completed


class TestControlledFailureFlows:
    @pytest.mark.asyncio
    async def test_llm_controlled_failure_returns_failed_final_state(self) -> None:
        error = LLMRateLimitError("Rate limit test.")
        provider = FakeLLMProvider(output=create_analysis(), error=error)
        analyzer = TechnicalRequestAnalyzer(provider)
        graph = create_technical_request_graph(analyzer=analyzer)
        initial_state = create_initial_state(
            request_id="req-llm", actor_id=None, request_text="Need one PLC"
        )
        snapshot = dict(initial_state)

        result = await graph.ainvoke(initial_state)

        assert initial_state == snapshot
        assert result["status"] == AgentStatus.failed
        assert result["analysis"] is None
        assert result["llm_meta"] is None
        assert len(result["errors"]) == 1
        mapped = result["errors"][0]
        assert mapped.code == "LLM_RATE_LIMIT_ERROR"
        assert mapped.message == "Rate limit test."
        assert mapped.retryable is True
        assert mapped.node == ANALYZE_TECHNICAL_REQUEST_NODE
        assert result["request_id"] == "req-llm"
        assert result["actor_id"] is None
        assert result["request_text"] == "Need one PLC"
        assert len(provider.calls) == 1

    @pytest.mark.asyncio
    async def test_application_validation_failure_does_not_call_provider(self) -> None:
        provider = FakeLLMProvider(output=create_analysis())
        analyzer = TechnicalRequestAnalyzer(provider)
        graph = create_technical_request_graph(analyzer=analyzer)
        initial_state = create_initial_state(
            request_id="req-app",
            actor_id=None,
            request_text="   \n\t  ",
        )
        snapshot = dict(initial_state)

        result = await graph.ainvoke(initial_state)

        assert initial_state == snapshot
        assert result["status"] == AgentStatus.failed
        assert result["analysis"] is None
        assert result["llm_meta"] is None
        assert len(result["errors"]) == 1
        mapped = result["errors"][0]
        assert mapped.code == "BUSINESS_RULE_VIOLATION"
        assert mapped.retryable is False
        assert mapped.node == ANALYZE_TECHNICAL_REQUEST_NODE
        assert provider.calls == []
        assert result["request_text"] == "   \n\t  "


class TestReducerAndStaleOutputBehavior:
    @pytest.mark.asyncio
    async def test_error_reducer_appends_existing_and_new_error_in_order(self) -> None:
        previous_error = AgentError(
            code="PREV",
            message="Previous error",
            retryable=False,
            node="previous_node",
        )
        rate_limit = LLMRateLimitError("Rate limit test.")
        provider = FakeLLMProvider(output=create_analysis(), error=rate_limit)
        analyzer = TechnicalRequestAnalyzer(provider)
        graph = create_technical_request_graph(analyzer=analyzer)
        initial_state = create_initial_state(
            request_id="req-red", actor_id=None, request_text="Need one PLC"
        )
        initial_state["errors"] = (previous_error,)
        snapshot = dict(initial_state)

        result = await graph.ainvoke(initial_state)

        assert initial_state == snapshot
        assert isinstance(result["errors"], tuple)
        assert result["errors"][0] == previous_error
        assert result["errors"][1].code == "LLM_RATE_LIMIT_ERROR"
        assert result["errors"][1].node == ANALYZE_TECHNICAL_REQUEST_NODE

    @pytest.mark.asyncio
    async def test_failure_clears_stale_analysis_and_meta(self) -> None:
        stale_analysis = create_analysis()
        stale_meta = create_meta(request_id="stale-req")
        provider = FakeLLMProvider(
            output=create_analysis(), error=LLMRateLimitError("Rate limit test.")
        )
        analyzer = TechnicalRequestAnalyzer(provider)
        graph = create_technical_request_graph(analyzer=analyzer)
        initial_state = create_initial_state(
            request_id="req-stale", actor_id=None, request_text="Need one PLC"
        )
        initial_state["analysis"] = stale_analysis
        initial_state["llm_meta"] = stale_meta
        snapshot = dict(initial_state)

        result = await graph.ainvoke(initial_state)

        assert initial_state == snapshot
        assert result["status"] == AgentStatus.failed
        assert result["analysis"] is None
        assert result["llm_meta"] is None
        assert len(result["errors"]) == 1


class TestUnexpectedExceptionPropagation:
    @pytest.mark.asyncio
    async def test_runtime_error_propagates_unchanged_from_graph(self) -> None:
        expected_error = RuntimeError("boom")
        analyzer = MagicMock(spec=TechnicalRequestAnalyzer)
        analyzer.analyze = AsyncMock(side_effect=expected_error)
        graph = create_technical_request_graph(analyzer=cast(TechnicalRequestAnalyzer, analyzer))
        initial_state = create_initial_state(
            request_id="req-err", actor_id=None, request_text="Need one PLC"
        )

        with pytest.raises(RuntimeError) as captured:
            await graph.ainvoke(initial_state)

        assert captured.value is expected_error


class TestStatelessInvocation:
    @pytest.mark.asyncio
    async def test_same_graph_can_be_invoked_multiple_times_without_state_leakage(self) -> None:
        provider, _analyzer, graph = create_success_setup()
        state1 = create_initial_state(
            request_id="req-1",
            actor_id=uuid4(),
            request_text="Need one PLC",
        )
        state2 = create_initial_state(
            request_id="req-2",
            actor_id=None,
            request_text="Need one power supply",
        )

        result1 = await graph.ainvoke(state1)
        result2 = await graph.ainvoke(state2)

        assert result1["request_id"] == "req-1"
        assert result1["actor_id"] == state1["actor_id"]
        assert result1["request_text"] == "Need one PLC"

        assert result2["request_id"] == "req-2"
        assert result2["actor_id"] is None
        assert result2["request_text"] == "Need one power supply"

        assert len(provider.calls) == 2
        assert provider.calls[0].context.request_id == "req-1"
        assert provider.calls[1].context.request_id == "req-2"


class TestInputStateMutation:
    @pytest.mark.asyncio
    async def test_success_does_not_mutate_input_state(self) -> None:
        _provider, _analyzer, graph = create_success_setup()
        initial_state = create_initial_state(
            request_id="req-mut",
            actor_id=None,
            request_text="Need one PLC",
        )
        initial_errors = initial_state["errors"]
        snapshot = dict(initial_state)

        await graph.ainvoke(initial_state)

        assert initial_state == snapshot
        assert initial_state["errors"] == initial_errors

    @pytest.mark.asyncio
    async def test_controlled_failure_does_not_mutate_input_state(self) -> None:
        provider = FakeLLMProvider(
            output=create_analysis(), error=LLMRateLimitError("Rate limit test.")
        )
        analyzer = TechnicalRequestAnalyzer(provider)
        graph = create_technical_request_graph(analyzer=analyzer)
        initial_state = create_initial_state(
            request_id="req-mut-f", actor_id=None, request_text="Need one PLC"
        )
        initial_errors = initial_state["errors"]
        snapshot = dict(initial_state)

        await graph.ainvoke(initial_state)

        assert initial_state == snapshot
        assert initial_state["errors"] == initial_errors


class TestPublicExports:
    def test_graph_factory_exported_from_both_packages(self) -> None:
        assert top_create_technical_request_graph is create_technical_request_graph
