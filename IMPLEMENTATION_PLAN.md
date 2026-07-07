# IMPLEMENTATION_PLAN.md — Build Order for Cursor

## RULE: Never skip a phase. Each phase must be working before moving to next.

---

## Phase 0 — Repo Setup (20 min)

```bash
mkdir isometric_mto && cd isometric_mto

# Backend
mkdir -p backend/app/{routers,services,models,prompts,schemas}
mkdir -p backend/tests
cd backend && python -m venv venv && source venv/bin/activate
pip install fastapi uvicorn python-multipart pydantic pillow pdf2image google-generativeai python-dotenv pytest httpx

# Frontend
cd ../
npx create-next-app@latest frontend --typescript --tailwind --app --no-src-dir --import-alias "@/*"
cd frontend && npm install zod
```

**requirements.txt:**
```
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
python-multipart>=0.0.9
pydantic>=2.7.0
pillow>=10.3.0
pdf2image>=1.17.0
google-generativeai>=0.7.0
python-dotenv>=1.0.0
pytest>=8.0.0
httpx>=0.27.0
```

---

## Phase 1 — Backend Models & Mock Pipeline (45 min)

### 1a. Pydantic Models
Create `backend/app/models/mto.py` with all models from ARCHITECTURE.md.  
Key: validate category, end_type, unit as Literals. Make length_m optional (only for PIPE).

