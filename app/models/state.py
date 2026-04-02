from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class PageClassification(TypedDict):
    """Classification result for a single PDF page."""
    page_number: int       # 0-indexed
    doc_type: str          # DocumentType enum value
    confidence: float      # 0.0 – 1.0
    reasoning: str         # brief explanation


class PipelineState(TypedDict):
    """Shared state flowing through the LangGraph pipeline."""

    # ── Inputs (set by the API handler) ──
    claim_id: str
    pdf_bytes: bytes

    # ── After pdf_loader ──
    page_images: list[str]          # base64-encoded PNGs, one per page
    page_texts: list[str]           # extracted text per page (may be empty)
    num_pages: int

    # ── After segregator ──
    page_classifications: list[PageClassification]

    # ── After extraction agents (fan-in via operator.add reducer) ──
    # Each extractor appends its result dict wrapped in a list.
    extraction_results: Annotated[list[dict], operator.add]

    # ── After aggregator ──
    final_output: dict
