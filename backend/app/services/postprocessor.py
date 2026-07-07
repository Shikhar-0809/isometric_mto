import re
from typing import Any, Optional

from app.models.mto import DrawingMeta, MTOItem, MTOResponse, MTOSummary

EMPTY_DRAWING_META = {
    "drawing_no": "",
    "revision": "",
    "line_number": "",
    "nps": "",
    "material_class": "",
    "service": "",
}


def _parse_pass_result(value: Any) -> tuple[dict[str, Any], list[Any]]:
    if isinstance(value, list):
        return EMPTY_DRAWING_META, value
    if isinstance(value, dict):
        meta = value.get("drawing_meta") or value.get("title_block_metadata") or {}
        items = value.get("items") or value.get("bill_of_materials") or []
        if not isinstance(items, list):
            items = []
        if not isinstance(meta, dict):
            meta = EMPTY_DRAWING_META
        return meta, items
    return EMPTY_DRAWING_META, []


def _normalize_desc(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower().strip())


def _is_duplicate(existing: dict[str, Any], candidate: dict[str, Any]) -> bool:
    existing_category = str(existing.get("category", "")).upper().strip()
    candidate_category = str(candidate.get("category", "")).upper().strip()
    if existing_category != candidate_category:
        return False

    return _normalize_desc(str(existing.get("description", ""))) == _normalize_desc(
        str(candidate.get("description", ""))
    )


def _item_key(item: dict[str, Any]) -> tuple[str, str]:
    category = str(item.get("category", "")).upper().strip()
    description = _normalize_desc(str(item.get("description", "")))
    return category, description


def normalize_nps(nps: str) -> str:
    if not nps:
        return ""

    value = nps.strip()
    if value.upper().startswith("DN"):
        return value

    value = re.sub(r"\s*(inch|inches|in)\.?\s*$", "", value, flags=re.IGNORECASE)
    value = value.replace("''", "").replace('"', "").strip()

    if not value:
        return ""

    if re.match(r"^[\d./xX\-]+$", value):
        return f'{value}"'

    return value


def normalize_length_m(length_m: Any) -> Optional[float]:
    if length_m is None:
        return None

    try:
        length = float(length_m)
    except (TypeError, ValueError):
        return None

    if length <= 0:
        return None

    # Values above 50 are likely millimetres on typical isometrics.
    if length > 50:
        return round(length / 1000, 3)

    return round(length, 3)


