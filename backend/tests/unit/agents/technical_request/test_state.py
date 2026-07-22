import json
from typing import Annotated, get_args, get_origin, get_type_hints
from uuid import UUID, uuid4

import pytest
from app.agents import (
    AgentError as TopAgentError,
)
from app.agents import (
    AgentStatus as TopAgentStatus,
)
from app.agents import (
    TechnicalRequestAgentState as TopTechnicalRequestAgentState,
)
from app.agents import (
    append_agent_errors as top_append_agent_errors,
)
from app.agents import (
    create_initial_technical_request_state as top_create_initial_technical_request_state,
)
from app.agents.technical_request import (
    AgentError,
    AgentStatus,
    TechnicalRequestAgentState,
    append_agent_errors,
    create_initial_technical_request_state,
)
from app.application.models.technical_request import TechnicalRequestAnalysis
from app.llm.context import LLMContext
from app.llm.models import LLMResponseMeta
from pydantic import ValidationError


def create_error(
    *, code: str = "E_TEST", message: str = "Test error", node: str = "test_node"
) -> AgentError:
    return AgentError(code=code, message=message, node=node)


class TestAgentStatus:
    def test_exact_members_and_values_match_contract(self) -> None:
        assert set(AgentStatus.__members__.keys()) == {
            "pending",
            "analyzing",
            "completed",
            "failed",
        }
        assert AgentStatus.pending.value == "pending"
        assert AgentStatus.analyzing.value == "analyzing"
        assert AgentStatus.completed.value == "completed"
        assert AgentStatus.failed.value == "failed"

    def test_string_behavior_preserved(self) -> None:
        assert isinstance(AgentStatus.pending, str)
        assert AgentStatus.pending == "pending"
        assert str(AgentStatus.pending) == "pending"
        assert json.dumps({"status": AgentStatus.pending}) == '{"status": "pending"}'


class TestAgentErrorCreation:
    def test_valid_error_fields_preserved_and_retryable_defaults_false(self) -> None:
        err = AgentError(code="E_CODE", message="Message", node="node")

        assert err.code == "E_CODE"
        assert err.message == "Message"
        assert err.node == "node"
        assert err.retryable is False

    def test_retryable_true_preserved(self) -> None:
        err = AgentError(code="E_CODE", message="Message", node="node", retryable=True)
        assert err.retryable is True

    def test_string_fields_are_stripped(self) -> None:
        err = AgentError(code="  E_CODE  ", message="  Message  ", node="  node  ")
        assert err.code == "E_CODE"
        assert err.message == "Message"
        assert err.node == "node"

    def test_model_is_frozen(self) -> None:
        err = AgentError(code="E_CODE", message="Message", node="node")
        with pytest.raises(ValidationError):
            err.code = "NEW_CODE"


class TestAgentErrorValidation:
    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("code", ""),
            ("code", "   "),
            ("message", ""),
            ("message", "   "),
            ("node", ""),
            ("node", "   "),
        ],
    )
    def test_empty_or_whitespace_only_strings_rejected(self, field: str, value: str) -> None:
        payload: dict[str, object] = {"code": "E", "message": "M", "node": "N"}
        payload[field] = value

        with pytest.raises(ValidationError) as exc_info:
            AgentError(**payload)

        assert any(error["loc"] == (field,) for error in exc_info.value.errors())


class TestAppendAgentErrors:
    def test_empty_current_and_empty_update(self) -> None:
        current: tuple[AgentError, ...] = ()
        update: tuple[AgentError, ...] = ()

        out = append_agent_errors(current, update)

        assert out == ()
        assert isinstance(out, tuple)
        assert current == ()
        assert update == ()

    def test_empty_current_and_single_update(self) -> None:
        e1 = create_error(code="E1")
        current: tuple[AgentError, ...] = ()
        update = (e1,)

        out = append_agent_errors(current, update)

        assert out == (e1,)
        assert current == ()
        assert update == (e1,)

    def test_existing_error_and_new_error(self) -> None:
        e1 = create_error(code="E1")
        e2 = create_error(code="E2")
        current = (e1,)
        update = (e2,)

        out = append_agent_errors(current, update)

        assert out == (e1, e2)
        assert current == (e1,)
        assert update == (e2,)

    def test_multiple_update_appended_in_order(self) -> None:
        e1 = create_error(code="E1")
        e2 = create_error(code="E2")
        e3 = create_error(code="E3")
        current = (e1,)
        update = (e2, e3)

        out = append_agent_errors(current, update)

        assert out == (e1, e2, e3)

    def test_duplicates_not_removed(self) -> None:
        e1 = create_error(code="E1")
        current = (e1,)
        update = (e1,)

        out = append_agent_errors(current, update)

        assert out == (e1, e1)

    def test_retryable_and_non_retryable_errors_preserved(self) -> None:
        e1 = AgentError(code="E1", message="M1", node="n1", retryable=False)
        e2 = AgentError(code="E2", message="M2", node="n2", retryable=True)
        current = (e1,)
        update = (e2,)

        out = append_agent_errors(current, update)

        assert out == (e1, e2)
        assert out[0].retryable is False
        assert out[1].retryable is True

    def test_deterministic_for_same_input(self) -> None:
        e1 = create_error(code="E1")
        e2 = create_error(code="E2")
        current = (e1,)
        update = (e2,)

        out1 = append_agent_errors(current, update)
        out2 = append_agent_errors(current, update)

        assert out1 == out2


