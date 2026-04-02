"""Node 2b: Discharge Summary Agent — extracts discharge info from discharge_summary pages."""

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
from app.models.schemas import DischargeSummaryInfo
from app.graph.prompts.discharge_prompt import DISCHARGE_EXTRACTION_PROMPT
from app.models.state import PipelineState

logger = logging.getLogger(__name__)


@retry(
    retry=retry_if_exception_type(Exception),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
    reraise=True,
)
async def _extract_discharge(llm: Any, content: list[dict]) -> DischargeSummaryInfo:
    message = HumanMessage(content=content)
    return await llm.ainvoke([
        SystemMessage(content=DISCHARGE_EXTRACTION_PROMPT),
        message,
    ])


async def discharge_extractor_node(state: PipelineState) -> dict[str, Any]:
    """Extract discharge summary information from discharge_summary pages."""

    discharge_pages = [
        c["page_number"]
        for c in state["page_classifications"]
        if c["doc_type"] == "discharge_summary"
    ]

    if not discharge_pages:
        logger.info("Discharge Extractor: no discharge_summary pages found — skipping.")
        return {"extraction_results": [{"agent": "discharge_extractor", "data": None}]}

    logger.info("Discharge Extractor: processing pages %s", [p + 1 for p in discharge_pages])

    content: list[dict] = [
        {"type": "text", "text": "Extract discharge summary information from these pages."},
    ]
    for page_num in discharge_pages:
        content.append({
            "type": "image_url",
            "image_url": f"data:image/png;base64,{state['page_images'][page_num]}",
        })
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
    structured_llm = llm.with_structured_output(DischargeSummaryInfo)

    try:
        result = await _extract_discharge(structured_llm, content)
        logger.info("Discharge Extractor: extracted %s", result.model_dump())
        return {"extraction_results": [{"agent": "discharge_extractor", "data": result.model_dump()}]}
    except Exception as e:
        logger.error("Discharge Extractor failed: %s", e)
        return {"extraction_results": [{"agent": "discharge_extractor", "data": None, "error": str(e)}]}
