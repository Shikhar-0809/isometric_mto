# ARCHITECTURE.md — Isometric MTO Generator

## Project Overview

Full-stack web application: upload a piping isometric drawing (PNG/JPG/PDF) → AI pipeline extracts a structured Material Take-Off (MTO) → display as a table with CSV export.

**Stack:** Next.js 14 (App Router) + FastAPI (Python 3.11+) + Gemini 2.5 Flash (Vision LLM)

---

## Directory Structure

```
isometric_mto/
├── frontend/                        # Next.js 14 (App Router)
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx                 # Upload page (root)
│   │   └── results/
│   │       └── page.tsx             # Results page (client component)
│   ├── components/
│   │   ├── upload/
│   │   │   ├── DropZone.tsx         # Drag-and-drop + file picker
│   │   │   └── UploadProgress.tsx   # Progress + loading state
│   │   ├── results/
│   │   │   ├── DrawingPreview.tsx   # Image/PDF preview panel
│   │   │   ├── MTOTable.tsx         # MTO data table
│   │   │   ├── SummaryCards.tsx     # Totals chips (pipe length, fittings, etc.)
│   │   │   ├── MetadataBlock.tsx    # Drawing metadata (line number, revision etc.)
│   │   │   └── ExportButton.tsx     # CSV download trigger
│   │   └── ui/
│   │       ├── ErrorState.tsx
│   │       ├── LoadingState.tsx
│   │       └── EmptyState.tsx
│   ├── lib/
│   │   ├── api.ts                   # API client (fetch wrappers)
│   │   └── types.ts                 # TypeScript types mirroring backend Pydantic models
│   ├── public/
│   └── .env.local.example
│
├── backend/                         # FastAPI (Python)
│   ├── app/
│   │   ├── main.py                  # FastAPI app, CORS, router registration
│   │   ├── routers/
│   │   │   └── mto.py               # POST /api/extract, GET /api/mto/{id}/csv, GET /api/health
│   │   ├── services/
│   │   │   ├── pipeline.py          # Orchestrates the full AI pipeline (entry point)
│   │   │   ├── preprocessor.py      # PDF→image, resize, normalize
│   │   │   ├── extractor.py         # Gemini API calls (multi-pass)
│   │   │   ├── postprocessor.py     # Pydantic validation, unit normalization, derivations
│   │   │   └── mock_pipeline.py     # Returns hardcoded mock MTO (no API key needed)
│   │   ├── models/
│   │   │   └── mto.py               # All Pydantic models (DrawingMeta, MTOItem, MTOResponse)
│   │   ├── prompts/
│   │   │   ├── pass1_metadata.txt   # Prompt: extract title block + BOM table
│   │   │   └── pass2_symbols.txt    # Prompt: extract inline symbols from route
│   │   └── schemas/
│   │       └── mto_schema.json      # JSON schema sent to Gemini structured output
│   ├── tests/
│   │   ├── test_models.py           # Pydantic model validation tests
│   │   ├── test_endpoints.py        # FastAPI endpoint happy-path + error tests
│   │   └── test_postprocessor.py    # Unit tests for derivation logic
│   ├── requirements.txt
│   └── .env.example
│
├── samples/                         # 1-2 test isometric drawings (small, public domain)
├── screenshots/                     # App screenshots for README
└── README.md
```

---

## API Contract

### Synchronous design (chosen for this assessment)

**Decision:** Single POST call returns the MTO directly. No job polling.  
**Trade-off:** Simpler code, but the frontend must handle a 10-40s wait gracefully (streaming loading state). Acceptable for a single-user assessment tool. Async refactor path is preserved — the pipeline is a pure service function, so wrapping it in `BackgroundTasks` later is a 2-3 hour change.

```
POST /api/extract
  Content-Type: multipart/form-data
  Body: file (PNG | JPG | PDF, max 20MB)
  
  Response 200:
  {
    "drawing_meta": { ... },
    "items": [ ... ],
    "summary": { ... },
    "is_mock": false,
    "processing_time_s": 14.2
  }

  Response 422: Pydantic validation error (bad file type/size)
  Response 500: { "detail": "Pipeline error: <message>" }

GET /api/mto/{export_id}/csv
  Returns: text/csv download
  (export_id is returned in the POST response for the CSV endpoint)

GET /api/health
  Response: { "status": "ok", "mock_mode": false }
```

---

## AI Pipeline: Multi-Pass Vision LLM

