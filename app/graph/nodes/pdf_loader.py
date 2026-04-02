"""Node 0: Converts raw PDF bytes into per-page base64 images and text."""

from __future__ import annotations

import logging
from typing import Any

from app.config import settings
from app.models.state import PipelineState
from app.utils.pdf import process_pdf

logger = logging.getLogger(__name__)


def pdf_loader_node(state: PipelineState) -> dict[str, Any]:
    """Load a PDF from bytes, render every page to a base64 PNG,
    and extract any embedded text layer."""

    pdf_bytes = state["pdf_bytes"]
    logger.info("Loading PDF (%d bytes) at %d DPI", len(pdf_bytes), settings.PDF_RENDER_DPI)

    page_images, page_texts = process_pdf(pdf_bytes, dpi=settings.PDF_RENDER_DPI)
    num_pages = len(page_images)

    logger.info(
        "PDF loaded: %d pages. Text layers found on %d pages.",
        num_pages,
        sum(1 for t in page_texts if t),
    )

    return {
        "page_images": page_images,
        "page_texts": page_texts,
        "num_pages": num_pages,
    }
