"""Node 3: Aggregator — merges all extraction results into the final response JSON."""

from __future__ import annotations

import logging
from typing import Any

from app.models.state import PipelineState

logger = logging.getLogger(__name__)


def aggregator_node(state: PipelineState) -> dict[str, Any]:
    """Combine classification and extraction results into the final output."""

    claim_id = state["claim_id"]
    classifications = state["page_classifications"]
    extraction_results = state.get("extraction_results", [])

    # Build document classification list (1-indexed page numbers for output)
    doc_classification = [
        {
            "page": c["page_number"] + 1,
            "type": c["doc_type"],
            "confidence": round(c["confidence"], 2),
        }
        for c in classifications
    ]

    # Extract data from each agent's results
    identity_info = None
    discharge_summary = None
    itemized_bill = None

    for result in extraction_results:
        agent = result.get("agent", "")
        data = result.get("data")

        if agent == "id_extractor" and data is not None:
            identity_info = data
        elif agent == "discharge_extractor" and data is not None:
            discharge_summary = data
        elif agent == "bill_extractor" and data is not None:
            itemized_bill = data

    final_output = {
        "claim_id": claim_id,
        "document_classification": doc_classification,
        "identity_info": identity_info,
        "discharge_summary": discharge_summary,
        "itemized_bill": itemized_bill,
    }

    logger.info("Aggregator: final output assembled for claim %s", claim_id)
    logger.info(
        "  Sections present: identity=%s, discharge=%s, bill=%s",
        identity_info is not None,
        discharge_summary is not None,
        itemized_bill is not None,
    )

    return {"final_output": final_output}
