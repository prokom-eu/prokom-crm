"""KA6 of step 0.5: what a file is says its content, never the browser (docs/05 §9)."""

import pytest

from core.files.domain.media import FileTypeNotAllowedError, MediaType, media_type_of
from core.files.tests import samples


@pytest.mark.parametrize(
    ("name", "content", "expected"),
    [
        ("zdjecie.jpg", samples.JPEG, "image/jpeg"),
        ("zdjecie.JPEG", samples.JPEG, "image/jpeg"),
        ("zrzut.png", samples.PNG, "image/png"),
        ("rolety.webp", samples.WEBP, "image/webp"),
        ("IMG_0001.HEIC", samples.HEIC, "image/heic"),
        ("umowa v2.1.pdf", samples.PDF, "application/pdf"),
    ],
)
def test_type_comes_from_the_content(name: str, content: bytes, expected: str) -> None:
    assert media_type_of(name, content) == MediaType(expected)


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("zdjecie.jpg", samples.HTML),
        ("zdjecie.png", samples.SVG),
        ("zdjecie.svg", samples.XML_SVG),
        ("umowa.pdf", samples.EXE),
        ("umowa.pdf", samples.ZIP),
        ("zdjecie.webp", samples.AVI),
        ("zdjecie.heic", samples.MP4),
        ("pusty.pdf", b""),
        ("strona.html", samples.HTML),
        # a real type under a name that a computer would open as something else
        ("faktura.pdf.exe", samples.PDF),
        ("zdjecie.html", samples.JPEG),
        ("zdjecie.png", samples.JPEG),
        ("bez rozszerzenia", samples.PDF),
        (".pdf", samples.PDF),
        # the signature has to be the very beginning, or the file has two faces
        ("umowa.pdf", samples.HTML + samples.PDF),
        ("zdjecie.jpg", b" " + samples.JPEG),
    ],
)
def test_other_types_and_disguises_are_refused(name: str, content: bytes) -> None:
    with pytest.raises(FileTypeNotAllowedError):
        media_type_of(name, content)
