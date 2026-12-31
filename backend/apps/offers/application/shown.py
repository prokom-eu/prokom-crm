"""What a person reads. Costs are left out here, in one place, for everybody without the right."""

from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal
from enum import Enum, auto

from apps.customers.application.work import NamedCustomer
from apps.offers.application.content import BuiltVariant
from apps.offers.application.dto import (
    ApprovalShown,
    CostsShown,
    LineShown,
    ProfitShown,
    RateShown,
    UnapprovedShown,
    VariantShown,
    VersionShown,
)
from apps.offers.application.rules import FRESH_COST_DAYS
from apps.offers.domain.approval import Change, Decision, WithoutReason
from apps.offers.domain.content import Block, Layout, LineKind
from apps.offers.domain.countdown import Step
from apps.offers.domain.pricing import (
    TELLS_NO_COST,
    Basis,
    Line,
    LineWarning,
    Purchase,
    warnings_of,
)
from apps.offers.models import Approval, OfferLine, OfferVariant, OfferVersion, UnapprovedSend
from core.domain.money import VAT_RATES, Money
from core.settings.application.queries import current


class Seen(Enum):
    """How much of the costs a person gets."""

    NOTHING = auto()
    # Only those that say the same whatever the price is (docs/16, S64).
    WARNINGS = auto()
    COSTS = auto()


def version_shown(
    version: OfferVersion,
    variants: Iterable[BuiltVariant],
    *,
    customer: NamedCustomer | None,
    day: date,
    seen: Seen,
) -> VersionShown:
    fresh_since = day - timedelta(days=current(FRESH_COST_DAYS))
    return VersionShown(
        number=version.number,
        layout=Layout(version.layout),
        basis=Basis(version.basis),
        issuer_id=version.issuer_id,
        issuer_name=version.issuer.full_name,
        valid_until=version.valid_until,
        blocks=tuple(one for one in Block if one in version.blocks),
        intro=version.intro,
        terms=version.terms,
        cheaper_way=version.cheaper_way,
        customer=customer,
        sent_at=version.sent_at,
        sent_by_name=sender_of(version),
        variants=tuple(_variant(one, fresh_since=fresh_since, seen=seen) for one in variants),
    )


def sender_of(version: OfferVersion) -> str | None:
    return version.sent_by.full_name if version.sent_by else None


def profit_shown(variant: OfferVariant) -> ProfitShown:
    return ProfitShown(
        profit=variant.profit,
        margin_percent=variant.margin_percent,
        markup_percent=variant.markup_percent,
        sale_net=variant.sale_net,
        cost_net=variant.cost_net,
        unknown_lines=variant.unknown_lines,
    )


def _variant(one: BuiltVariant, *, fresh_since: date, seen: Seen) -> VariantShown:
    variant = one.variant
    return VariantShown(
        id=None if variant._state.adding else variant.pk,
        name=variant.name,
        lines=tuple(
            _line(
                line,
                costs=_costs(line, fresh_since) if seen is Seen.COSTS else None,
                warnings=_without_cost(line, fresh_since) if seen is Seen.WARNINGS else None,
            )
            for line in one.lines
        ),
        net=variant.net,
        vat=variant.vat,
        gross=variant.gross,
        by_rate=tuple(
            RateShown(
                rate["vat_rate"], Decimal(rate["net"]), Decimal(rate["vat"]), Decimal(rate["gross"])
            )
            for rate in variant.by_rate
        ),
        profit=profit_shown(variant) if seen is Seen.COSTS else None,
    )


def _line(
    line: OfferLine, *, costs: CostsShown | None, warnings: tuple[LineWarning, ...] | None
) -> LineShown:
    return LineShown(
        id=None if line._state.adding else line.pk,
        version=line.version,
        kind=LineKind(line.kind),
        catalog_id=line.catalog_id,
        name=line.name,
        description=line.description,
        parameters=tuple((name, value) for name, value in line.parameters),
        unit=line.unit,
        vat_rate=line.vat_rate,
        quantity=line.quantity,
        unit_price=line.unit_price,
        entered_as=Basis(line.entered_as) if line.entered_as else None,
        discount_percent=line.discount_percent,
        unit_net=line.unit_net,
        unit_gross=line.unit_gross,
        value=line.value,
        costs=costs,
        warnings=warnings,
    )


def _costs(line: OfferLine, fresh_since: date) -> CostsShown:
    return CostsShown(
        purchase_net=line.purchase_net,
        since=line.purchase_since,
        valid_to=line.purchase_valid_to,
        source=line.purchase_source,
        supplier=line.supplier,
        note=line.internal_note,
        warnings=_in_order(line, fresh_since),
    )


def _without_cost(line: OfferLine, fresh_since: date) -> tuple[LineWarning, ...]:
    return tuple(one for one in _in_order(line, fresh_since) if one in TELLS_NO_COST)


def _in_order(line: OfferLine, fresh_since: date) -> tuple[LineWarning, ...]:
    found = _warnings(line, fresh_since)
    return tuple(one for one in LineWarning if one in found)


def _warnings(line: OfferLine, fresh_since: date) -> set[LineWarning]:
    if line.unit_net is None:
        return set()
    cost = line.purchase_net
    compared = Line(
        unit_price=Money(line.unit_net),
        entered_as=Basis.NET,
        # why any rate: net is compared with net, and this one may be no longer in force.
        vat_rate=VAT_RATES[0],
        purchase=None if cost is None else Purchase(Money(cost), line.purchase_since),
    )
    return warnings_of(compared, Basis.NET, fresh_since=fresh_since)


def approval_shown(one: Approval) -> ApprovalShown:
    return ApprovalShown(
        asked_by_name=one.asked_by.full_name,
        asked_at=one.asked_at,
        decision=Decision(one.decision) if one.decision else None,
        decided_by_name=one.decided_by.full_name if one.decided_by else None,
        decided_at=one.decided_at,
        as_deputy=one.as_deputy,
        note=one.note,
        opened_by_name=one.opened_by.full_name if one.opened_by else None,
        opened_at=one.opened_at,
        step=Step(one.told_step),
        undone_by_name=one.undone_by.full_name if one.undone_by else None,
        undone_at=one.undone_at,
        changed=tuple(map(Change, one.changed)),
    )


def unapproved_shown(one: UnapprovedSend) -> UnapprovedShown:
    return UnapprovedShown(
        number=one.version.number,
        reason=WithoutReason(one.reason),
        words=one.words,
        sent_by_name=one.sent_by.full_name,
        sent_at=one.sent_at,
        answer_due_at=one.answer_due_at,
        seen_by_name=one.seen_by.full_name if one.seen_by else None,
        seen_at=one.seen_at,
    )
