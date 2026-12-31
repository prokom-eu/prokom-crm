from collections.abc import Sequence
from uuid import UUID

from django.db.models import Prefetch, QuerySet

from apps.cases.application.work import named_cases
from apps.customers.application.work import named_customers
from apps.offers.application.dto import OfferFilters, OfferPage, OfferRow
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.models import Offer, OfferVersion
from apps.offers.permissions import OFFERS_VIEW
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import require_permission
from core.permissions.application.records import get_visible, visible

PAGE = 100


def offer_list(user: StaffUser, filters: OfferFilters, *, after: UUID | None = None) -> OfferPage:
    """The newest first. `after` is the last one that the person already has on the screen."""
    require_permission(user, OFFERS_VIEW)
    found = _found(visible(user, _with_versions()), filters)
    if after:
        found = found.filter(pk__lt=after)
    # One more than the page says whether there is a next one.
    read = list(found.order_by("-id")[: PAGE + 1])
    return OfferPage(tuple(_rows(user, read[:PAGE])), has_more=len(read) > PAGE)


def offer_row(user: StaffUser, offer_id: UUID) -> OfferRow:
    require_permission(user, OFFERS_VIEW)
    return _rows(user, [get_visible(user, _with_versions(), offer_id)])[0]


def _with_versions() -> QuerySet[Offer]:
    newest_first = OfferVersion.objects.select_related("issuer").order_by("-number")
    return Offer.objects.prefetch_related(Prefetch("versions", newest_first))


def _found(offers: QuerySet[Offer], filters: OfferFilters) -> QuerySet[Offer]:
    wanted = {
        "state": filters.state,
        "kind": filters.kind,
        "line": filters.line,
        "case_id": filters.case_id,
        "number__icontains": filters.text.strip(),
    }
    return offers.filter(**{name: value for name, value in wanted.items() if value})


def _rows(user: StaffUser, offers: Sequence[Offer]) -> list[OfferRow]:
    cases = named_cases(user, {one.case_id for one in offers})
    customers = named_customers(user, {one.customer_id for one in offers if one.customer_id})
    return [
        OfferRow(
            id=one.pk,
            version=one.version,
            number=one.number,
            kind=OfferKind(one.kind),
            line=BusinessLine(one.line),
            state=OfferState(one.state),
            case=cases.get(one.case_id),
            customer=customers.get(one.customer_id) if one.customer_id else None,
            issuer_id=newest.issuer_id,
            issuer_name=newest.issuer.full_name,
            basis=Basis(newest.basis),
            version_number=newest.number,
            valid_until=newest.valid_until,
            created_at=one.created_at,
        )
        for one in offers
        # Sliced in memory, because the prefetch has already read all of them.
        for newest in list(one.versions.all())[:1]
    ]
