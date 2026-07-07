from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from app.models.mto import MTOResponse


def generate_excel(mto: MTOResponse) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "MTO"

    headers = [
        "#",
        "Category",
        "Description",
        "NPS",
        "Schedule",
        "Material",
        "End Type",
        "Qty",
        "Unit",
        "Length (m)",
        "Confidence",
        "Remarks",
    ]
    header_fill = PatternFill("solid", fgColor="1e293b")
    header_font = Font(bold=True, color="FFFFFF")

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for row_idx, item in enumerate(mto.items, 2):
        size_nps = str(item.size_nps).replace("\\", "").replace('""', '"')
        ws.cell(row=row_idx, column=1, value=item.item_no)
        ws.cell(row=row_idx, column=2, value=item.category)
        ws.cell(row=row_idx, column=3, value=item.description)
        ws.cell(row=row_idx, column=4, value=size_nps)
        ws.cell(row=row_idx, column=5, value=item.schedule_rating)
        ws.cell(row=row_idx, column=6, value=item.material_spec)
        ws.cell(row=row_idx, column=7, value=item.end_type)
        ws.cell(row=row_idx, column=8, value=item.quantity)
        ws.cell(row=row_idx, column=9, value=item.unit)
        ws.cell(row=row_idx, column=10, value=item.length_m)
        ws.cell(
            row=row_idx,
            column=11,
            value=round(item.confidence, 2) if item.confidence is not None else None,
        )
        ws.cell(row=row_idx, column=12, value=item.remarks)

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=0)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    ws2 = wb.create_sheet("Summary")
    ws2.append(["Metric", "Value"])
    ws2.append(["Total Pipe Length (m)", mto.summary.total_pipe_length_m])
    ws2.append(["Fittings", mto.summary.fittings])
    ws2.append(["Flanges", mto.summary.flanges])
    ws2.append(["Valves", mto.summary.valves])
    ws2.append(["Gaskets", mto.summary.gaskets])
    ws2.append(["Bolt Sets", mto.summary.bolt_sets])
    ws2.append(["Field Welds", mto.summary.field_welds])
    ws2.append(["Provider", mto.provider])
    ws2.append(["Processing Time (s)", mto.processing_time_s])

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
