"""From what a person has written to lines and sums. Saves nothing, so a preview is the same."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from apps.catalog.application.work import (
    CostOnDay,
    ToCopy,
    products_to_copy,
    services_to_copy,
)
from apps.offers.application.dto import CostsData, LineData, VersionData
from apps.offers.application.errors import (
    CatalogItemMissingError,
    OfferCurrencyError,
    OfferIssuerError,
    OfferLineNameMissingError,
    OfferLinePriceMissingError,
    OfferLineUnknownError,
    OfferTextTooLongError,
    OfferTooManyLinesError,
    OfferValidTooLongError,
)
from apps.offers.domain.content import Block, LineKind, require_variants_fit
from apps.offers.domain.pricing import Basis, Line, Profit, Purchase, profit_of, totals_of
from apps.offers.models import OfferLine, OfferVariant, OfferVersion
from apps.offers.permissions import OFFERS_EDIT, OFFERS_VIEW_COST
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.domain.money import InvalidAmountError, Money, vat_rate_on
from core.permissions.application.access import has_line, has_permission, require_permission

LONGEST_NAME, LONGEST_UNIT, LONGEST_VARIANT, LONGEST_SUPPLIER = 300, 20, 100, 100
LONGEST_DESCRIPTION, LONGEST_NOTE, LONGEST_PAGE_TEXT = 5000, 2000, 10_000
LONGEST_CHEAPER_WAY = 300
MOST_LINES = 200
_LONGEST_VALID = timedelta(days=365)
_ZLOTY = "PLN"
# As in the catalog, for a cost that a person has typed.
_BY_HAND = "MANUAL"


@dataclass(frozen=True, slots=True)
class BuiltVariant:
    """Ready to be saved or shown."""

    variant: OfferVariant
    lines: tuple[OfferLine, ...]


def built(
    person: StaffUser, version: OfferVersion, content: VersionData, *, line: BusinessLine, day: date
) -> list[BuiltVariant]:
    """Writes the content into `version`, without saving it, and counts its variants."""
    require_variants_fit(content.layout, len(content.variants))
    written = [line for variant in content.variants for line in variant.lines]
    _require_costs_allowed(person, written)
    _write_page(version, content, line=line, day=day)
    known = _known_lines(version, written)
    catalog = _from_catalog(person, written, line=line, day=day)
    return [
        counted(
            version,
            position,
            name=text_of(one.name, longest=LONGEST_VARIANT),
            lines=[_line(written, known, catalog, day=day) for written in one.lines],
            day=day,
        )
        for position, one in enumerate(content.variants, start=1)
    ]


def rewritten(person: StaffUser, line: OfferLine, written: LineData, *, day: date) -> OfferLine:
    """One saved line with what somebody has just written."""
    _require_costs_allowed(person, [written])
    if line.kind != written.kind:
        raise OfferLineUnknownError
    return _line(written, {line.pk: line}, {}, day=day)


def added(person: StaffUser, written: LineData, *, line: BusinessLine, day: date) -> OfferLine:
    _require_costs_allowed(person, [written])
    if written.id:
        raise OfferLineUnknownError
    return _line(written, {}, _from_catalog(person, [written], line=line, day=day), day=day)


def counted_again(
    version: OfferVersion, one: BuiltVariant, lines: Sequence[OfferLine], *, day: date
) -> BuiltVariant:
    """The same variant with these lines; others may still point at it."""
    if len(lines) > MOST_LINES:
        raise OfferTooManyLinesError
    new = counted(version, one.variant.position, name=one.variant.name, lines=lines, day=day)
    new.variant.pk = one.variant.pk
    for line in lines:
        line.variant = new.variant
    return new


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
    source: OfferVersion, version: OfferVersion, *, day: date, same_customer: bool
) -> list[BuiltVariant]:
    """The same variants for another version, counted again in its basis.

    Another customer gets the goods without the texts and the notes, which may name the first one.
    """
    return [
        counted(
            version,
            one.position,
            name=one.name,
            lines=[
                _copy_of(line, keeps_note=same_customer)
                for line in one.lines.order_by("position")
                if same_customer or line.kind != LineKind.TEXT
            ],
            day=day,
        )
        for one in source.variants.order_by("position")
    ]


def _copy_of(line: OfferLine, *, keeps_note: bool) -> OfferLine:
    own = {"id", "variant_id", "position", "version"}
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


def _require_costs_allowed(person: StaffUser, written: Iterable[LineData]) -> None:
    if any(one.costs for one in written):
        require_permission(person, OFFERS_VIEW_COST)


def _profit(lines: Sequence[Line], basis: Basis) -> Profit | None:
    """None when the sums do not fit in the database."""
    try:
        return profit_of(lines, basis)
    except InvalidAmountError:
        # why: the sale has already been counted, so only the cost is too large. An error would
        # tell a person without the right to costs how large it is, one quantity after another.
        return None


def _write_page(
    version: OfferVersion, content: VersionData, *, line: BusinessLine, day: date
) -> None:
    if content.valid_until > day + _LONGEST_VALID:
        raise OfferValidTooLongError
    version.layout, version.basis = content.layout, content.basis
    version.issuer = _issuer(content.issuer_id, line)
    version.valid_until = content.valid_until
    version.blocks = [one.value for one in Block if one in content.blocks]
    version.intro = text_of(content.intro, longest=LONGEST_PAGE_TEXT)
    version.terms = text_of(content.terms, longest=LONGEST_PAGE_TEXT)
    version.cheaper_way = text_of(content.cheaper_way, longest=LONGEST_CHEAPER_WAY)


def _issuer(issuer_id: UUID, line: BusinessLine) -> StaffUser:
    issuer = StaffUser.objects.filter(pk=issuer_id).first()
    if issuer is None or not may_sign(issuer, line):
        raise OfferIssuerError
    return issuer


def may_sign(person: StaffUser, line: BusinessLine) -> bool:
    """The customer will call them, so they have to work with offers of this line."""
    return has_permission(person, OFFERS_EDIT) and has_line(person, line)


def _known_lines(version: OfferVersion, written: Iterable[LineData]) -> Mapping[UUID, OfferLine]:
    known = OfferLine.objects.filter(variant__version=version).in_bulk()
    kept = [line for line in written if line.id]
    if len({line.id for line in kept}) != len(kept):
        raise OfferLineUnknownError
    for line in kept:
        # A text and a product have nothing in common, so one does not turn into the other.
        if line.id not in known or known[line.id].kind != line.kind:
            raise OfferLineUnknownError
    return known


def _from_catalog(
    person: StaffUser, written: Iterable[LineData], *, line: BusinessLine, day: date
) -> Mapping[UUID, ToCopy]:
    """A saved line keeps its copy, so only the new ones ask. Each list is read once."""
    new = [(one.kind, one.catalog_id) for one in written if one.id is None]
    products = {pk for kind, pk in new if kind is LineKind.PRODUCT and pk}
    services = {pk for kind, pk in new if kind is LineKind.SERVICE and pk}
    found = {
        **(products_to_copy(person, products, day=day) if products else {}),
        **(services_to_copy(person, services, day=day, line=line) if services else {}),
    }
    if found.keys() != products | services:
        raise CatalogItemMissingError
    return found


def _line(
    written: LineData,
    known: Mapping[UUID, OfferLine],
    catalog: Mapping[UUID, ToCopy],
    *,
    day: date,
) -> OfferLine:
    line = known[written.id] if written.id else _new_line(written, catalog)
    line.name = text_of(written.name or ("" if written.id else line.name), longest=LONGEST_NAME)
    if not line.name:
        raise OfferLineNameMissingError
    line.description = text_of(
        written.description or ("" if written.id else line.description),
        longest=LONGEST_DESCRIPTION,
    )
    if written.costs:
        _write_costs(line, written.costs, day)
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


def _new_line(written: LineData, catalog: Mapping[UUID, ToCopy]) -> OfferLine:
    line = OfferLine(kind=written.kind)
    if written.kind is LineKind.TEXT or written.catalog_id is None:
        return line
    source = catalog[written.catalog_id]
    line.catalog_id = source.id
    line.name, line.description = source.name, source.description
    line.parameters = [[name, value] for name, value in source.parameters]
    line.unit, line.vat_rate = source.unit, source.vat_rate
    if source.net:
        line.unit_price, line.entered_as = source.net.amount, Basis.NET
    _copy_cost(line, source.cost)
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
    # why: the screen sends the same amount back with every save, so by itself it says nothing.
    if amount != line.purchase_net or costs.is_checked:
        line.purchase_net = amount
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
