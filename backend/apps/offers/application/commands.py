from uuid import UUID

from apps.offers.application.content import built, copied, counted, may_sign, text_of
from apps.offers.application.dto import VersionData
from apps.offers.application.errors import (
    OfferCustomerChangedError,
    OfferIssuerError,
    OfferStillValidError,
)
from apps.offers.application.events import (
    OFFER_ACCEPTED,
    OFFER_CREATED,
    OFFER_EXPIRED,
    OFFER_REJECTED,
    VERSION_ADDED,
    VERSION_CHANGED,
    VERSION_SENT,
)
from apps.offers.application.rules import valid_until
from apps.offers.application.writing import (
    chosen_variant,
    customer_changed,
    draft_of,
    locked_offer,
    move,
    new_offer,
    newest_version,
    offer_for_change,
    open_case,
    ref,
    require_in_force,
    require_something_to_pay_for,
    save_change,
    save_content,
    win_case,
)
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.models import Offer, OfferVersion
from apps.offers.permissions import OFFERS_APPROVE, OFFERS_EDIT, OFFERS_SEND
from core.actions.application.command import command
from core.actions.application.context import Context
from core.calendar.business_calendar import company_day
from core.domain.lines import BusinessLine

LONGEST_WHY = 500


@command(
    name="offers.create",
    description="Zakłada pustą ofertę w sprawie i nadaje jej numer",
    permission=OFFERS_EDIT,
    emits=OFFER_CREATED.name,
    idempotent=True,
    human_only=True,
)
def create_offer(ctx: Context, *, case_id: UUID, kind: OfferKind) -> UUID:
    case = open_case(ctx.require_person(), case_id)
    offer, first = new_offer(ctx, case, kind)
    today = company_day(ctx.clock.now())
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
    _record(ctx, VERSION_CHANGED.name, offer, version=draft.number)


@command(
    name="offers.copy",
    description="Kopiuje ofertę do innej sprawy, bez wstępu i notatek",
    permission=OFFERS_EDIT,
    emits=OFFER_CREATED.name,
    idempotent=True,
    human_only=True,
)
def copy_offer(ctx: Context, *, offer_id: UUID, case_id: UUID) -> UUID:
    source = locked_offer(ctx, offer_id)
    old = newest_version(source)
    case = open_case(ctx.require_person(), case_id)
    offer, first = new_offer(ctx, case, OfferKind(source.kind))
    # why: without the introduction, which may name the customer of the other offer.
    first.layout, first.blocks, first.terms = old.layout, old.blocks, old.terms
    today = company_day(ctx.clock.now())
    save_content(first, copied(old, first, day=today, same_customer=False))
    ctx.record(
        OFFER_CREATED.name,
        subject=ref(offer),
        customer_id=offer.customer_id,
        case_id=offer.case_id,
        after={"kind": offer.kind, "line": offer.line, "number": offer.number},
        data={"copied_from": str(source.pk)},
    )
    return offer.pk


@command(
    name="offers.mark_sent",
    description="Oznacza ofertę jako wysłaną; od tej chwili jej wersja się nie zmienia",
    permission=OFFERS_SEND,
    emits=VERSION_SENT.name,
    idempotent=True,
    human_only=True,
)
def mark_sent(ctx: Context, *, offer_id: UUID, version: int) -> None:
    person, now = ctx.require_person(), ctx.clock.now()
    offer = offer_for_change(ctx, offer_id, version)
    move(offer, OfferState.SENT)
    if offer.kind == OfferKind.FULL:
        # why: until step 1.15 brings approvals, whoever may approve is the one who sends.
        ctx.require_right(OFFERS_APPROVE)
    if customer_changed(offer, open_case(person, offer.case_id).customer_id):
        raise OfferCustomerChangedError
    draft = newest_version(offer)
    if not may_sign(draft.issuer, BusinessLine(offer.line)):
        raise OfferIssuerError
    require_in_force(draft, company_day(now))
    require_something_to_pay_for(draft)
    draft.customer_id, draft.sent_at, draft.sent_by = offer.customer_id, now, person
    draft.save()
    save_change(offer)
    _record(ctx, VERSION_SENT.name, offer, version=draft.number, kind=offer.kind)


