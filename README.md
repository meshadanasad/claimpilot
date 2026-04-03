# ClaimPilot

AI-powered insurance claim document processing pipeline built with **FastAPI**, **LangGraph**, and **Google Gemini**.

## What It Does

ClaimPilot takes a PDF insurance claim document and:

1. **Classifies every page** into 9 document types (claim forms, ID documents, discharge summaries, bills, prescriptions, etc.)
2. **Extracts structured data** from identity documents, discharge summaries, and itemized bills using specialized AI agents
3. **Returns unified JSON** with all extracted information

## Architecture

```
POST /api/process (claim_id + PDF)
         │
         ▼
    ┌──────────┐
    │PDF Loader│  ← Renders pages to images + extracts text (PyMuPDF)
    └────┬─────┘
         │
         ▼
    ┌───────────┐
    │Segregator │  ← Classifies each page (Gemini Vision)
    └────┬──────┘
         │
    ┌────┼────────────────┐
    ▼    ▼                ▼
┌──────┐ ┌──────────┐ ┌──────────┐
│  ID  │ │Discharge │ │   Bill   │  ← 3 parallel extraction agents
│Agent │ │  Agent   │ │  Agent   │
└──┬───┘ └────┬─────┘ └────-┬────┘
   │          │             │
   └──────────┼─────────────┘
              ▼
        ┌───────────┐
        │Aggregator │  ← Merges into final JSON
        └───────────┘
```

## Tech Stack

- **FastAPI** — API framework
- **LangGraph** — Multi-agent orchestration (parallel fan-out/fan-in)
- **Google Gemini** (`gemini-2.0-flash`) — Vision + structured output
- **PyMuPDF** — PDF rendering and text extraction
- **LangChain** — LLM abstraction layer

## Setup

### 1. Clone & Install

```bash
cd claimpilot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and add your Google AI Studio API key
```

Get your API key from: https://aistudio.google.com/apikey

### 3. Run

```bash
uvicorn app.main:app --reload
```

### 4. Test

**Local Testing:**
```bash
curl -X POST http://localhost:8000/api/process \
  -F "claim_id=CLM-001" \
  -F "file=@final_image_protected.pdf"
```

**Live API (Render):**
```bash
curl -X POST https://claimpilot-0hai.onrender.com/api/process \
  -F "claim_id=CLM-001" \
  -F "file=@final_image_protected.pdf"
```

Or visit http://localhost:8000/docs for the interactive Swagger UI.

## API

### `POST /api/process`

**Input** (multipart form):
| Field | Type | Description |
|-------|------|-------------|
| `claim_id` | string | Unique claim identifier |
| `file` | PDF | Insurance claim PDF document |

**Output** (JSON):
```json
{
  "claim_id": "CLM-001",
  "document_classification": [
    {"page": 1, "type": "claim_forms", "confidence": 0.95},
    {"page": 2, "type": "identity_document", "confidence": 0.92}
  ],
  "identity_info": {
    "patient_name": "...",
    "date_of_birth": "YYYY-MM-DD",
    "id_number": "...",
    "policy_number": "...",
    "insurer_name": "..."
  },
  "discharge_summary": {
    "diagnosis": "...",
    "admission_date": "YYYY-MM-DD",
    "discharge_date": "YYYY-MM-DD",
    "physician_name": "...",
    "hospital_name": "..."
  },
  "itemized_bill": {
    "line_items": [
      {"description": "...", "amount": 1500.00}
    ],
    "total_amount": 76700.00
  }
}
```

Sections return `null` if no pages of that type are found.

### `GET /health`

Returns `{"status": "ok", "service": "ClaimPilot"}`.

## Document Types

The Segregator classifies pages into 9 types:

| Type | Description |
|------|-------------|
| `claim_forms` | Insurance claim application forms |
| `cheque_or_bank_details` | Cheque images, bank account details |
| `identity_document` | Government IDs (Aadhaar, PAN, passport) |
| `itemized_bill` | Hospital bills with line items |
| `discharge_summary` | Medical discharge reports |
| `prescription` | Doctor prescriptions |
| `investigation_report` | Lab/pathology reports |
| `cash_receipt` | Simple payment receipts |
| `other` | Anything else |

## Key Design Decisions

- **Vision-first**: Every page is rendered to an image regardless of text layer. Both image and text are sent to Gemini — the LLM decides what to trust. This handles scanned, text, and mixed PDFs uniformly.
- **Batched classification**: The Segregator processes all pages in a single LLM call.
- **Parallel extraction**: The 3 extraction agents run simultaneously via LangGraph's fan-out/fan-in pattern.
- **Graceful degradation**: Missing page types return `null` instead of errors.

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `GOOGLE_API_KEY` | — | Google AI Studio API key (required) |
| `GEMINI_MODEL` | `gemini-flash-latest` | Gemini model to use |
