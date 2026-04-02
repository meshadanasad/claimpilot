"""Builds and compiles the LangGraph StateGraph for the claim processing pipeline."""

from __future__ import annotations

from langgraph.graph import StateGraph, START, END

from app.models.state import PipelineState
from app.graph.nodes.pdf_loader import pdf_loader_node
from app.graph.nodes.segregator import segregator_node
from app.graph.nodes.id_extractor import id_extractor_node
from app.graph.nodes.discharge_extractor import discharge_extractor_node
from app.graph.nodes.bill_extractor import bill_extractor_node
from app.graph.nodes.aggregator import aggregator_node


def build_graph():
    """Construct the claim processing pipeline graph.

    Topology:
        START → pdf_loader → segregator → [id_extractor, discharge_extractor, bill_extractor] → aggregator → END

    The three extraction agents run in parallel (fan-out from segregator,
    fan-in at aggregator). LangGraph handles this automatically via the
    Pregel execution model.
    """
    graph = StateGraph(PipelineState)

    # ── Register nodes ──
    graph.add_node("pdf_loader", pdf_loader_node)
    graph.add_node("segregator", segregator_node)
    graph.add_node("id_extractor", id_extractor_node)
    graph.add_node("discharge_extractor", discharge_extractor_node)
    graph.add_node("bill_extractor", bill_extractor_node)
    graph.add_node("aggregator", aggregator_node)

    # ── Linear start ──
    graph.add_edge(START, "pdf_loader")
    graph.add_edge("pdf_loader", "segregator")

    # ── Fan-out: segregator → 3 extraction agents (parallel) ──
    graph.add_edge("segregator", "id_extractor")
    graph.add_edge("segregator", "discharge_extractor")
    graph.add_edge("segregator", "bill_extractor")

    # ── Fan-in: 3 agents → aggregator ──
    graph.add_edge("id_extractor", "aggregator")
    graph.add_edge("discharge_extractor", "aggregator")
    graph.add_edge("bill_extractor", "aggregator")

    # ── End ──
    graph.add_edge("aggregator", END)

    return graph.compile()
