"""The offer as the customer reads it: on the printout, under the link and in the e-mail.

The only shape that leaves the company (docs/07 §5). Every field is named here on purpose, so a
new one in a model does not get out by itself. Whether the page may go out at all is decided at
another door: `leaving.py`.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum

from apps.customers.application.work import Buyer, buyer_of, named_customers
from apps.offers.application.dto import RateShown
from apps.offers.application.rules import Company, company
from apps.offers.application.writing import saved_content
from apps.offers.domain.content import Block, Layout
from apps.offers.domain.pricing import Basis
from apps.offers.models import OfferLine, OfferVariant, OfferVersion
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine


class Brand(StrEnum):
    """Colors of the page, the same three as in `frontend/src/shared/ui/tokens.css`."""

    TEAM = "team"
    BUSINESS = "business"
    CLIENT = "client"


# Installations and software have no colors of their own (docs/16, S120).
_BRANDS = {BusinessLine.BUSINESS: Brand.BUSINESS, BusinessLine.SHOPS: Brand.CLIENT}


@dataclass(frozen=True, slots=True, kw_only=True)
class PageLine:
    name: str
    description: str
    parameters: tuple[tuple[str, str], ...]
    unit: str
    vat_rate: str
    # The amounts are empty for a text. The price is after the discount, in the basis of the offer.
    quantity: Decimal | None
    unit_price: Decimal | None
    discount_percent: Decimal
    value: Decimal | None


@dataclass(frozen=True, slots=True, kw_only=True)
class PageVariant:
    name: str
    lines: tuple[PageLine, ...]
    net: Decimal
    vat: Decimal
    gross: Decimal
    by_rate: tuple[RateShown, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerPage:
    number: str
    version: int
    brand: Brand
    layout: Layout
    basis: Basis
    valid_until: date
    # Empty also when somebody has turned the block off.
    intro: str = field(repr=False)
    terms: str = field(repr=False)
    cheaper_way: str = field(repr=False)
    buyer: Buyer | None = field(repr=False)
    issuer_name: str = field(repr=False)
    has_summary: bool
    has_how_to_order: bool
    variants: tuple[PageVariant, ...]
    # As it is now, so an old page does not send anybody to a phone that is gone.
    company: Company


def page_for_customer(version: OfferVersion) -> CustomerPage:
    """Everything that the customer gets, also their own name and address."""
    return _page(version, _buyer(version))


def page_for_staff(user: StaffUser, version: OfferVersion) -> CustomerPage:
    """Says no more about the customer than the screen does (docs/07 §5)."""
    asked = version.customer_id if version.sent_at else version.offer.customer_id
    sees = asked is not None and asked in named_customers(user, {asked})
    return _page(version, _buyer(version) if sees else None)


def _page(version: OfferVersion, buyer: Buyer | None) -> CustomerPage:
    on = {Block(one) for one in version.blocks}
    offer = version.offer
    return CustomerPage(
        number=offer.number,
        version=version.number,
        brand=_BRANDS.get(BusinessLine(offer.line), Brand.TEAM),
        layout=Layout(version.layout),
        basis=Basis(version.basis),
        valid_until=version.valid_until,
        intro=version.intro if Block.INTRO in on else "",
        terms=version.terms if Block.TERMS in on else "",
        cheaper_way=version.cheaper_way if Block.CHEAPER_WAY in on else "",
        buyer=buyer if Block.CUSTOMER in on else None,
        issuer_name=_issuer(version) if Block.CONTACT in on else "",
        has_summary=Block.SUMMARY in on,
        has_how_to_order=Block.HOW_TO_ORDER in on,
        variants=tuple(_variant(one.variant, one.lines, version) for one in saved_content(version)),
        company=company(),
    )


def keep_names(version: OfferVersion) -> None:
    """Called while sending, so a later change on a card does not change what the customer got."""
    version.issuer_name = version.issuer.full_name
    if version.customer_id and (buyer := buyer_of(version.customer_id)):
        version.buyer_name, version.buyer_nip = buyer.name, buyer.nip
        version.buyer_address = buyer.address


def _issuer(version: OfferVersion) -> str:
    # Empty for a version that went out before the system kept the names.
    return version.issuer_name or version.issuer.full_name


def _buyer(version: OfferVersion) -> Buyer | None:
    if version.buyer_name:
        return Buyer(version.buyer_name, version.buyer_nip, version.buyer_address)
    # A sent version without a name went out to nobody from the list, e.g. at the counter.
    asked = version.customer_id if version.sent_at else version.offer.customer_id
    return buyer_of(asked) if asked else None


def _variant(
    variant: OfferVariant, lines: tuple[OfferLine, ...], version: OfferVersion
) -> PageVariant:
    return PageVariant(
        name=variant.name,
        lines=tuple(_line(one, Basis(version.basis)) for one in lines),
        net=variant.net,
        vat=variant.vat,
        gross=variant.gross,
        by_rate=tuple(
            RateShown(one["vat_rate"], *(Decimal(one[name]) for name in ("net", "vat", "gross")))
            for one in variant.by_rate
        ),
    )


def _line(line: OfferLine, basis: Basis) -> PageLine:
    return PageLine(
        name=line.name,
        description=line.description,
        parameters=tuple((name, value) for name, value in line.parameters),
        unit=line.unit,
        vat_rate=line.vat_rate,
        quantity=line.quantity,
        unit_price=line.unit_net if basis is Basis.NET else line.unit_gross,
        discount_percent=line.discount_percent,
        value=line.value,
    )
