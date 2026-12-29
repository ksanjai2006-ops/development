import os
import uuid
from pathlib import Path
from typing import Tuple
from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg", ".webp"}

ALLOWED_MIME_TYPES = {
    ".pdf": {"application/pdf"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
    ".txt": {"text/plain", "application/octet-stream"},
    ".png": {"image/png"},
    ".jpg": {"image/jpeg"},
    ".jpeg": {"image/jpeg"},
    ".webp": {"image/webp"},
}


def _verify_magic_bytes(ext: str, content: bytes) -> bool:
    """Perform lightweight magic-byte verification to prevent spoofed file extensions."""
    if not content:
        return False
    if ext == ".pdf":
        return content[:5] == b"%PDF-"
    if ext == ".docx":
        return content[:2] == b"PK"
    if ext == ".png":
        return content[:8] == b"\x89PNG\r\n\x1a\n"
    if ext in {".jpg", ".jpeg"}:
        return content[:3] == b"\xff\xd8\xff"
    if ext == ".webp":
        return content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if ext == ".txt":
        # Reject obvious binary/executable files (PE/ELF/Mach-O)
        if content[:2] == b"MZ" or content[:4] == b"\x7fELF":
            return False
        return True
    return False


async def save_validated_upload(file: UploadFile, user_id: str) -> Tuple[str, str, int, str]:
    """
    Validate file extension, MIME type, magic bytes, and size, then store safely
    under a UUID filename inside a per-user directory.
    Returns: (stored_filename, full_file_path, file_size, normalized_extension)
    """
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Filename is required.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, DOCX, TXT, PNG, JPG, WEBP.",
        )

    content_type = (file.content_type or "").lower()
    if content_type and content_type not in ALLOWED_MIME_TYPES[ext]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"MIME type '{content_type}' does not match extension '{ext}'.",
        )

    content = await file.read()
    file_size = len(content)
    if file_size == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if file_size > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    if not _verify_magic_bytes(ext, content):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File signature does not match its declared extension.",
        )

    user_dir = settings.upload_path / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    dest_path = user_dir / stored_filename

    with open(dest_path, "wb") as f:
        f.write(content)

    return stored_filename, str(dest_path), file_size, ext


def delete_stored_file(file_path: str) -> None:
    """Safely delete a stored file from disk if it exists."""
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except OSError:
        pass

