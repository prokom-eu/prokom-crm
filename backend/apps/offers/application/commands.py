from uuid import UUID

from apps.offers.application.events import OFFER_CREATED
from apps.offers.application.rules import valid_until
from apps.offers.application.writing import next_number, open_case, ref, usual_basis
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer, OfferVersion
from apps.offers.permissions import OFFERS_EDIT
from core.actions.application.command import command
from core.actions.application.context import Context
from core.calendar.business_calendar import company_day


@command(
    name="offers.create",
    description="Zakłada pustą ofertę w sprawie i nadaje jej numer",
    permission=OFFERS_EDIT,
    emits=OFFER_CREATED.name,
    idempotent=True,
    human_only=True,
)
def create_offer(ctx: Context, *, case_id: UUID, kind: OfferKind) -> UUID:
    person, now = ctx.require_person(), ctx.clock.now()
    case, today = open_case(person, case_id), company_day(now)
    offer = Offer.objects.create(
        number=next_number(case.line, today),
        kind=kind,
        case_id=case.id,
        customer_id=case.customer_id,
        line=case.line,
        created_by=person,
        created_at=now,
    )
    OfferVersion.objects.create(
        offer=offer,
        number=1,
        basis=usual_basis(person, kind, case.customer_id),
        issuer=person,
        valid_until=valid_until(kind, today),
        created_at=now,
    )
    ctx.record(
        OFFER_CREATED.name,
        subject=ref(offer),
        customer_id=offer.customer_id,
        case_id=offer.case_id,
        after={"kind": kind, "line": offer.line, "number": offer.number},
    )
    return offer.pk