class TestTechnicalRequestAgentStateSchema:
    def test_typed_dict_type_hints_match_contract(self) -> None:
        hints = get_type_hints(TechnicalRequestAgentState, include_extras=True)

        assert set(hints.keys()) == {
            "request_id",
            "actor_id",
            "request_text",
            "status",
            "analysis",
            "llm_meta",
            "errors",
        }

        assert TechnicalRequestAgentState.__required_keys__ == frozenset(hints.keys())
        assert TechnicalRequestAgentState.__optional_keys__ == frozenset()

        assert hints["status"] is AgentStatus

        actor_args = set(get_args(hints["actor_id"]))
        assert actor_args == {UUID, type(None)}

        analysis_args = set(get_args(hints["analysis"]))
        assert analysis_args == {TechnicalRequestAnalysis, type(None)}

        meta_args = set(get_args(hints["llm_meta"]))
        assert meta_args == {LLMResponseMeta, type(None)}

        errors_hint = hints["errors"]
        assert get_origin(errors_hint) is Annotated
        annotated_args = get_args(errors_hint)
        assert len(annotated_args) == 2
        errors_type, reducer = annotated_args

        assert reducer is append_agent_errors
        assert get_origin(errors_type) is tuple
        assert get_args(errors_type) == (AgentError, Ellipsis)

        for key, hint in hints.items():
            if key == "errors":
                continue
            assert get_origin(hint) is not Annotated


class TestInitialStateFactory:
    def test_actor_id_preserved_and_request_text_not_stripped(self) -> None:
        actor_id = uuid4()
        ctx = LLMContext(request_id="req-1", actor_id=actor_id, metadata={"k": "v"})
        request_text = "  keep whitespace  "

        state = create_initial_technical_request_state(request_text=request_text, context=ctx)

        assert state["request_id"] == "req-1"
        assert state["actor_id"] == actor_id
        assert state["request_text"] == request_text
        assert state["status"] == AgentStatus.pending
        assert state["analysis"] is None
        assert state["llm_meta"] is None
        assert state["errors"] == ()
        assert set(state.keys()) == {
            "request_id",
            "actor_id",
            "request_text",
            "status",
            "analysis",
            "llm_meta",
            "errors",
        }
        assert "context" not in state
        assert "metadata" not in state
        assert ctx.metadata == {"k": "v"}

    def test_actor_id_none_supported(self) -> None:
        ctx = LLMContext(request_id="req-2", actor_id=None, metadata={"k": "v"})

        state = create_initial_technical_request_state(request_text="x", context=ctx)

        assert state["request_id"] == "req-2"
        assert state["actor_id"] is None


class TestFactoryIndependence:
    def test_separate_calls_do_not_leak_values_or_errors(self) -> None:
        actor_id = uuid4()
        ctx1 = LLMContext(request_id="req-1", actor_id=actor_id)
        ctx2 = LLMContext(request_id="req-2", actor_id=None)

        state1 = create_initial_technical_request_state(request_text="text-1", context=ctx1)
        state2 = create_initial_technical_request_state(request_text="text-2", context=ctx2)

        assert state1["request_id"] == "req-1"
        assert state1["actor_id"] == actor_id
        assert state1["request_text"] == "text-1"

        assert state2["request_id"] == "req-2"
        assert state2["actor_id"] is None
        assert state2["request_text"] == "text-2"

        err = create_error(code="E1")
        updated_errors = append_agent_errors(state1["errors"], (err,))

        assert updated_errors == (err,)
        assert state1["errors"] == ()
        assert state2["errors"] == ()


class TestPublicExports:
    def test_technical_request_package_exports_are_importable(self) -> None:
        assert AgentStatus is not None
        assert AgentError is not None
        assert TechnicalRequestAgentState is not None
        assert append_agent_errors is not None
        assert create_initial_technical_request_state is not None

    def test_top_level_agents_reexports_are_available(self) -> None:
        assert TopAgentStatus is AgentStatus
        assert TopAgentError is AgentError
        assert TopTechnicalRequestAgentState is TechnicalRequestAgentState
        assert top_append_agent_errors is append_agent_errors
        assert top_create_initial_technical_request_state is create_initial_technical_request_state


class TestLangGraphReducerCompatibility:
    def test_state_graph_compiles_and_reducer_accumulates_errors(self) -> None:
        from langgraph.graph import END, START, StateGraph

        ctx = LLMContext(request_id="req-1", actor_id=None)
        initial = create_initial_technical_request_state(request_text="text", context=ctx)

        first_error = create_error(code="E1", node="first_test_node")
        second_error = create_error(code="E2", node="second_test_node")

        def first_test_node(state: TechnicalRequestAgentState) -> dict[str, object]:
            return {"status": AgentStatus.analyzing, "errors": (first_error,)}

        def second_test_node(state: TechnicalRequestAgentState) -> dict[str, object]:
            return {"status": AgentStatus.failed, "errors": (second_error,)}

        builder = StateGraph(TechnicalRequestAgentState)
        builder.add_node("first_test_node", first_test_node)
        builder.add_node("second_test_node", second_test_node)
        builder.add_edge(START, "first_test_node")
        builder.add_edge("first_test_node", "second_test_node")
        builder.add_edge("second_test_node", END)

        graph = builder.compile()
        out = graph.invoke(initial)

        assert out["status"] == AgentStatus.failed
        assert out["errors"] == (first_error, second_error)
        assert out["request_id"] == "req-1"
        assert out["request_text"] == "text"
        assert out["analysis"] is None
        assert out["llm_meta"] is None
