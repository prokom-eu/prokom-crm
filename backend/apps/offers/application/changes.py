"""Is it still the offer that was approved? (KA 6 of step 1.15)"""

from collections.abc import Iterable
from typing import Any
from uuid import UUID

from apps.offers.application.content import BuiltVariant
from apps.offers.domain.approval import Change
from apps.offers.models import OfferLine, OfferVersion

OF_PAGE = {
    "layout": Change.PAGE,
    "blocks": Change.PAGE,
    "issuer_id": Change.PAGE,
    "intro": Change.PAGE,
    "cheaper_way": Change.PAGE,
    "terms": Change.TERMS,
    "valid_until": Change.VALIDITY,
    "basis": Change.PRICES,
}
OF_LINE = {
    "position": Change.LINES,
    "kind": Change.LINES,
    "catalog_id": Change.LINES,
    "name": Change.LINES,
    "description": Change.LINES,
    "parameters": Change.LINES,
    "unit": Change.LINES,
    "quantity": Change.LINES,
    "unit_price": Change.PRICES,
    "entered_as": Change.PRICES,
    "vat_rate": Change.PRICES,
    "discount_percent": Change.DISCOUNT,
    "purchase_net": Change.COSTS,
    "purchase_valid_to": Change.COSTS,
    "supplier": Change.COSTS,
}

type Content = tuple[dict[str, Any], dict[UUID, dict[str, Any]], list[Any]]


def content_of(version: OfferVersion, variants: Iterable[BuiltVariant]) -> Content:
    """Values as they are now, so a later change of the same objects does not reach them."""
    built = list(variants)
    return (
        {name: getattr(version, name) for name in OF_PAGE},
        {
            line.pk: values_of(line) | {"variant": (one.variant.position, one.variant.name)}
            for one in built
            for line in one.lines
        },
        [(one.variant.position, one.variant.name, one.variant.gross) for one in built],
    )


def own_values(line: OfferLine) -> dict[str, Any]:
    """Everything that somebody writes in a line, also the note. Not its place and not the sums."""
    others = {"id", "variant_id", "position", "version", "unit_net", "unit_gross", "value"}
    names = {field.attname for field in OfferLine._meta.concrete_fields} - others
    return {name: getattr(line, name) for name in names}


def values_of(line: OfferLine) -> dict[str, Any]:
    return {name: getattr(line, name) for name in OF_LINE}


def changes_between(before: Content, after: Content) -> list[Change]:
    """In the order of `Change`, so a person always reads them in the same one."""
    (old_page, old_lines, old_sums), (page, lines, sums) = before, after
    found = {what for name, what in OF_PAGE.items() if old_page[name] != page[name]}
    if old_lines.keys() != lines.keys():
        found.add(Change.LINES)
    for pk in old_lines.keys() & lines.keys():
        old, new = old_lines[pk], lines[pk]
        found |= {OF_LINE.get(name, Change.LINES) for name in new if old[name] != new[name]}
    if not found and old_sums != sums:
        # E.g. another VAT from today on: nobody has written anything, yet the customer pays more.
        found.add(Change.PRICES)
    return [one for one in Change if one in found]
