from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.enums import DocumentType


# ── Segregator Output ──

class PageClassificationResult(BaseModel):
    """Structured output schema for a single page classification."""
    doc_type: DocumentType = Field(description="The document type classification for this page")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")
    reasoning: str = Field(description="Brief one-line explanation for the classification")


class BatchClassificationResult(BaseModel):
    """Structured output for the entire PDF — all pages classified in one call."""
    pages: list[PageClassificationResult] = Field(
        description="Classification results, one entry per page, in page order."
    )


# ── ID Extraction Output ──

class IdentityInfo(BaseModel):
    """Extracted identity document information."""
    patient_name: str | None = Field(None, description="Full name of the patient / policy holder")
    date_of_birth: str | None = Field(None, description="Date of birth in YYYY-MM-DD format")
    id_number: str | None = Field(None, description="Government ID number (Aadhaar, PAN, etc.)")
    policy_number: str | None = Field(None, description="Insurance policy number")
    insurer_name: str | None = Field(None, description="Name of the insurance company")


# ── Discharge Summary Extraction Output ──

class DischargeSummaryInfo(BaseModel):
    """Extracted discharge summary information."""
    diagnosis: str | None = Field(None, description="Primary diagnosis or reason for admission")
    admission_date: str | None = Field(None, description="Date of admission in YYYY-MM-DD format")
    discharge_date: str | None = Field(None, description="Date of discharge in YYYY-MM-DD format")
    physician_name: str | None = Field(None, description="Name of the attending / discharging physician")
    hospital_name: str | None = Field(None, description="Name of the hospital")


# ── Itemized Bill Extraction Output ──

class BillLineItem(BaseModel):
    """A single line item from an itemized hospital bill."""
    description: str = Field(description="Description of the charge (procedure, medicine, room, etc.)")
    amount: float = Field(description="Amount in the local currency")


class ItemizedBillInfo(BaseModel):
    """Extracted itemized bill information."""
    line_items: list[BillLineItem] = Field(default_factory=list, description="List of individual charges")
    total_amount: float | None = Field(None, description="Total bill amount")


# ── Final API Response ──

class PageClassificationResponse(BaseModel):
    page: int
    type: str
    confidence: float


class ProcessingResponse(BaseModel):
    """The final JSON returned by POST /api/process."""
    claim_id: str
    document_classification: list[PageClassificationResponse]
    identity_info: IdentityInfo | None = None
    discharge_summary: DischargeSummaryInfo | None = None
    itemized_bill: ItemizedBillInfo | None = None
