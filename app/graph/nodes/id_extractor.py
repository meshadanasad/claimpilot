"""Node 2a: ID Extraction Agent — extracts identity information from identity_document pages."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.models.schemas import IdentityInfo
from app.graph.prompts.id_prompt import ID_EXTRACTION_PROMPT
from app.models.state import PipelineState

logger = logging.getLogger(__name__)


@retry(
    retry=retry_if_exception_type(Exception),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
    reraise=True,
)
async def _extract_identity(llm: Any, content: list[dict]) -> IdentityInfo:
    message = HumanMessage(content=content)
    return await llm.ainvoke([
        SystemMessage(content=ID_EXTRACTION_PROMPT),
        message,
    ])


async def id_extractor_node(state: PipelineState) -> dict[str, Any]:
    """Extract identity information from pages classified as identity_document."""

    # Filter pages assigned to this agent
    id_pages = [
        c["page_number"]
        for c in state["page_classifications"]
        if c["doc_type"] == "identity_document"
    ]

    if not id_pages:
        logger.info("ID Extractor: no identity_document pages found — skipping.")
        return {"extraction_results": [{"agent": "id_extractor", "data": None}]}

    logger.info("ID Extractor: processing pages %s", [p + 1 for p in id_pages])

    # Build multi-image content (all ID pages in one call)
    content: list[dict] = [
        {"type": "text", "text": "Extract identity information from these document pages."},
    ]
    for page_num in id_pages:
        content.append({
            "type": "image_url",
            "image_url": f"data:image/png;base64,{state['page_images'][page_num]}",
        })
        # Add text layer if available
        text = state["page_texts"][page_num]
        if text:
            content.append({
                "type": "text",
                "text": f"[Text from page {page_num + 1}]: {text}",
            })

    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
    )
    structured_llm = llm.with_structured_output(IdentityInfo)

    try:
        result = await _extract_identity(structured_llm, content)
        logger.info("ID Extractor: extracted %s", result.model_dump())
        return {"extraction_results": [{"agent": "id_extractor", "data": result.model_dump()}]}
    except Exception as e:
        logger.error("ID Extractor failed: %s", e)
        return {"extraction_results": [{"agent": "id_extractor", "data": None, "error": str(e)}]}
