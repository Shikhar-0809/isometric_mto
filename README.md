# Isometric MTO Generator

Upload a piping isometric drawing (PNG, JPG, or PDF) and receive a structured Material Take-Off (MTO): line items with category, size, material, quantity, and units, plus summary totals and CSV/Excel export (`GET /api/mto/{export_id}/csv` and `GET /api/mto/{export_id}/xlsx`). A multi-pass vision LLM pipeline reads the title block, BOM table, and route symbols; results are validated and normalized before display.

See `screenshots/` for example output and `samples/` for test drawings.

---

## Architecture

```
┌──────────┐     ┌─────────────────────┐     ┌─────────────────────┐
│ Browser  │────▶│  Next.js Frontend   │────▶│  FastAPI Backend    │
│          │◀────│  (App Router)         │◀────│  POST /api/extract  │
└──────────┘     │  sessionStorage     │     └──────────┬──────────┘
                 └─────────────────────┘                │
                                                        ▼
                                          ┌─────────────────────────────┐
                                          │  3-Tier AI Pipeline         │
                                          │                             │
                                          │  Tier 1: Gemini 2.5 Flash   │
                                          │     ↓ (on failure)          │
                                          │  Tier 2: OpenAI GPT-4o      │
                                          │     ↓ (on failure / no key) │
                                          │  Tier 3: Mock Fallback      │
                                          └─────────────────────────────┘
```

App Router was chosen for its native support for layouts, loading states, and React Server Components.

**API endpoint naming:** This project uses `POST /api/extract` (synchronous, returns MTO JSON directly) instead of `POST /api/upload` + `GET /api/mto/{job_id}` polling. The synchronous design is simpler and sufficient for a single-user assessment tool. The pipeline is a pure service function (`run_pipeline`), so wrapping it in background tasks later would not require changes to extraction logic.

---

## Setup

### Requirements

- **Python 3.11+**
- **Node.js 18+**
- **Poppler** — required by `pdf2image` for PDF → image conversion
  - macOS: `brew install poppler`
  - Ubuntu/Debian: `sudo apt-get install poppler-utils`
  - Windows: install [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases) and add the `bin` directory to `PATH`

### Backend

**1. Create virtual environment**
```bash
cd backend
python -m venv venv
```

**2. Activate virtual environment**

PowerShell (Windows):
```powershell
.\venv\Scripts\Activate.ps1
```

Terminal (macOS/Linux):
```bash
source venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Create .env file**

PowerShell (Windows):
```powershell
copy .env.example .env
```

Terminal (macOS/Linux):
```bash
cp .env.example .env
```

Then edit `backend/.env` and add your API keys (see Environment variables section below).

**5. Run the backend**
```bash
uvicorn app.main:app --reload --port 8000
```

Verify: open http://localhost:8000/api/health and http://localhost:8000/docs

### Frontend

**1. Install dependencies**
```bash
cd frontend
npm install
```

**2. Create environment file**

PowerShell (Windows):
```powershell
copy .env.local.example .env.local
```

Terminal (macOS/Linux):
```bash
cp .env.local.example .env.local
```

**3. Run the frontend**
```bash
npm run dev
```

Open http://localhost:3000

### Running both servers

Run backend and frontend in **separate terminal windows** — backend on port 8000, frontend on port 3000.

**PowerShell note:** Older PowerShell versions do not support `&&` to chain commands. Run each command on its own line, or use `;` as a separator.

### Tests

Ensure the virtual environment is still activated (see step 2 above) before running:
```bash
cd backend
python -m pytest tests/ -v
```

---

## Environment variables

Copy `backend/.env.example` to `backend/.env` and fill in values:

| Variable | Description |
|---|---|
| `GEMINI_API_KEY` | Primary AI provider. Free key from [aistudio.google.com](https://aistudio.google.com). |
| `OPENAI_API_KEY` | Fallback if Gemini fails or is unavailable. |
| `MAX_FILE_SIZE_MB` | Upload size limit. Default: `20`. |
| `ALLOWED_ORIGINS` | CORS origins for the frontend. Default: `http://localhost:3000`. |

Frontend (`frontend/.env.local`):

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_URL` | Backend base URL. Default: `http://localhost:8000`. |

**Mock mode:** Leave both `GEMINI_API_KEY` and `OPENAI_API_KEY` blank (or omit them). The app runs fully in mock mode — `GET /api/health` returns `"mock_mode": true`, and extractions return hardcoded sample data with `"is_mock": true`. No API calls are made.

If only `GEMINI_API_KEY` is set, Gemini is tried first; OpenAI is used only when Gemini throws. If both are set and both fail, the pipeline falls back to mock.

---

## How the AI pipeline works

This project uses **Gemini 2.5 Flash** as the primary vision LLM, with **OpenAI GPT-4o** as an automatic fallback and a mock pipeline as the final fallback when no API keys are set.

All business logic lives in `backend/app/services/`. Routers call services only; Gemini/OpenAI calls are confined to `extractor.py`.