### 1b. Mock Pipeline
Create `backend/app/services/mock_pipeline.py`.  
Return a hardcoded `MTOResponse` with:
- 1 PIPE item (12.45m, ASTM A106 Gr.B, SCH 40, 6")
- 2 FITTING items (90° LR Elbow x2, A234 WPB, BW)
- 2 FLANGE items (Weld-Neck, CL150)
- 1 VALVE item (Gate Valve, Flanged, CL150)
- 2 GASKET items (1 per flanged joint)
- 2 BOLT SET items (1 per flanged joint)
- Realistic summary totals
- `is_mock: True`

### 1c. FastAPI App + Health Endpoint
Create `backend/app/main.py`:
- FastAPI app with title, description
- CORS middleware (allow localhost:3000)
- Include router
- GET /api/health → { status: "ok", mock_mode: bool }

### 1d. Basic Router
Create `backend/app/routers/mto.py`:
- POST /api/extract → validate file (type + size) → call mock_pipeline → return MTOResponse
- GET /api/mto/{export_id}/csv → return CSV download (generate from in-memory store)
- In-memory store: `job_store: dict[str, MTOResponse] = {}`

**CHECKPOINT:** `uvicorn app.main:app --reload` → hit /api/health → /docs loads → POST /api/extract with any image returns mock MTO JSON.

---

## Phase 2 — Real AI Pipeline (90 min)

### 2a. Preprocessor
Create `backend/app/services/preprocessor.py`:

```python
def preprocess(file_bytes: bytes, content_type: str) -> bytes:
    """
    - If PDF: render page 1 to image using pdf2image (poppler)
    - Resize to max 2048px on longest side using Pillow
    - Convert to JPEG, quality=85
    - Return bytes
    """
```

Handle: PDF → PIL Image → resize → JPEG bytes. PNG/JPG → resize → JPEG bytes.

### 2b. Extractor
Create `backend/app/services/extractor.py`:

```python
import google.generativeai as genai

def extract_metadata_and_bom(image_bytes: bytes) -> dict:
    """Pass 1: title block + BOM table"""
    # Load prompt from backend/app/prompts/pass1_metadata.txt
    # Call Gemini with response_mime_type="application/json"
    # Return parsed dict

def extract_route_symbols(image_bytes: bytes) -> dict:
    """Pass 2: inline symbols from pipe route"""
    # Load prompt from backend/app/prompts/pass2_symbols.txt  
    # Call Gemini with response_mime_type="application/json"
    # Return parsed dict
```

**Gemini call pattern:**
```python
model = genai.GenerativeModel("gemini-2.5-flash")
response = model.generate_content(
    [prompt_text, {"mime_type": "image/jpeg", "data": image_bytes}],
    generation_config=genai.GenerationConfig(
        response_mime_type="application/json",
        temperature=0.1  # Low temp for structured extraction
    )
)
result = json.loads(response.text)
```

### 2c. Postprocessor
Create `backend/app/services/postprocessor.py`:

```python
def merge_and_validate(pass1: dict, pass2: dict) -> MTOResponse:
    """
    1. Start with Pass 1 items (BOM table — higher confidence on quantity)
    2. For each Pass 2 item not in Pass 1 (match on category + description): add it
    3. Normalize NPS: strip inch symbols, ensure consistent format
    4. Normalize lengths: ensure metres, not mm or feet
    5. Derive missing gaskets/bolts: count flanged joints → add 1 GASKET + 1 BOLT SET each
    6. Assign sequential item_no (1, 2, 3...)
    7. Validate entire list against MTOItem Pydantic model
    8. Compute MTOSummary totals
    9. Return MTOResponse
    """
```

**Flanged joint count logic:**
- Count FLANGE items → total_flanges
- Count VALVE items with end_type=FLGD → each adds 2 flanged connections
- Total flanged joints = total_flanges + (flanged_valve_count * 2)
- If GASKET count < flanged_joints → add missing gaskets
- If BOLT count < flanged_joints → add missing bolt sets

### 2d. Main Pipeline Orchestrator
Create `backend/app/services/pipeline.py`:

```python
import os

def run_pipeline(file_bytes: bytes, content_type: str) -> MTOResponse:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        from .mock_pipeline import get_mock_mto
        return get_mock_mto()
    
    start = time.time()
    image_bytes = preprocess(file_bytes, content_type)
    pass1 = extract_metadata_and_bom(image_bytes)
    pass2 = extract_route_symbols(image_bytes)
    result = merge_and_validate(pass1, pass2)
    result.processing_time_s = round(time.time() - start, 2)
    return result
```

Update router to call `run_pipeline` instead of mock.

**CHECKPOINT:** POST /api/extract with the sample drawing → real JSON with extracted items (may not be perfect — that's expected).

---

## Phase 3 — CSV Export (20 min)

In `routers/mto.py`:
- After pipeline runs: generate UUID → store `job_store[uuid] = mto_response`
- Return `export_id` in response
- GET /api/mto/{export_id}/csv:
  - Pull from job_store
  - Use Python `csv` module to write all items to StringIO
  - Return `StreamingResponse` with `Content-Disposition: attachment; filename=mto.csv`

CSV columns (in order): item_no, category, description, size_nps, schedule_rating, material_spec, end_type, quantity, unit, length_m, confidence, remarks

**CHECKPOINT:** POST → get export_id → GET /api/mto/{id}/csv → file downloads with correct headers.

---

## Phase 4 — Frontend: Upload Page (60 min)

### 4a. Root page (`app/page.tsx`)
- Clean upload UI — engineering aesthetic (dark bg, technical feel)
- `DropZone` component: accepts PNG/JPG/PDF, max 20MB, shows file type errors
- Client-side validation before API call
- On valid file: call POST /api/extract via `lib/api.ts`
- Show `LoadingState` while waiting (with processing message — "Analyzing drawing...", "Extracting components...", etc.)
- On success: `router.push('/results')` — store response in `sessionStorage` or pass via URL state
- On error: show `ErrorState` with message from API

### 4b. API client (`lib/api.ts`)
```typescript
export async function extractMTO(file: File): Promise<MTOResponse> {
  const formData = new FormData()
  formData.append('file', file)
  
  const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/extract`, {
    method: 'POST',
    body: formData,
  })
  
  if (!res.ok) {
    const err = await res.json()
    throw new Error(err.detail || 'Extraction failed')
  }
  
  return res.json()
}

