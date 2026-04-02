"""ClaimPilot — FastAPI service for insurance claim document processing."""

from __future__ import annotations

import logging
import time

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from app.config import settings
from app.graph.workflow import build_graph

# ── Logging ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── App ──
app = FastAPI(
    title="ClaimPilot",
    description=(
        "AI-powered insurance claim document processing pipeline. "
        "Classifies PDF pages and extracts structured data using "
        "LangGraph orchestration and Google Gemini."
    ),
    version="1.0.0",
)

# ── Compile graph once at startup ──
pipeline = build_graph()


@app.post("/api/process")
async def process_claim(
    claim_id: str = Form(..., description="Unique claim identifier"),
    file: UploadFile = File(..., description="PDF file to process"),
):
    """Process an insurance claim PDF through the multi-agent pipeline.

    1. **PDF Loader** — renders every page to an image and extracts text.
    2. **Segregator Agent** — classifies each page into 9 document types.
    3. **Extraction Agents** (parallel) — ID, Discharge Summary, Itemized Bill.
    4. **Aggregator** — merges all results into the final JSON.
    """
    # ── Validate input ──
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=422,
            detail="Only PDF files are accepted. Please upload a .pdf file.",
        )

    pdf_bytes = await file.read()

    max_size = settings.MAX_PDF_SIZE_MB * 1024 * 1024
    if len(pdf_bytes) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"PDF too large ({len(pdf_bytes) / (1024*1024):.1f} MB). "
                   f"Maximum size is {settings.MAX_PDF_SIZE_MB} MB.",
        )

    if not pdf_bytes:
        raise HTTPException(status_code=422, detail="Uploaded file is empty.")

    # ── Run pipeline ──
    logger.info("Processing claim %s — file: %s (%d bytes)", claim_id, file.filename, len(pdf_bytes))
    start_time = time.time()

    try:
        result = await pipeline.ainvoke({
            "claim_id": claim_id,
            "pdf_bytes": pdf_bytes,
        })
    except Exception as e:
        logger.error("Pipeline failed for claim %s: %s", claim_id, e, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline processing failed: {e}",
        )

    elapsed = time.time() - start_time
    logger.info("Claim %s processed in %.1f seconds", claim_id, elapsed)

    return result["final_output"]


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "ClaimPilot"}