```
Upload
  │
  ▼
[Preprocessor]
  • If PDF → render page 1 to PNG (pdf2image / pypdfium2)
  • Resize to max 2048px on longest side (Pillow)
  • Convert to JPEG for smaller payload
  │
  ▼
[Pass 1 — Metadata + BOM Table Extraction]
  • Send image to Gemini 2.5 Flash
  • Prompt: "Extract the title block and BOM table from this isometric drawing"
  • Structured output: DrawingMeta + list of BOM items
  • Rationale: most real isos already have a printed BOM; reading it is more reliable
    than inferring from symbols
  │
  ▼
[Pass 2 — Inline Symbol Extraction from Route]  
  • Send same image to Gemini 2.5 Flash
  • Prompt: "Identify all piping components visible in the route (not the BOM table)"
  • Structured output: list of MTOItems with category + description + quantity
  • Rationale: catches items missing from or inconsistent with the printed BOM;
    validates Pass 1; also handles drawings that have no BOM table
  │
  ▼
[Postprocessor]
  • Merge Pass 1 + Pass 2 results (Pass 1 wins on conflicts; Pass 2 fills gaps)
  • Validate all items against Pydantic MTOItem model
  • Derive: gasket (1 per flanged joint) + bolt set (1 per flanged joint) if not present
  • Normalize: NPS in inches (strip " symbol), lengths in metres
  • Compute summary totals
  • Assign sequential item_no
  │
  ▼
[Serve] → MTOResponse JSON
```

### Mock fallback
If `GEMINI_API_KEY` is not set → `mock_pipeline.py` returns a hardcoded realistic MTO (labelled `"is_mock": true`). The app is fully navigable without a key.

---

## Pydantic Models (backend/app/models/mto.py)

```python
class DrawingMeta(BaseModel):
    drawing_no: str
    revision: str
    line_number: str
    nps: str
    material_class: str
    service: str

class MTOItem(BaseModel):
    item_no: int
    category: Literal["PIPE", "FITTING", "FLANGE", "VALVE", "GASKET", "BOLT", "SUPPORT"]
    description: str
    size_nps: str
    schedule_rating: str
    material_spec: str
    end_type: Literal["BW", "SW", "THD", "FLGD", ""]
    quantity: float
    unit: Literal["M", "EA", "SET"]
    length_m: Optional[float] = None   # PIPE only
    confidence: Optional[float] = None # 0.0–1.0
    remarks: str = ""

class MTOSummary(BaseModel):
    total_pipe_length_m: float
    fittings: int
    flanges: int
    valves: int
    gaskets: int
    bolt_sets: int
    field_welds: int

class MTOResponse(BaseModel):
    drawing_meta: DrawingMeta
    items: List[MTOItem]
    summary: MTOSummary
    is_mock: bool = False
    processing_time_s: float
    export_id: str  # UUID for CSV download
```

---

## TypeScript Types (frontend/lib/types.ts)

Mirror the Pydantic models exactly. Use `z.infer` with Zod for runtime validation of API responses.

```typescript
export type MTOCategory = "PIPE" | "FITTING" | "FLANGE" | "VALVE" | "GASKET" | "BOLT" | "SUPPORT"
export type EndType = "BW" | "SW" | "THD" | "FLGD" | ""
export type Unit = "M" | "EA" | "SET"

export interface MTOItem {
  item_no: number
  category: MTOCategory
  description: string
  size_nps: string
  schedule_rating: string
  material_spec: string
  end_type: EndType
  quantity: number
  unit: Unit
  length_m?: number
  confidence?: number
  remarks: string
}

export interface DrawingMeta {
  drawing_no: string
  revision: string
  line_number: string
  nps: string
  material_class: string
  service: string
}

export interface MTOSummary {
  total_pipe_length_m: number
  fittings: number
  flanges: number
  valves: number
  gaskets: number
  bolt_sets: number
  field_welds: number
}

export interface MTOResponse {
  drawing_meta: DrawingMeta
  items: MTOItem[]
  summary: MTOSummary
  is_mock: boolean
  processing_time_s: number
  export_id: string
}
```

---

## Environment Variables

```bash
# backend/.env.example
GEMINI_API_KEY=           # Leave blank to run in mock mode
MAX_FILE_SIZE_MB=20
ALLOWED_ORIGINS=http://localhost:3000

# frontend/.env.local.example
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## Key Design Decisions & Trade-offs

| Decision | Choice | Rationale |
|---|---|---|
| API style | Synchronous POST | Simpler; async refactor is ~3hrs and non-blocking for now |
| App Router vs Pages | App Router | Modern standard; RSC for metadata panel, client components for interactive table |
| AI provider | Gemini 2.5 Flash | Free tier sufficient; native structured output (JSON schema) |
| Pipeline passes | 2-pass | BOM table extraction + symbol route extraction; merge increases accuracy |
| PDF handling | Render page 1 only | Scope is one iso per upload; multi-page is a bonus |
| Storage | In-memory dict | No DB needed; export_id maps UUID → MTOResponse in memory |
| Styling | Tailwind CSS | Fast, evaluator-familiar, works great with App Router |

---

## Async Refactor Path (if time allows after MVP)

1. Add `job_store: dict[str, JobRecord]` in `main.py` (or use SQLite)
2. Change POST `/api/extract` to: accept file → save to temp → return `{ job_id }` → fire `BackgroundTasks.add_task(run_pipeline, job_id, file_path)`
3. Add GET `/api/mto/{job_id}` → returns `{ status: "pending" | "done" | "error", result?: MTOResponse }`
4. Change frontend: upload → poll every 2s → render when status == "done"

The service layer (`pipeline.py`) requires **zero changes** — only the router and frontend change.