@command(
    name="offers.start_version",
    description="Zakłada nową wersję oferty, którą klient już dostał",
    permission=OFFERS_EDIT,
    emits=VERSION_ADDED.name,
    idempotent=True,
    human_only=True,
)
def start_version(ctx: Context, *, offer_id: UUID, version: int) -> None:
    """For whoever is the customer of the case now."""
    person = ctx.require_person()
    offer = offer_for_change(ctx, offer_id, version)
    move(offer, OfferState.DRAFT)
    case = open_case(person, offer.case_id)
    same_customer = not customer_changed(offer, case.customer_id)
    offer.customer_id = case.customer_id
    old, now = newest_version(offer), ctx.clock.now()
    today = company_day(now)
    new = OfferVersion(
        offer=offer,
        number=old.number + 1,
        basis=old.basis,
        issuer=old.issuer if may_sign(old.issuer, case.line) else person,
        valid_until=valid_until(OfferKind(offer.kind), today),
        layout=old.layout,
        blocks=old.blocks,
        intro=old.intro if same_customer else "",
        terms=old.terms,
        created_at=now,
    )
    save_content(new, copied(old, new, day=today, same_customer=same_customer))
    save_change(offer)
    _record(ctx, VERSION_ADDED.name, offer, version=new.number)


@command(
    name="offers.accept",
    description="Klient bierze ofertę: sprawa jest wygrana",
    permission=OFFERS_EDIT,
    emits=OFFER_ACCEPTED.name,
    idempotent=False,
    human_only=True,
)
def accept_offer(  # noqa: PLR0913 why: which variant, the reason and the sentence are three answers
    ctx: Context,
    *,
    offer_id: UUID,
    version: int,
    reason_id: UUID,
    variant_id: UUID | None = None,
    why: str = "",
) -> None:
    """`reason_id` and `why` go to the case, which asks for them whenever it is closed."""
    offer = offer_for_change(ctx, offer_id, version)
    move(offer, OfferState.ACCEPTED)
    taken, case = newest_version(offer), open_case(ctx.require_person(), offer.case_id)
    # why: without a name on the offer nobody else could have got it; the card came later.
    if taken.customer_id and customer_changed(offer, case.customer_id):
        raise OfferCustomerChangedError
    require_in_force(taken, company_day(ctx.clock.now()))
    offer.accepted_variant = chosen_variant(taken, variant_id)
    win_case(ctx, offer, reason_id=reason_id, why=why)
    save_change(offer)
    _record(
        ctx,
        OFFER_ACCEPTED.name,
        offer,
        version=taken.number,
        variant_id=str(offer.accepted_variant.pk),
    )


@command(
    name="offers.reject",
    description="Klient nie bierze oferty; sprawa zostaje otwarta",
    permission=OFFERS_EDIT,
    emits=OFFER_REJECTED.name,
    idempotent=False,
    human_only=True,
)
def reject_offer(ctx: Context, *, offer_id: UUID, version: int, why: str = "") -> None:
    offer = offer_for_change(ctx, offer_id, version)
    move(offer, OfferState.REJECTED)
    offer.rejected_because = text_of(why, longest=LONGEST_WHY)
    save_change(offer)
    _record(ctx, OFFER_REJECTED.name, offer, version=newest_version(offer).number)


@command(
    name="offers.expire",
    description="Oznacza jako wygasłą ofertę, której minął ostatni dzień",
    permission=OFFERS_EDIT,
    emits=OFFER_EXPIRED.name,
    idempotent=False,
    human_only=False,
)
def expire_offer(ctx: Context, *, offer_id: UUID) -> None:
    offer = locked_offer(ctx, offer_id)
    move(offer, OfferState.EXPIRED)
    old = newest_version(offer)
    if company_day(ctx.clock.now()) <= old.valid_until:
        raise OfferStillValidError
    save_change(offer)
    _record(ctx, OFFER_EXPIRED.name, offer, version=old.number)


def _record(ctx: Context, name: str, offer: Offer, **data: object) -> None:
    ctx.record(
        name,
        subject=ref(offer),
        customer_id=offer.customer_id,
        case_id=offer.case_id,
        data=data,
    )
