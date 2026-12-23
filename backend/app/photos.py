"""Check and clean an uploaded photo."""
import io

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 8 * 1024 * 1024
MAX_SIDE = 1600


def clean_photo(data: bytes) -> bytes:
    """Return a resized JPEG. Saving it again drops hidden data such as GPS position."""
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Photos can be at most 8 MB")
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]))
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        output = io.BytesIO()
        image.convert("RGB").save(output, "JPEG", quality=82)
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "Upload a JPG, PNG or WebP photo")
    return output.getvalue()
