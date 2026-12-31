"""From what a person has written to lines and sums. Saves nothing, so a preview is the same."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from apps.catalog.application.queries import product_card, service_list
from apps.catalog.application.work import CostOnDay, product_cost, service_cost
from apps.offers.application.dto import CostsData, LineData, VariantData, VersionData
from apps.offers.application.errors import (
    CatalogItemMissingError,
    OfferCurrencyError,
    OfferIssuerError,
    OfferLineNameMissingError,
    OfferLinePriceMissingError,
    OfferLineUnknownError,
    OfferTextTooLongError,
)
from apps.offers.domain.content import Block, LineKind, require_variants_fit
from apps.offers.domain.pricing import Basis, Line, Profit, Purchase, profit_of, totals_of
from apps.offers.models import OfferLine, OfferVariant, OfferVersion
from apps.offers.permissions import OFFERS_EDIT, OFFERS_VIEW_COST
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.domain.money import InvalidAmountError, Money, vat_rate_on
from core.permissions.application.access import has_line, has_permission, require_permission
from core.permissions.application.records import RecordDeniedError

LONGEST_NAME, LONGEST_UNIT, LONGEST_VARIANT, LONGEST_SUPPLIER = 300, 20, 100, 100
LONGEST_DESCRIPTION, LONGEST_NOTE, LONGEST_PAGE_TEXT = 5000, 2000, 10_000
_ZLOTY = "PLN"
# As in the catalog, for a cost that a person has typed.
_BY_HAND = "MANUAL"


@dataclass(frozen=True, slots=True)
class BuiltVariant:
    """Ready to be saved or shown."""

    variant: OfferVariant
    lines: tuple[OfferLine, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class _Author:
    person: StaffUser
    line: BusinessLine
    day: date


def built(
    person: StaffUser, version: OfferVersion, content: VersionData, *, line: BusinessLine, day: date
) -> list[BuiltVariant]:
    """Writes the content into `version`, without saving it, and counts its variants."""
    require_variants_fit(content.layout, len(content.variants))
    if any(line.costs for variant in content.variants for line in variant.lines):
        require_permission(person, OFFERS_VIEW_COST)
    _write_page(version, content, line=line)
    author = _Author(person=person, line=line, day=day)
    known = _known_lines(version, content.variants)
    return [
        counted(
            version,
            position,
            name=text_of(one.name, longest=LONGEST_VARIANT),
            lines=[_line(author, written, known) for written in one.lines],
            day=day,
        )
        for position, one in enumerate(content.variants, start=1)
    ]


def counted(
    version: OfferVersion, position: int, *, name: str, lines: Sequence[OfferLine], day: date
) -> BuiltVariant:
    """Fills in the amounts of the lines and of the whole variant."""
    basis = Basis(version.basis)
    priced = [one for one in lines if one.kind != LineKind.TEXT]
    to_count = [_to_count(one, day) for one in priced]
    totals, profit = totals_of(to_count, basis), _profit(to_count, basis)
    for one, total in zip(priced, totals.lines, strict=True):
        one.unit_net = total.unit_net.amount
        one.unit_gross = total.unit_gross.amount
        one.value = total.value.amount
    variant = OfferVariant(
        version=version,
        position=position,
        name=name,
        net=totals.net.amount,
        vat=totals.vat.amount,
        gross=totals.gross.amount,
        by_rate=[
            {
                "vat_rate": one.vat_rate.code,
                "net": str(one.net.amount),
                "vat": str(one.vat.amount),
                "gross": str(one.gross.amount),
            }
            for one in totals.by_rate
        ],
        unknown_lines=profit.unknown_lines if profit else len(priced),
    )
    if profit and profit.profit is not None:
        variant.sale_net = profit.sale_net.amount
        variant.cost_net = profit.cost_net.amount
        variant.profit = profit.profit.amount
        variant.margin_percent = profit.margin_percent
        variant.markup_percent = profit.markup_percent
    for place, one in enumerate(lines, start=1):
        one.variant, one.position = variant, place
    return BuiltVariant(variant, tuple(lines))


def copied(
    source: OfferVersion, version: OfferVersion, *, day: date, keeps_notes: bool
) -> list[BuiltVariant]:
    """The same variants for another version, counted again in its basis."""
    return [
        counted(
            version,
            one.position,
            name=one.name,
            lines=[
                _copy_of(line, keeps_note=keeps_notes) for line in one.lines.order_by("position")
            ],
            day=day,
        )
        for one in source.variants.order_by("position")
    ]


def _copy_of(line: OfferLine, *, keeps_note: bool) -> OfferLine:
    own = {"id", "variant_id", "position"}
    names = {field.attname for field in OfferLine._meta.concrete_fields} - own
    copy = OfferLine(**{name: getattr(line, name) for name in names})
    if not keeps_note:
        copy.internal_note = ""
    return copy


def text_of(text: str, *, longest: int) -> str:
    cut = text.strip()
    if len(cut) > longest:
        raise OfferTextTooLongError
    return cut


def _profit(lines: Sequence[Line], basis: Basis) -> Profit | None:
    """None when the sums do not fit in the database."""
    try:
        return profit_of(lines, basis)
    except InvalidAmountError:
        # why: the sale has already been counted, so only the cost is too large. An error would
        # tell a person without the right to costs how large it is, one quantity after another.
        return None


def _write_page(version: OfferVersion, content: VersionData, *, line: BusinessLine) -> None:
    version.layout, version.basis = content.layout, content.basis
    version.issuer = _issuer(content.issuer_id, line)
    version.valid_until = content.valid_until
    version.blocks = [one.value for one in Block if one in content.blocks]
    version.intro = text_of(content.intro, longest=LONGEST_PAGE_TEXT)
    version.terms = text_of(content.terms, longest=LONGEST_PAGE_TEXT)


def _issuer(issuer_id: UUID, line: BusinessLine) -> StaffUser:
    issuer = StaffUser.objects.filter(pk=issuer_id).first()
    if issuer is None or not has_permission(issuer, OFFERS_EDIT) or not has_line(issuer, line):
        raise OfferIssuerError
    return issuer


def _known_lines(
    version: OfferVersion, variants: Iterable[VariantData]
) -> Mapping[UUID, OfferLine]:
    known = OfferLine.objects.filter(variant__version=version).in_bulk()
    kept = [line for variant in variants for line in variant.lines if line.id]
    if len({line.id for line in kept}) != len(kept):
        raise OfferLineUnknownError
    for line in kept:
        # A text and a product have nothing in common, so one does not turn into the other.
        if line.id not in known or known[line.id].kind != line.kind:
            raise OfferLineUnknownError
    return known


def _line(author: _Author, written: LineData, known: Mapping[UUID, OfferLine]) -> OfferLine:
    # A saved line keeps its copy; only a new one asks the catalog.
    line = known[written.id] if written.id else _new_line(author, written)
    line.name = text_of(written.name or ("" if written.id else line.name), longest=LONGEST_NAME)
    if not line.name:
        raise OfferLineNameMissingError
    line.description = text_of(
        written.description or ("" if written.id else line.description),
        longest=LONGEST_DESCRIPTION,
    )
    if written.costs:
        _write_costs(line, written.costs, author.day)
    if line.kind != LineKind.TEXT:
        _write_price(line, written)
    return line


def _write_price(line: OfferLine, written: LineData) -> None:
    line.unit = text_of(written.unit, longest=LONGEST_UNIT) or line.unit
    line.vat_rate = written.vat_rate or line.vat_rate
    line.quantity, line.discount_percent = written.quantity, written.discount_percent
    if written.unit_price:
        line.unit_price = _zlotys(written.unit_price).amount
        line.entered_as = written.entered_as
    elif written.id or line.unit_price is None:
        raise OfferLinePriceMissingError


def _new_line(author: _Author, written: LineData) -> OfferLine:
    match written.kind, written.catalog_id:
        case LineKind.PRODUCT, UUID() as product_id:
            return _product(author, product_id)
        case LineKind.SERVICE, UUID() as service_id:
            return _service(author, service_id)
        case _:
            return OfferLine(kind=written.kind)


def _product(author: _Author, product_id: UUID) -> OfferLine:
    try:
        product = product_card(author.person, product_id, day=author.day)
    except RecordDeniedError as error:
        raise CatalogItemMissingError from error
    line = OfferLine(
        kind=LineKind.PRODUCT,
        catalog_id=product.id,
        name=product.name,
        unit=product.unit,
        vat_rate=product.vat_rate,
        parameters=[[one.name, one.value] for one in product.parameters],
    )
    _copy_cost(line, product_cost(product.id, author.day))
    return line


def _service(author: _Author, service_id: UUID) -> OfferLine:
    on_the_list = service_list(author.person, day=author.day, line=author.line)
    service = next((one for one in on_the_list if one.id == service_id), None)
    if service is None:
        raise CatalogItemMissingError
    line = OfferLine(
        kind=LineKind.SERVICE,
        catalog_id=service.id,
        name=service.name,
        description=service.description,
        unit=service.unit,
        vat_rate=service.vat_rate,
        unit_price=service.net.amount,
        entered_as=Basis.NET,
    )
    _copy_cost(line, service_cost(service.id, author.day))
    return line


def _copy_cost(line: OfferLine, cost: CostOnDay | None) -> None:
    # why: a rate of another currency is not known here, and a wrong profit is worse than none.
    if cost is None or cost.net.currency != _ZLOTY:
        return
    line.purchase_net = cost.net.amount
    line.purchase_since, line.purchase_valid_to = cost.known_since, cost.valid_to
    line.purchase_source = cost.source


def _write_costs(line: OfferLine, costs: CostsData, day: date) -> None:
    line.internal_note = text_of(costs.note, longest=LONGEST_NOTE)
    if line.kind == LineKind.TEXT:
        return
    line.supplier = text_of(costs.supplier, longest=LONGEST_SUPPLIER)
    line.purchase_valid_to = costs.valid_to
    amount = _zlotys(costs.purchase_net).amount if costs.purchase_net else None
    if amount != line.purchase_net:
        line.purchase_net = amount
        # why: a corrected cost is as fresh as the day on which somebody has checked it.
        line.purchase_since = None if amount is None else day
        line.purchase_source = "" if amount is None else _BY_HAND


def _zlotys(money: Money) -> Money:
    if money.currency != _ZLOTY:
        raise OfferCurrencyError
    return money


def _to_count(line: OfferLine, day: date) -> Line:
    if line.unit_price is None or line.quantity is None:
        # `_write_price` has filled both in, and a constraint of the database says the same.
        raise AssertionError
    cost = line.purchase_net
    return Line(
        unit_price=Money(line.unit_price),
        entered_as=Basis(line.entered_as),
        vat_rate=vat_rate_on(line.vat_rate, day),
        quantity=line.quantity,
        discount_percent=line.discount_percent,
        purchase=None if cost is None else Purchase(Money(cost), line.purchase_since),
    )
