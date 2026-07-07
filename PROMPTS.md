# PROMPTS.md — AI Extraction Prompts & JSON Schema

These are the exact prompts sent to Gemini 2.5 Flash. They live in `backend/app/prompts/`.  
**This file is part of the deliverable** — evaluators will read it.

Each Gemini call uses structured output: `response_mime_type="application/json"` plus `response_schema=MTO_SCHEMA` in `GenerateContentConfig`, where `MTO_SCHEMA` is loaded once at module level from `backend/app/schemas/mto_schema.json`.

---

## Pass 1a: Title Block Metadata

**File:** `backend/app/prompts/pass1a_metadata.txt`

```
You are an expert piping engineer analyzing a piping isometric drawing.

Extract ONLY the title block metadata fields (drawing_no, revision, line_number, nps, material_class, service).
Do NOT extract any BOM table items.

TITLE BLOCK METADATA (usually bottom-right or top-right corner):
- drawing_no: the drawing or document number
- revision: revision letter or number (e.g. "A", "2", "0")
- line_number: the full pipeline identifier (e.g. "6\"-P-1501-A1A-IH")
- nps: nominal pipe size in inches, extracted from the line number or drawing (e.g. "6\"")
- material_class: the piping class/spec code (e.g. "A1A", "CS300")
- service: service description or code (e.g. "Process", "Utility Water", "P")

IMPORTANT RULES:
- If a field is not readable or absent, use an empty string, not null.
- Do NOT invent data. If you cannot read the title block, return empty strings for those fields.
- Do NOT extract BOM table rows or route symbols.

Return ONLY valid JSON matching the provided schema. No prose, no markdown, no explanation.

Return JSON with only the drawing_meta object.
Be concise. Maximum 10 fields.
```

---

## Pass 1b: BOM Table Extraction

**File:** `backend/app/prompts/pass1b_bom.txt`

```
You are an expert piping engineer analyzing a piping isometric drawing.

Extract ONLY the Bill of Materials table rows. Maximum 15 items.
For each item return ONLY these fields: category, description, size_nps, schedule_rating, material_spec, end_type, quantity, unit, length_m, confidence, remarks.
Omit null fields entirely. No prose. JSON only.

Do NOT extract title block metadata.

IMPORTANT RULES:
- category: one of PIPE, FITTING, FLANGE, VALVE, GASKET, BOLT, SUPPORT
- Pipe is quantified by total length in METRES (not count). Unit = "M".
- All other items are counted as discrete items. Unit = "EA" or "SET".
- If the BOM table does not exist or is not readable, return an empty items array.
- Use correct ASME/ASTM vocabulary: "Elbow 90 Deg LR, BW, ASME B16.9" not "90 degree elbow".
- If a field is not readable or absent, use an empty string, not null.
- Do NOT invent data. Only extract rows visible in the BOM table.

Return JSON with only an items array.
```

Pass 1a and Pass 1b results are merged in `extractor.py` into `{"drawing_meta": ..., "items": ...}`.

---

## Pass 2a: Route Fittings + Pipe

**File:** `backend/app/prompts/pass2a_fittings.txt`

```
You are an expert piping engineer analyzing a piping isometric drawing.

Your task is to identify PIPE segments and FITTING items visible in the PIPE ROUTE (the main drawing area, NOT the BOM table if one exists).

Focus ONLY on: PIPE segments and FITTING items (elbows, tees, reducers, caps).
Do NOT extract flanges, valves, gaskets, or bolts.

Look for these specific symbols:
- ELBOWS: sharp direction changes in the pipe route (90° or 45°, long radius or short radius)
- TEES: a branch line joining the main run (equal tee or reducing tee)
- REDUCERS: trapezoid symbol where the pipe changes diameter (concentric or eccentric)
- CAPS: closed end on a pipe terminus
- PIPE SEGMENTS: straight sections between components

For each component found, provide:
- category: PIPE or FITTING
- description: full engineering description using ASME vocabulary
- size_nps: nominal pipe size in inches
- schedule_rating: from the drawing context or line number spec
- material_spec: infer from line number material class if visible
- end_type: BW for most fittings, SW for socket-weld, THD for threaded
- quantity: count of that component type visible in the route
- unit: M for pipe, EA for fittings
- length_m: estimated total pipe length in metres for PIPE items, null otherwise
- confidence: 0.0-1.0
- remarks: "field weld" if marked FW, otherwise empty string

IMPORTANT RULES:
- Do NOT duplicate items already in the BOM table.
- If a component is ambiguous, include it with low confidence rather than omitting it.
- Only report what you can actually see. Do not invent components.

Return ONLY valid JSON matching the provided schema. No prose, no markdown, no explanation.

Be concise. Omit null fields. Maximum 20 items.
```

---

## Pass 2b: Route Flanges, Valves, Gaskets, Bolts

**File:** `backend/app/prompts/pass2b_flanges.txt`

