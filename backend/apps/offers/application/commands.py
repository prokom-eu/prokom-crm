from uuid import UUID

from apps.offers.application.content import built, counted
from apps.offers.application.dto import VersionData
from apps.offers.application.events import OFFER_CREATED, VERSION_CHANGED
from apps.offers.application.rules import valid_until
from apps.offers.application.writing import (
    draft_of,
    next_number,
    offer_for_change,
    open_case,
    ref,
    save_change,
    save_content,
    usual_basis,
)
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer, OfferVersion
from apps.offers.permissions import OFFERS_EDIT
from core.actions.application.command import command
from core.actions.application.context import Context
from core.calendar.business_calendar import company_day
from core.domain.lines import BusinessLine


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
    first = OfferVersion(
        offer=offer,
        number=1,
        basis=usual_basis(person, kind, case.customer_id),
        issuer=person,
        valid_until=valid_until(kind, today),
        created_at=now,
    )
    save_content(first, [counted(first, 1, name="", lines=(), day=today)])
    ctx.record(
        OFFER_CREATED.name,
        subject=ref(offer),
        customer_id=offer.customer_id,
        case_id=offer.case_id,
        after={"kind": kind, "line": offer.line, "number": offer.number},
    )
    return offer.pk


@command(
    name="offers.edit_version",
    description="Zapisuje treść szkicu oferty i liczy jej sumy",
    permission=OFFERS_EDIT,
    emits=VERSION_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def edit_offer(
    ctx: Context,
    *,
    offer_id: UUID,
    version: int,
    content: VersionData,
    takes_customer_of_case: bool = False,
) -> None:
    """The customer stays, also when the case has got another one, until somebody says so."""
    person = ctx.require_person()
    offer = offer_for_change(ctx, offer_id, version)
    draft = draft_of(offer)
    case = open_case(person, offer.case_id)
    if takes_customer_of_case:
        offer.customer_id = case.customer_id
    today, line = company_day(ctx.clock.now()), BusinessLine(offer.line)
    save_content(draft, built(person, draft, content, line=line, day=today))
    save_change(offer)
    ctx.record(
        VERSION_CHANGED.name,
        subject=ref(offer),
        customer_id=offer.customer_id,
        case_id=offer.case_id,
        data={"version": draft.number},
    )