```
Upload (bytes)
    │
    ▼
Preprocessor (preprocessor.py)
    │  PDF → selected page image (user chooses for multi-page PDFs) (pdf2image + Poppler)
    │  Resize to max 1024px on longest side
    │  Convert to JPEG, quality 75
    ▼
Pass 1a — Title block metadata (extractor.py → pass1a_metadata.txt)
    │  Gemini extracts drawing_no, revision, line_number, nps, etc.
    ▼
Pass 1b — BOM table (extractor.py → pass1b_bom.txt)
    │  Gemini extracts BOM table rows (merged with Pass 1a metadata)
    ▼
Pass 2a — Route fittings (extractor.py → pass2a_fittings.txt)
    │  Gemini extracts PIPE + FITTING symbols only (max ~20 items)
    ▼
Pass 2b — Route flanges/valves (extractor.py → pass2b_flanges.txt)
    │  Gemini extracts FLANGE, VALVE, GASKET, BOLT only (max ~20 items)
    │  Results merged: {"items": pass2a + pass2b}
    ▼
Postprocessor (postprocessor.py)
    │  Merge Pass 1 + Pass 2 (Pass 1 wins on duplicate category+description)
    │  Normalize NPS (inches), lengths (metres), units (PIPE→M, GASKET→EA, BOLT→SET)
    │  Derive missing gaskets/bolts from flanged joint count
    │  Assign sequential item_no, validate with Pydantic, compute summary
    ▼
MTOResponse JSON
```

**3-tier fallback (`pipeline.py`):**

1. **Gemini 2.5 Flash** — primary; runs Pass 1a + Pass 1b + Pass 2a + Pass 2b (4 Gemini calls per upload)
2. **OpenAI GPT-4o** — if Gemini fails and `OPENAI_API_KEY` is set; same pass structure
3. **Mock** — if no keys are set, or both providers fail; returns hardcoded realistic MTO

**Prompt strategy:** See [PROMPTS.md](./PROMPTS.md) for full prompt text and rationale. Two-pass extraction (BOM table + route symbols) is intentional: most isometrics include a printed BOM (high-confidence structured text), while route scanning catches gaps and validates quantities. Pass 2 is split into 2a/2b to reduce JSON truncation on dense drawings.

**Synchronous API design:** `POST /api/extract` blocks until the pipeline completes (typically 30–90 seconds). The frontend shows a loading state during this wait. Trade-offs:

- **Pros:** Simple router, no job polling, no persistence layer, easy to test and demo
- **Cons:** Long HTTP request; risk of frontend/proxy timeout on slow drawings; server holds the connection for the full pipeline duration

The pipeline function is stateless aside from storing the result in an in-memory `job_store` for CSV download. Moving to async jobs (`BackgroundTasks` + polling) would be a router/frontend change only.

---

## Assumptions and known limitations

- **Hand-drawn isos** degrade accuracy significantly. The pipeline assumes standard CAD/printed symbols and legible text.
- **Drawings without a BOM table** rely entirely on Pass 2 symbol detection, which is less reliable than reading a printed table.
- **Pipe length extraction** is unreliable when dimensions are handwritten, omitted, or use non-standard notation.
- **JSON truncation** can occur on dense drawings when the model hits output token limits. Pass 2 is split into 2a/2b to mitigate this; salvage logic in `extractor.py` attempts to recover truncated JSON arrays, but items after the truncation point are lost.
- **Gemini free tier** is limited (approximately 20 requests/day on the free tier). Each extraction uses 4 Gemini calls (Pass 1a + Pass 1b + Pass 2a + Pass 2b).
- **In-memory `job_store`** resets on server restart. CSV/Excel download links (`GET /api/mto/{export_id}/csv`, `GET /api/mto/{export_id}/xlsx`) expire when the backend process stops.
- **PDF preview** in the browser depends on the browser’s built-in PDF rendering (`<iframe>` / `<object>`).
- **Processing time** is typically 30–90 seconds depending on drawing complexity, API latency, and whether fallback tiers are hit.
- **NPS normalization** handles common formats (`6"`, `6 inch`, numeric-only) but may miss non-standard formats (e.g. proprietary sizing codes).
- **Multi-page PDFs are supported** — users select which page to extract.

---

## What I would improve with more time

- **Async job queue** — wrap `run_pipeline` in FastAPI `BackgroundTasks`; return `job_id` immediately; poll `GET /api/mto/{job_id}` to avoid frontend timeout on long extractions
- **OCR (Tesseract / PaddleOCR)** — extract BOM table text deterministically; use the LLM only for symbol recognition
- **Fine-tuned YOLO model** — train on annotated isometric symbols for reliable bounding-box detection instead of pure vision-LLM guessing
- **Persistent storage (SQLite)** — survive server restarts; retain export history
- **Confidence-weighted voting** — reconcile Pass 1 BOM rows vs Pass 2 symbols with weighted merging instead of simple dedup

---

## Docker (Optional — Already Implemented)

This is a working bonus feature included in this submission — not a suggestion for future work.

Requires Docker and Docker Compose installed.

Create `backend/.env` from `backend/.env.example` and add your API keys. **`backend/.env` must exist before running `docker-compose up --build`** — Compose loads it via `env_file`.
Then:

```bash
docker-compose up --build
```

Opens:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs

No Python, Node, or Poppler installation needed — everything is containerized.

---

## API Testing (Already Implemented — Bruno Collection)

This is a working bonus feature included in this submission — not a suggestion for future work.

A Bruno collection is included in `bruno/`. Install Bruno (https://www.usebruno.com/), open the `bruno/` folder as a collection, and run the requests. For CSV/Excel downloads, first run Extract MTO, copy the `export_id` from the response, and set it in the Local environment.