def _string_field(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalize_size_nps(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return ""
    if isinstance(value, (int, float)):
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return normalize_nps(str(value))
    return normalize_nps(str(value).strip())


def _normalize_item(raw: dict[str, Any]) -> dict[str, Any]:
    category = str(raw.get("category") or "").upper().strip()
    end_type = raw.get("end_type")
    if end_type is None:
        end_type = ""
    end_type = str(end_type).upper().strip()
    if end_type not in {"BW", "SW", "THD", "FLGD", ""}:
        end_type = ""
    if category == "FLANGE" and end_type == "BW":
        end_type = "FLGD"

    unit = str(raw.get("unit", "EA")).upper().strip()
    if category == "PIPE":
        unit = "M"
    elif category == "GASKET":
        unit = "EA"
    elif category == "BOLT":
        unit = "SET"
    elif unit not in {"M", "EA", "SET"}:
        unit = "EA"

    quantity = raw.get("quantity", 1)
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        quantity = 1.0

    length_m = normalize_length_m(raw.get("length_m"))
    if category == "PIPE":
        quantity = 1.0
        unit = "M"
    else:
        length_m = None

    confidence = raw.get("confidence")
    if confidence is not None:
        try:
            confidence = float(confidence)
            confidence = max(0.0, min(1.0, confidence))
        except (TypeError, ValueError):
            confidence = None

    return {
        "category": category,
        "description": _string_field(raw.get("description")),
        "size_nps": _normalize_size_nps(raw.get("size_nps")),
        "schedule_rating": _string_field(raw.get("schedule_rating")),
        "material_spec": _string_field(raw.get("material_spec")),
        "end_type": end_type,
        "quantity": quantity,
        "unit": unit,
        "length_m": length_m,
        "confidence": confidence,
        "remarks": _string_field(raw.get("remarks")),
    }


def _count_flanged_joints(items: list[MTOItem]) -> int:
    total_flanges = sum(int(item.quantity) for item in items if item.category == "FLANGE")
    flanged_valves = sum(
        int(item.quantity) for item in items if item.category == "VALVE" and item.end_type == "FLGD"
    )
    return total_flanges + (flanged_valves * 2)


def _derive_gaskets_and_bolts(items: list[MTOItem], flanged_joints: int) -> list[MTOItem]:
    gasket_qty = sum(int(item.quantity) for item in items if item.category == "GASKET")
    bolt_qty = sum(int(item.quantity) for item in items if item.category == "BOLT")

    dominant_nps = next((item.size_nps for item in items if item.size_nps), "")
    dominant_rating = next((item.schedule_rating for item in items if item.schedule_rating), "CL150")

    if gasket_qty < flanged_joints:
        items.append(
            MTOItem(
                item_no=0,
                category="GASKET",
                description="Spiral Wound Gasket",
                size_nps=dominant_nps,
                schedule_rating=dominant_rating,
                material_spec="SS316/Graphite",
                end_type="",
                quantity=float(flanged_joints - gasket_qty),
                unit="EA",
                confidence=0.7,
                remarks="Derived: 1 per flanged joint",
            )
        )

    if bolt_qty < flanged_joints:
        items.append(
            MTOItem(
                item_no=0,
                category="BOLT",
                description="Stud Bolt Set with Nuts",
                size_nps=dominant_nps,
                schedule_rating=dominant_rating,
                material_spec="ASTM A193 B7 / A194 2H",
                end_type="",
                quantity=float(flanged_joints - bolt_qty),
                unit="SET",
                confidence=0.7,
                remarks="Derived: 1 per flanged joint",
            )
        )

    return items


def _count_field_welds(items: list[Any]) -> int:
    total = 0
    for item in items:
        if isinstance(item, dict):
            remarks = str(item.get("remarks", "")).lower()
        else:
            remarks = item.remarks.lower()
        if "field weld" in remarks or "fw" in remarks:
            total += 1
    return total


def _compute_summary(items: list[MTOItem]) -> MTOSummary:
    total_pipe_length_m = sum(
        item.length_m
        for item in items
        if item.category == "PIPE" and item.length_m is not None and item.length_m != 0.0
    )
    fittings = sum(int(item.quantity) for item in items if item.category == "FITTING")
    flanges = sum(int(item.quantity) for item in items if item.category == "FLANGE")
    valves = sum(int(item.quantity) for item in items if item.category == "VALVE")
    gaskets = sum(int(item.quantity) for item in items if item.category == "GASKET")
    bolt_sets = sum(int(item.quantity) for item in items if item.category == "BOLT")
    field_welds = _count_field_welds(items)

    return MTOSummary(
        total_pipe_length_m=round(total_pipe_length_m, 3),
        fittings=fittings,
        flanges=flanges,
        valves=valves,
        gaskets=gaskets,
        bolt_sets=bolt_sets,
        field_welds=field_welds,
    )


def merge_and_validate(pass1: Any, pass2: Any) -> MTOResponse:
    """
    1. Start with Pass 1 items (BOM table — higher confidence on quantity)
    2. For each Pass 2 item not in Pass 1 (match on category + description): add it
    3. Normalize NPS
    4. Normalize lengths
    5. Derive missing gaskets/bolts
    6. Assign sequential item_no
    7. Validate against MTOItem
    8. Compute MTOSummary totals
    9. Return MTOResponse
    """
    pass1_meta, pass1_items = _parse_pass_result(pass1)
    pass2_meta, pass2_items = _parse_pass_result(pass2)

    merged_raw: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()

    for raw in pass1_items:
        normalized = _normalize_item(raw)
        key = _item_key(normalized)
        merged_raw.append(normalized)
        seen_keys.add(key)

    for raw in pass2_items:
        normalized = _normalize_item(raw)
        if any(_is_duplicate(existing, normalized) for existing in merged_raw):
            continue
        merged_raw.append(normalized)

    validated_items = [MTOItem(item_no=0, **item) for item in merged_raw]

    flanged_joints = _count_flanged_joints(validated_items)
    validated_items = _derive_gaskets_and_bolts(validated_items, flanged_joints)

    validated_items = [
        item.model_copy(update={"item_no": index}) for index, item in enumerate(validated_items, start=1)
    ]

    field_welds = _count_field_welds(validated_items)

    meta_raw = pass1_meta or pass2_meta or EMPTY_DRAWING_META
    drawing_meta = DrawingMeta(
        drawing_no=str(meta_raw.get("drawing_no", "") or ""),
        revision=str(meta_raw.get("revision", "") or ""),
        line_number=str(meta_raw.get("line_number", "") or ""),
        nps=normalize_nps(str(meta_raw.get("nps", "") or "")),
        material_class=str(meta_raw.get("material_class", "") or ""),
        service=str(meta_raw.get("service", "") or ""),
    )

    summary = _compute_summary(validated_items).model_copy(update={"field_welds": field_welds})

    return MTOResponse(
        drawing_meta=drawing_meta,
        items=validated_items,
        summary=summary,
        is_mock=False,
        processing_time_s=0.0,
        export_id="",
    )
