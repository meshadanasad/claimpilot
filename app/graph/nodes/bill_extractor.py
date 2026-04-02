"""Node 2c: Itemized Bill Agent — extracts billing info from itemized_bill pages."""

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
from app.models.schemas import ItemizedBillInfo
from app.graph.prompts.bill_prompt import BILL_EXTRACTION_PROMPT
from app.models.state import PipelineState

logger = logging.getLogger(__name__)


@retry(
    retry=retry_if_exception_type(Exception),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
    reraise=True,
)
async def _extract_bill(llm: Any, content: list[dict]) -> ItemizedBillInfo:
    message = HumanMessage(content=content)
    return await llm.ainvoke([
        SystemMessage(content=BILL_EXTRACTION_PROMPT),
        message,
    ])


async def bill_extractor_node(state: PipelineState) -> dict[str, Any]:
    """Extract itemized bill information from itemized_bill pages."""

    bill_pages = [
        c["page_number"]
        for c in state["page_classifications"]
        if c["doc_type"] == "itemized_bill"
    ]

    if not bill_pages:
        logger.info("Bill Extractor: no itemized_bill pages found — skipping.")
        return {"extraction_results": [{"agent": "bill_extractor", "data": None}]}

    logger.info("Bill Extractor: processing pages %s", [p + 1 for p in bill_pages])

    content: list[dict] = [
        {"type": "text", "text": "Extract itemized bill information from these pages."},
    ]
    for page_num in bill_pages:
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
    structured_llm = llm.with_structured_output(ItemizedBillInfo)

    try:
        result = await _extract_bill(structured_llm, content)
        logger.info("Bill Extractor: extracted %s", result.model_dump())
        return {"extraction_results": [{"agent": "bill_extractor", "data": result.model_dump()}]}
    except Exception as e:
        logger.error("Bill Extractor failed: %s", e)
        return {"extraction_results": [{"agent": "bill_extractor", "data": None, "error": str(e)}]}
