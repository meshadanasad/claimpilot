"""PyMuPDF helpers: render PDF pages to base64 images and extract text."""

from __future__ import annotations

import base64

import fitz  # PyMuPDF


def process_pdf(pdf_bytes: bytes, dpi: int = 200) -> tuple[list[str], list[str]]:
    """Convert every page of a PDF to a base64-encoded PNG and extract text.

    Args:
        pdf_bytes: Raw bytes of the PDF file.
        dpi: Resolution for rendering pages to images.

    Returns:
        A tuple of (page_images_b64, page_texts).
        - page_images_b64: list of base64-encoded PNG strings (one per page).
        - page_texts: list of extracted text strings (may be empty for scanned pages).
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    images: list[str] = []
    texts: list[str] = []
    mat = fitz.Matrix(dpi / 72, dpi / 72)

    for page in doc:
        # Render page to image
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")
        images.append(base64.b64encode(img_bytes).decode("utf-8"))

        # Extract text layer (empty string for pure scanned pages)
        texts.append(page.get_text("text").strip())

    doc.close()
    return images, texts


def build_page_message_content(
    page_b64: str,
    page_text: str,
    prompt: str,
) -> list[dict]:
    """Build a multimodal content list for a LangChain HumanMessage.

    Includes the prompt text, the page image, and optionally
    the extracted text layer as supplementary context.
    """
    content: list[dict] = [
        {"type": "text", "text": prompt},
        {
            "type": "image_url",
            "image_url": f"data:image/png;base64,{page_b64}",
        },
    ]

    if page_text:
        content.append({
            "type": "text",
            "text": (
                "\n\n[Extracted text layer for reference — "
                "may be incomplete or misaligned]:\n"
                f"{page_text}"
            ),
        })

    return content