export async function downloadCSV(exportId: string): Promise<void> {
  const url = `${process.env.NEXT_PUBLIC_API_URL}/api/mto/${exportId}/csv`
  window.open(url, '_blank')
}
```

**State management:** Use `sessionStorage` to pass MTOResponse from upload page to results page. No need for Zustand/Redux — this is simple enough.

**CHECKPOINT:** Drop a file → loading state shows → mock MTO returns → navigates to results page URL.

---

## Phase 5 — Frontend: Results Page (75 min)

### 5a. Results page (`app/results/page.tsx`)
- Read MTOResponse from sessionStorage on mount
- If no data: redirect back to upload page
- Layout: two-column — left = DrawingPreview, right = MTO content
- Mobile: stacked

### 5b. Components (build in this order):

**MetadataBlock.tsx**
- Show drawing_no, revision, line_number, nps, material_class, service
- Show `is_mock` badge if true (orange "MOCK DATA" chip)
- Engineering-style: monospace font, label-value pairs

**SummaryCards.tsx**
- Six cards: Total Pipe Length (m), Fittings, Flanges, Valves, Gaskets, Bolt Sets
- Clean grid layout, icon + number + label

**MTOTable.tsx**
- Full-width table with all MTOItem columns
- Sortable by category (group PIPE → FITTING → FLANGE → VALVE → GASKET → BOLT)
- Confidence column: color-coded (green ≥0.8, yellow 0.6-0.8, red <0.6), show as % or dash if null
- Sticky header
- Row hover highlight
- Empty state: "No items extracted"

**DrawingPreview.tsx**
- Show uploaded file as image (PNG/JPG: `<img>`, PDF: use iframe or object tag)
- Store file in sessionStorage as base64 or keep in memory state

**ExportButton.tsx**
- "Export CSV" button → calls `downloadCSV(exportId)`
- Show processing_time_s and is_mock status

**CHECKPOINT:** Full round-trip works — upload → results with real table, summary cards, metadata, CSV download.

---

## Phase 6 — Error Handling & Polish (30 min)

### Backend
- File type validation: raise 422 if not image/jpeg, image/png, application/pdf
- File size: raise 413 if > 20MB
- Gemini timeout: wrap in try/except, raise 500 with clean message
- Invalid JSON from Gemini: catch json.JSONDecodeError, log, raise 500

### Frontend
- Never show blank screen — every route has loading/error/empty state
- File rejected (wrong type/size): inline error below dropzone
- API error: full error state with "Try again" button
- Very long processing: show elapsed time counter

---

## Phase 7 — Tests (30 min)

### `tests/test_models.py`
```python
def test_mto_item_valid():
    item = MTOItem(item_no=1, category="PIPE", ...)
    assert item.unit == "M"

def test_mto_item_invalid_category():
    with pytest.raises(ValidationError):
        MTOItem(..., category="WIDGET")

def test_summary_computation():
    # Test postprocessor summary totals
```

### `tests/test_endpoints.py`
```python
def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200

def test_extract_mock(client):
    # Upload a small test image, no API key set → returns mock MTO
    with open("tests/fixtures/test_iso.jpg", "rb") as f:
        res = client.post("/api/extract", files={"file": ("test.jpg", f, "image/jpeg")})
    assert res.status_code == 200
    assert res.json()["is_mock"] == True

def test_extract_invalid_type(client):
    res = client.post("/api/extract", files={"file": ("test.txt", b"hello", "text/plain")})
    assert res.status_code == 422
```

### `tests/test_postprocessor.py`
- Test gasket/bolt derivation: 2 flanged valves → 4 gaskets, 4 bolt sets
- Test NPS normalization: `6"` → `6"`, `6 inch` → `6"`, `DN150` → handle gracefully

---

## Phase 8 — README (45 min)

Write the README in this exact order:
1. Project overview (2-3 sentences)
2. ASCII architecture diagram
3. Setup steps (exact commands, Python 3.11+, Node 18+)
4. Environment variables (.env.example walkthrough)
5. How the AI pipeline works (reference PROMPTS.md content)
6. Assumptions + known limitations (be honest — evaluators reward this)
7. What you'd improve with more time

---

## ANTI-DRIFT RULES (read before every Cursor session)

1. **Models first.** If you're writing a service and realize you need a new field, update `models/mto.py` first.
2. **Mock pipeline always works.** After every backend change, test with no API key.
3. **No business logic in routers.** Routers call services. Services do work.
4. **TypeScript types mirror Pydantic.** If you change a model, update `lib/types.ts` in the same session.
5. **No secrets ever.** Only `.env.example` in the repo.
6. **Test the CSV export** every time you change the MTO structure.
7. **Results page reads from sessionStorage only.** No prop drilling through URL params for large data.