```
You are an expert piping engineer analyzing a piping isometric drawing.

Your task is to identify FLANGE, VALVE, GASKET, and BOLT items visible in the PIPE ROUTE (the main drawing area, NOT the BOM table if one exists).

Focus ONLY on: FLANGE, VALVE, GASKET, and BOLT items.
Do NOT extract pipe or fittings.

Look for these specific symbols:
- FLANGES: short perpendicular tick mark(s) on the pipe run (weld-neck, slip-on, blind, socket-weld)
- VALVES: bowtie symbol (two triangles meeting at a point)
  - Gate valve: plain bowtie
  - Globe valve: bowtie with solid dot at center
  - Check valve: bowtie with directional arrow/flap
  - Ball valve: bowtie with circle
  - Butterfly valve: bowtie with elongated symbol

For each component found, provide:
- category: FLANGE, VALVE, GASKET, or BOLT
- description: full engineering description using ASME vocabulary
- size_nps: nominal pipe size in inches
- schedule_rating: from the drawing context or line number spec
- material_spec: infer from line number material class if visible
- end_type: FLGD for flanged items, SW for socket-weld, THD for threaded
- quantity: count of that component type visible in the route
- unit: EA for flanges and valves, SET for bolts/gaskets
- length_m: null
- confidence: 0.0-1.0
- remarks: "field weld" if marked FW, otherwise empty string

IMPORTANT RULES:
- For every flanged valve: add 2 gaskets and 2 bolt sets.
- For every flange: add 1 gasket and 1 bolt set.
- If you cannot distinguish the valve type, call it "Valve, Flanged" and set confidence = 0.5.
- Do NOT duplicate items already in the BOM table.
- If a component is ambiguous, include it with low confidence rather than omitting it.
- Only report what you can actually see. Do not invent components.

Return ONLY valid JSON matching the provided schema. No prose, no markdown, no explanation.

Be concise. Omit null fields. Maximum 20 items.
```

Pass 2a and Pass 2b results are merged into `{"items": pass2a + pass2b}`.

---

## JSON Schema (passed via `response_schema`)

**File:** `backend/app/schemas/mto_schema.json`

Loaded once in `backend/app/services/extractor.py`:

```python
_SCHEMA_PATH = Path(__file__).parent.parent / "schemas" / "mto_schema.json"
with open(_SCHEMA_PATH) as f:
    MTO_SCHEMA = json.load(f)
```

Passed to every Gemini call:

```python
config=types.GenerateContentConfig(
    response_mime_type="application/json",
    response_schema=MTO_SCHEMA,
    temperature=0.1,
    max_output_tokens=8192,
)
```

Schema contents:

```json
{
  "type": "object",
  "properties": {
    "drawing_meta": {
      "type": "object",
      "properties": {
        "drawing_no":     { "type": "string" },
        "revision":       { "type": "string" },
        "line_number":    { "type": "string" },
        "nps":            { "type": "string" },
        "material_class": { "type": "string" },
        "service":        { "type": "string" }
      },
      "required": ["drawing_no", "revision", "line_number", "nps", "material_class", "service"]
    },
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "category":        { "type": "string", "enum": ["PIPE","FITTING","FLANGE","VALVE","GASKET","BOLT","SUPPORT"] },
          "description":     { "type": "string" },
          "size_nps":        { "type": "string" },
          "schedule_rating": { "type": "string" },
          "material_spec":   { "type": "string" },
          "end_type":        { "type": "string", "enum": ["BW","SW","THD","FLGD",""] },
          "quantity":        { "type": "number" },
          "unit":            { "type": "string", "enum": ["M","EA","SET"] },
          "length_m":        { "type": ["number", "null"] },
          "confidence":      { "type": ["number", "null"], "minimum": 0, "maximum": 1 },
          "remarks":         { "type": "string" }
        },
        "required": ["category","description","size_nps","schedule_rating","material_spec","end_type","quantity","unit"]
      }
    }
  },
  "required": ["drawing_meta", "items"]
}
```

---

## Prompt Engineering Rationale (for README)

**Why two passes?**
Most real isometric drawings already contain a printed BOM table. Pass 1 reads this table directly — this is high-confidence extraction because it's reading structured text. Pass 2 then scans the route diagram as a cross-check and to catch items missing or wrong in the printed BOM. The postprocessor merges both, with Pass 1 winning on quantity conflicts but Pass 2 filling gaps.

**Why split Pass 1 and Pass 2 into sub-passes?**
Pass 1 is split into 1a (metadata) and 1b (BOM rows) to keep each response small and focused. Pass 2 is split into 2a (pipe/fittings) and 2b (flanges/valves/gaskets/bolts) to reduce JSON truncation on dense drawings. Each upload makes 4 Gemini calls: 1a + 1b + 2a + 2b.

**Why structured output / JSON schema?**
Gemini's `response_mime_type="application/json"` + `response_schema` (set via `GenerateContentConfig.response_schema`) eliminates fragile regex parsing. The model is constrained to emit only valid JSON matching the schema. This is non-negotiable for production reliability.

**Where the pipeline will fail (honest assessment):**
- Hand-drawn or low-resolution isos: symbol recognition degrades significantly
- Rotated or skewed text in title blocks: metadata extraction becomes unreliable
- Dense drawings with overlapping annotations: counting errors are common
- Non-standard symbol conventions: some companies use proprietary symbols
- Complex branch lines and spool breaks: Gemini may miscount elbows on busy drawings

**What we would do with more time:**
1. OCR the BOM table first (Tesseract/PaddleOCR) for text extraction, use LLM only for symbol recognition
2. Fine-tune a small YOLO model on annotated iso symbols for reliable bounding-box detection
3. Reconcile detected symbols against extracted BOM table using a rules-based engine
4. Confidence-weighted voting between OCR and LLM outputs
