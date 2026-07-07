import csv
import io

from app.models.mto import MTOItem, MTOResponse

CSV_COLUMNS = [
    "item_no",
    "category",
    "description",
    "size_nps",
    "schedule_rating",
    "material_spec",
    "end_type",
    "quantity",
    "unit",
    "length_m",
    "confidence",
    "remarks",
]


def _item_to_row(item: MTOItem) -> dict[str, object]:
    row = item.model_dump(include=set(CSV_COLUMNS))
    size_nps = str(row.get("size_nps", ""))
    row["size_nps"] = size_nps.replace("\\", "").replace('""', '"')
    if row["length_m"] is None:
        row["length_m"] = ""
    if row["confidence"] is None:
        row["confidence"] = ""
    return row


def generate_csv(mto: MTOResponse) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for item in mto.items:
        writer.writerow(_item_to_row(item))
    return output.getvalue()
