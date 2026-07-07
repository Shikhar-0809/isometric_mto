from io import BytesIO

from pdf2image import convert_from_bytes
from PIL import Image

MAX_DIMENSION = 1024
JPEG_QUALITY = 75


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


def preprocess(file_bytes: bytes, content_type: str) -> bytes:
    """
    - If PDF: render page 1 to image using pdf2image
    - Resize to max 1024px on longest side using Pillow
    - Convert to JPEG, quality=75
    - Return bytes
    """
    if content_type == "application/pdf":
        images = convert_from_bytes(file_bytes, first_page=1, last_page=1)
        if not images:
            raise ValueError("PDF contains no renderable pages")
        image = images[0]
    else:
        image = Image.open(BytesIO(file_bytes))

    image = _resize(image)
    return _to_jpeg_bytes(image)
