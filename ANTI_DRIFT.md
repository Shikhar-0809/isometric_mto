# ANTI_DRIFT.md — Constraints for AI Coding Assistants

Paste this into every Cursor chat session. Non-negotiable rules.

---

## Project: Isometric Drawing → MTO Generator

**Stack:** Next.js 14 (App Router) + FastAPI + Gemini 2.5 Flash  
**Phase tracking:** Check IMPLEMENTATION_PLAN.md for current phase.

---

## Hard Rules

### Backend
- ALL business logic lives in `backend/app/services/`. Routers only call services.
- ALL data shapes are defined in `backend/app/models/mto.py` as Pydantic v2 models. Never invent ad-hoc dicts.
- `mock_pipeline.py` must ALWAYS return a valid `MTOResponse`. Never break this.
- Gemini calls are ONLY in `extractor.py`. No LLM calls anywhere else.
- Environment variables via `os.getenv()` only. No hardcoded values.
- All file I/O uses `bytes` — no temp files unless absolutely necessary.

### Frontend
- ALL API calls go through `frontend/lib/api.ts`. No raw fetch elsewhere.
- ALL types come from `frontend/lib/types.ts`. No inline `any` types.
- MTOResponse is stored in `sessionStorage` between pages. No URL params for large data.
- Every page has loading, error, and empty states. No blank screens.
- `NEXT_PUBLIC_API_URL` env var used for API base URL everywhere.

### Universal
- No secrets in source. Only `.env.example` with placeholder values.
- If you add a field to a Pydantic model, also add it to `lib/types.ts` in the same change.
- Check PROMPTS.md before modifying any Gemini prompt.
- `is_mock: true` must be visually distinct in the UI (orange badge).

---

## File Map (where things live)

```
backend/app/models/mto.py          ← Pydantic models (source of truth)
backend/app/services/pipeline.py   ← Orchestrator (calls preprocessor → extractor → postprocessor)
backend/app/services/preprocessor.py ← PDF/image normalization
backend/app/services/extractor.py  ← Gemini API calls (2 functions: pass1, pass2)
backend/app/services/postprocessor.py ← Merge, validate, derive gaskets/bolts, compute summary
backend/app/services/mock_pipeline.py ← Hardcoded realistic MTO, no API needed
backend/app/routers/mto.py         ← Routes only, no logic
backend/app/prompts/pass1_metadata.txt ← Pass 1 prompt (DO NOT MODIFY without updating PROMPTS.md)
backend/app/prompts/pass2_symbols.txt  ← Pass 2 prompt (DO NOT MODIFY without updating PROMPTS.md)

frontend/lib/types.ts              ← TypeScript interfaces (mirrors Pydantic models)
frontend/lib/api.ts                ← All fetch calls
frontend/app/page.tsx              ← Upload page
frontend/app/results/page.tsx      ← Results page
frontend/components/upload/        ← DropZone, UploadProgress
frontend/components/results/       ← MTOTable, SummaryCards, MetadataBlock, DrawingPreview, ExportButton
frontend/components/ui/            ← ErrorState, LoadingState, EmptyState
```

---

## MTO Domain Rules (must be enforced in postprocessor)

- PIPE → unit = "M", length_m required, quantity = 1
- All non-pipe items → unit = "EA" (or "SET" for bolts), length_m = null
- Bolt sets → unit = "SET", 1 per flanged joint
- Gaskets → unit = "EA", 1 per flanged joint
- Flanged joint count = (FLANGE item count) + (VALVE items with end_type=FLGD × 2)
- NPS always in inches as string: "6\"" not "6 inch" not "150" not "DN150"
- Lengths always in metres: convert if LLM returns mm or feet
- item_no is sequential starting from 1, assigned by postprocessor (not LLM)

---

## What NOT to do

- Do NOT add a database unless explicitly asked
- Do NOT add authentication
- Do NOT add Redux/Zustand — sessionStorage is enough
- Do NOT process multiple pages of a PDF — page 1 only
- Do NOT add Docker unless explicitly asked (bonus item, not MVP)
- Do NOT use `any` in TypeScript
- Do NOT call Gemini API in tests — use the mock pipeline
