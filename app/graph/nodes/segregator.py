"""Node 1: Segregator Agent — classifies ALL PDF pages in a SINGLE Gemini call."""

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
from app.models.schemas import BatchClassificationResult
from app.models.state import PipelineState
from app.graph.prompts.segregator_prompt import (
    SEGREGATOR_SYSTEM_PROMPT,
    SEGREGATOR_USER_PROMPT_TEMPLATE,
)

logger = logging.getLogger(__name__)


@retry(
    retry=retry_if_exception_type(Exception),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    stop=stop_after_attempt(5),
    reraise=True,
)
async def _classify_all_pages(
    llm: Any,
    page_images: list[str],
    page_texts: list[str],
) -> BatchClassificationResult:
    """Send all pages to Gemini in a single call and get back a full classification list."""
    num_pages = len(page_images)

    # Build multimodal content: all page images first, then the instruction
    content: list[dict] = []

    for i, (img_b64, page_text) in enumerate(zip(page_images, page_texts)):
        # Label each image so the model knows which page it's looking at
        content.append({
            "type": "text",
            "text": f"--- Page {i + 1} of {num_pages} ---",
        })
        content.append({
            "type": "image_url",
            "image_url": f"data:image/png;base64,{img_b64}",
        })
        # Include extracted text layer as supplementary context if available
        if page_text:
            content.append({
                "type": "text",
                "text": f"[Extracted text from page {i + 1}]: {page_text}",
            })

    # Final instruction at the end (models pay more attention to recent context)
    content.append({
        "type": "text",
        "text": SEGREGATOR_USER_PROMPT_TEMPLATE.format(num_pages=num_pages),
    })

    message = HumanMessage(content=content)
    result = await llm.ainvoke([
        SystemMessage(content=SEGREGATOR_SYSTEM_PROMPT),
        message,
    ])
    return result


async def segregator_node(state: PipelineState) -> dict[str, Any]:
    """Classify every page of the PDF using a single batched LLM call.

    This replaces the per-page loop with a single multi-image Gemini call,
    reducing API usage from N calls (one per page) to exactly 1 call total.
    This is critical for staying within Free Tier rate limits (5 RPM / 20 RPD).
    """
    num_pages = state["num_pages"]
    logger.info("Segregator: classifying %d pages in a single batched LLM call", num_pages)

    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
    )
    structured_llm = llm.with_structured_output(BatchClassificationResult)

    try:
        result = await _classify_all_pages(
            llm=structured_llm,
            page_images=state["page_images"],
            page_texts=state["page_texts"],
        )
    except Exception as e:
        logger.error("Segregator batch call failed: %s", e)
        # Fallback: classify everything as 'other' to allow the pipeline to continue
        result_pages = [
            {"page_number": i, "doc_type": "other", "confidence": 0.0, "reasoning": f"Segregation failed: {e}"}
            for i in range(num_pages)
        ]
        return {"page_classifications": result_pages}

    # Validate page count — model should return exactly num_pages entries
    if len(result.pages) != num_pages:
        logger.warning(
            "Segregator returned %d classifications for %d pages — patching missing pages as 'other'",
            len(result.pages), num_pages,
        )

    classifications = []
    for i in range(num_pages):
        if i < len(result.pages):
            page_result = result.pages[i]
            classifications.append({
                "page_number": i,
                "doc_type": page_result.doc_type.value,
                "confidence": page_result.confidence,
                "reasoning": page_result.reasoning,
            })
            logger.info(
                "  Page %d → %s (%.2f): %s",
                i + 1, page_result.doc_type.value, page_result.confidence, page_result.reasoning,
            )
        else:
            # Model returned fewer entries than pages — fill the gap
            classifications.append({
                "page_number": i,
                "doc_type": "other",
                "confidence": 0.0,
                "reasoning": "Not returned by model — classified as other.",
            })
            logger.warning("  Page %d → other (fallback: model skipped this page)", i + 1)

    return {"page_classifications": classifications}
