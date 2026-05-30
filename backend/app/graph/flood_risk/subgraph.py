# TODO: build_flood_risk_graph()
from langgraph.graph import StateGraph, START, END

from app.graph.flood_risk.state import FloodRiskState
from app.graph.flood_risk.nodes.ml_model import ml_model_node


def build_flood_risk_graph():
    """
    Build a minimal flood-risk LangGraph subgraph.

    For now it is a single-node graph:
      START -> ml_model_node -> END
    """
    builder = StateGraph(FloodRiskState)

    builder.add_node("ml_model", ml_model_node)

    builder.add_edge(START, "ml_model")
    builder.add_edge("ml_model", END)

    graph = builder.compile()
    return graph