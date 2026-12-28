"""What a file is. The content decides; the name only has to agree with it (docs/05 §9)."""

from enum import StrEnum
from pathlib import PurePosixPath

from core.domain.errors import DomainError

# How much of the beginning is enough to know the type.
HEAD = 16


class FileTypeNotAllowedError(DomainError, code="file_type_not_allowed"):
    """Another type, or a name that promises something else than the content."""


class MediaType(StrEnum):
    JPEG = "image/jpeg"
    PNG = "image/png"
    WEBP = "image/webp"
    HEIC = "image/heic"
    PDF = "application/pdf"


_ENDINGS = {
    MediaType.JPEG: {".jpg", ".jpeg"},
    MediaType.PNG: {".png"},
    MediaType.WEBP: {".webp"},
    MediaType.HEIC: {".heic", ".heif"},
    MediaType.PDF: {".pdf"},
}
_HEIC_BRANDS = {b"heic", b"heix", b"heim", b"heis", b"mif1", b"msf1"}


def media_type_of(name: str, head: bytes) -> MediaType:
    found = _recognised(head[:HEAD])
    if found is None or PurePosixPath(name).suffix.lower() not in _ENDINGS[found]:
        raise FileTypeNotAllowedError
    return found


def _recognised(head: bytes) -> MediaType | None:
    if head.startswith(b"\xff\xd8\xff"):
        return MediaType.JPEG
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return MediaType.PNG
    if head.startswith(b"%PDF-"):
        return MediaType.PDF
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return MediaType.WEBP
    if head[4:8] == b"ftyp" and head[8:12] in _HEIC_BRANDS:
        return MediaType.HEIC
    return None
