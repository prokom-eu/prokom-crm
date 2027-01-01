from functools import cache
from pathlib import Path
from typing import Any

from apps.offers.application.errors import PdfEngineMissingError

_FONT = Path(__file__).parent / "fonts" / "Geist-Variable.woff2"
_FONT_ADDRESS = "prokom:geist"
_FONT_FACE = f"""
@font-face {{
  font-family: Geist; font-weight: 100 900; src: url({_FONT_ADDRESS}) format("woff2");
}}
"""


class WeasyPrintPdf:
    def render(self, html: str) -> bytes:
        engine, fetcher = _engine()
        fonts = engine.text.fonts.FontConfiguration()
        style = engine.CSS(string=_FONT_FACE, font_config=fonts, url_fetcher=fetcher)
        page = engine.HTML(string=html, url_fetcher=fetcher)
        made: bytes = page.write_pdf(stylesheets=[style], font_config=fonts)
        return made


@cache
def _engine() -> tuple[Any, Any]:
    """The library, and the only thing that a page may ask for: our font.

    why here and not at the top: without Pango the import itself fails, and the rest of the system
    has to start on such a computer too.
    """
    try:
        import weasyprint  # noqa: PLC0415 why: as above
        import weasyprint.text.fonts  # noqa: PLC0415 why: as above
        from weasyprint import urls  # noqa: PLC0415 why: as above
    except OSError as error:
        raise PdfEngineMissingError from error

    class OnlyOurFont(urls.URLFetcher):  # type: ignore[misc]  # why: the library has no types
        """What people write is escaped, so this is the second lock and not the first."""

        def fetch(self, url: str, headers: object = None) -> Any:  # noqa: ARG002 why: the library names it
            if url != _FONT_ADDRESS:
                # The engine leaves such a thing out and goes on.
                raise ValueError
            return urls.URLFetcherResponse(
                url, body=_FONT.read_bytes(), headers={"Content-Type": "font/woff2"}
            )

    return weasyprint, OnlyOurFont()
