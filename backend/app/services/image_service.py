import io
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
PILLOW_FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
MAX_DIMENSION = 2048


class ImageValidationError(Exception):
    """Raised when an uploaded image fails validation."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _has_valid_signature(raw_bytes: bytes) -> bool:
    """Check magic bytes for JPEG, PNG, or WEBP."""
    if len(raw_bytes) < 12:
        return False
    # JPEG: FF D8 FF
    if raw_bytes[:3] == b"\xff\xd8\xff":
        return True
    # PNG: 89 50 4E 47 0D 0A 1A 0A
    if raw_bytes[:8] == b"\x89PNG\r\n\x1a\n":
        return True
    # WEBP: RIFF....WEBP
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return True
    return False


def validate_and_process_image(
    raw_bytes: bytes,
    filename: str | None,
    content_type: str | None,
    max_size_bytes: int,
) -> Tuple[bytes, str]:
    """
    Validate an uploaded image (extension, MIME, file signature, size, Pillow decode)
    and normalize/resize it in memory without storing it on disk.

    Returns:
        Tuple of (processed_image_bytes, normalized_mime_type)
    """
    if not raw_bytes:
        raise ImageValidationError("Uploaded image file is empty.", status_code=400)

    if len(raw_bytes) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise ImageValidationError(
            f"Image exceeds the maximum allowed size of {max_mb} MB.",
            status_code=413,
        )

    if filename:
        ext = Path(filename).suffix.lower()
        if ext and ext not in ALLOWED_EXTENSIONS:
            raise ImageValidationError(
                "Unsupported file extension. Allowed formats: JPG, JPEG, PNG, WEBP.",
                status_code=415,
            )

    if content_type:
        normalized_ct = content_type.split(";")[0].strip().lower()
        if normalized_ct not in ALLOWED_MIME_TYPES:
            raise ImageValidationError(
                "Unsupported MIME type. Allowed types: image/jpeg, image/png, image/webp.",
                status_code=415,
            )

    if not _has_valid_signature(raw_bytes):
        raise ImageValidationError(
            "Invalid image file signature. Please upload a valid JPG, PNG, or WEBP image.",
            status_code=400,
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
    except (UnidentifiedImageError, Exception) as exc:
        raise ImageValidationError(
            "Corrupted or invalid image content.",
            status_code=400,
        ) from exc

    # Re-open after verify() to process in memory
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            detected_format = (img.format or "").upper()
            if detected_format not in PILLOW_FORMAT_TO_MIME:
                raise ImageValidationError(
                    "Unsupported image format detected. Allowed formats: JPG, PNG, WEBP.",
                    status_code=415,
                )

            img = ImageOps.exif_transpose(img)

            # Resize down if larger than MAX_DIMENSION while keeping aspect ratio
            if max(img.size) > MAX_DIMENSION:
                img.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.Resampling.LANCZOS)

            output_buffer = io.BytesIO()
            if detected_format == "JPEG":
                if img.mode in ("RGBA", "LA", "P"):
                    img = img.convert("RGB")
                img.save(output_buffer, format="JPEG", quality=90, optimize=True)
                out_mime = "image/jpeg"
            elif detected_format == "PNG":
                img.save(output_buffer, format="PNG", optimize=True)
                out_mime = "image/png"
            else:  # WEBP
                img.save(output_buffer, format="WEBP", quality=90)
                out_mime = "image/webp"

            return output_buffer.getvalue(), out_mime
    except ImageValidationError:
        raise
    except Exception as exc:
        raise ImageValidationError(
            "Failed to process the uploaded image.",
            status_code=400,
        ) from exc
