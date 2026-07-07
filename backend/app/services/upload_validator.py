import os

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "application/pdf"}


class UploadValidationError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail


def validate_upload(content_type: str, file_size: int) -> None:
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise UploadValidationError(
            status_code=422,
            detail="Invalid file type. Allowed types: image/jpeg, image/png, application/pdf.",
        )

    max_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "20"))
    max_bytes = max_size_mb * 1024 * 1024
    if file_size > max_bytes:
        raise UploadValidationError(
            status_code=413,
            detail=f"File too large. Maximum allowed size is {max_size_mb}MB.",
        )
