from typing import Protocol


class PdfRenderer(Protocol):
    def render(self, html: str) -> bytes:
        """One HTML page as a PDF. Opens no address and no file that the page names.

        Raises `PdfEngineMissingError` on a computer without the engine.
        """
