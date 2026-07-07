from io import BytesIO

from pdf2image import convert_from_bytes, pdfinfo_from_bytes
from PIL import Image

MAX_DIMENSION = 1024
JPEG_QUALITY = 75


def get_pdf_page_count(file_bytes: bytes) -> int:
    """Return the number of pages in a PDF, or 1 for non-PDF input."""
    if not file_bytes.startswith(b"%PDF"):
        return 1

    try:
        info = pdfinfo_from_bytes(file_bytes)
        return int(info.get("Pages", 1))
    except Exception:
        return 1


def _resize(image: Image.Image) -> Image.Image:
    width, height = image.size
    longest = max(width, height)
    if longest <= MAX_DIMENSION:
        return image
    scale = MAX_DIMENSION / longest
    new_size = (int(width * scale), int(height * scale))
    return image.resize(new_size, Image.LANCZOS)


def _to_jpeg_bytes(image: Image.Image) -> bytes:
    if image.mode != "RGB":
        image = image.convert("RGB")
    output = BytesIO()
    image.save(output, format="JPEG", quality=JPEG_QUALITY)
    return output.getvalue()


def preprocess(file_bytes: bytes, content_type: str, page_number: int = 1) -> bytes:
    """
    - If PDF: render the requested page (1-indexed) to image using pdf2image
    - Resize to max 1024px on longest side using Pillow
    - Convert to JPEG, quality=75
    - Return bytes
    """
    if content_type == "application/pdf":
        total_pages = get_pdf_page_count(file_bytes)
        page = page_number if 1 <= page_number <= total_pages else 1
        images = convert_from_bytes(file_bytes, first_page=page, last_page=page)
        if not images:
            raise ValueError("PDF contains no renderable pages")
        image = images[0]
    else:
        image = Image.open(BytesIO(file_bytes))

    image = _resize(image)
    return _to_jpeg_bytes(image)
