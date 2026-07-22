from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.technical_request.nodes import (
    ANALYZE_TECHNICAL_REQUEST_NODE,
    BEGIN_ANALYSIS_NODE,
    begin_analysis_node,
    create_analyze_technical_request_node,
)
from app.agents.technical_request.state import TechnicalRequestAgentState
from app.application.services.technical_request_analyzer import TechnicalRequestAnalyzer


def create_technical_request_graph(
    *,
    analyzer: TechnicalRequestAnalyzer,
) -> CompiledStateGraph:
    builder = StateGraph(TechnicalRequestAgentState)
    analyze_node = create_analyze_technical_request_node(analyzer=analyzer)

    builder.add_node(
        BEGIN_ANALYSIS_NODE,
        begin_analysis_node,
    )
    builder.add_node(
        ANALYZE_TECHNICAL_REQUEST_NODE,
        analyze_node,
    )

    builder.add_edge(
        START,
        BEGIN_ANALYSIS_NODE,
    )
    builder.add_edge(
        BEGIN_ANALYSIS_NODE,
        ANALYZE_TECHNICAL_REQUEST_NODE,
    )
    builder.add_edge(
        ANALYZE_TECHNICAL_REQUEST_NODE,
        END,
    )

    return builder.compile(checkpointer=False)
