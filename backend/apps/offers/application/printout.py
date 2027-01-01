"""The printout as one HTML page. Turning it into a PDF is the work of `PdfRenderer`."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from django.template.backends.django import DjangoTemplates

from apps.offers.application.page import Brand, CustomerPage, PageLine, PageVariant
from apps.offers.application.qr import qr_of
from apps.offers.domain.content import Layout
from apps.offers.domain.pricing import Basis

_TEMPLATES = Path(__file__).parent.parent / "templates" / "offers"
# why: an engine of its own, so nobody can turn the escaping off in the settings by mistake.
_ENGINE = DjangoTemplates(
    {"NAME": "offers", "DIRS": [_TEMPLATES], "APP_DIRS": False, "OPTIONS": {"autoescape": True}}
)
# The light values of `frontend/src/shared/ui/tokens.css`: paper has no dark mode.
_COLORS = {
    Brand.TEAM: {"main": "#287835", "text": "#22682e", "soft": "#e4f0e6"},
    Brand.BUSINESS: {"main": "#2f5bd0", "text": "#294fb3", "soft": "#e4eaf9"},
    Brand.CLIENT: {"main": "#1367dc", "text": "#1053b2", "soft": "#e1edff"},
}
_MONTHS = [
    "stycznia",
    "lutego",
    "marca",
    "kwietnia",
    "maja",
    "czerwca",
    "lipca",
    "sierpnia",
    "września",
    "października",
    "listopada",
    "grudnia",
]
_SPACE = "\N{NO-BREAK SPACE}"


def printed(page: CustomerPage, *, is_draft: bool, address: str = "") -> str:
    """`is_draft` puts the word "Projekt" across every sheet. `address` opens the same offer."""
    values = {
        "page": page,
        "is_draft": is_draft,
        "code": qr_of(address) if address else None,
        "has_choice": page.has_summary and page.layout is Layout.COMPARISON,
        "colors": _COLORS[page.brand],
        "valid_until": in_words(page.valid_until),
        "price_is": "netto" if page.basis is Basis.NET else "brutto",
        "variants": [_variant(one) for one in page.variants],
    }
    return _ENGINE.get_template("printout.html").render(values)


def in_words(day: date) -> str:
    return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"


def zlotys(amount: Decimal) -> str:
    return f"{amount:,.2f}".replace(",", _SPACE).replace(".", ",") + f"{_SPACE}zł"


def plain(number: Decimal) -> str:
    """Without the zeros at the end: 2,5 and not 2,500."""
    text = f"{number:f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace(".", ",")


def _variant(variant: PageVariant) -> dict[str, object]:
    return {
        "name": variant.name,
        "lines": [_line(one) for one in variant.lines],
        "net": zlotys(variant.net),
        "vat": zlotys(variant.vat),
        "gross": zlotys(variant.gross),
        "by_rate": [
            {"rate": rate_of(one.vat_rate), "vat": zlotys(one.vat)} for one in variant.by_rate
        ],
    }


def _line(line: PageLine) -> dict[str, object]:
    return {
        "name": line.name,
        "description": line.description,
        "parameters": line.parameters,
        "is_text": line.value is None,
        "quantity": f"{plain(line.quantity)}{_SPACE}{line.unit}".strip() if line.quantity else "",
        "unit_price": "" if line.unit_price is None else zlotys(line.unit_price),
        "discount": f"{plain(line.discount_percent)}%" if line.discount_percent else "",
        "vat_rate": rate_of(line.vat_rate),
        "value": "" if line.value is None else zlotys(line.value),
    }


def rate_of(code: str) -> str:
    """`zw` and `np` are words, the others are numbers."""
    return f"{code}%" if code.isdigit() else code
