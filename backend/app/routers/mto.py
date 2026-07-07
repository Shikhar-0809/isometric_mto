import uuid

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response, StreamingResponse

from app.models.mto import MTOResponse
from app.services.csv_export import generate_csv
from app.services.excel_export import generate_excel
from app.services.pipeline import run_pipeline
from app.services.upload_validator import UploadValidationError, validate_upload

router = APIRouter()


@router.post("/extract", response_model=MTOResponse)
async def extract_mto(request: Request, file: UploadFile = File(...)) -> MTOResponse:
    content = await file.read()
    content_type = file.content_type or ""

    try:
        validate_upload(content_type, len(content))
    except UploadValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    try:
        result = run_pipeline(content, content_type)
    except TimeoutError as e:
        raise HTTPException(status_code=504, detail=f"Pipeline error: {e}") from e
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}") from e

    export_id = str(uuid.uuid4())
    result = result.model_copy(update={"export_id": export_id})
    request.app.state.job_store[export_id] = result
    return result


@router.get("/mto/{export_id}/csv")
async def download_csv(request: Request, export_id: str) -> StreamingResponse:
    mto = request.app.state.job_store.get(export_id)
    if mto is None:
        raise HTTPException(status_code=404, detail="Export not found.")

    csv_content = generate_csv(mto)
    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=mto.csv"},
    )


@router.get("/mto/{export_id}/xlsx")
async def download_excel(request: Request, export_id: str) -> Response:
    mto = request.app.state.job_store.get(export_id)
    if mto is None:
        raise HTTPException(status_code=404, detail="Export not found.")

    excel_bytes = generate_excel(mto)
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=mto.xlsx"},
    )
