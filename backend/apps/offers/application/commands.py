from datetime import date, timedelta
from uuid import UUID

from apps.offers.application.approvals import agreed_how, decide, undo_approval, waiting_question
from apps.offers.application.changes import changes_between, content_of
from apps.offers.application.content import built, copied, counted, may_sign, text_of
from apps.offers.application.deputies import require_approver
from apps.offers.application.dto import VersionData
from apps.offers.application.errors import (
    DeputyDaysError,
    DeputyError,
    DeputyMissingError,
    OfferCustomerChangedError,
    OfferNeedsNoApprovalError,
    OfferNoteMissingError,
    OfferStillValidError,
)
from apps.offers.application.events import (
    APPROVAL_ASKED,
    APPROVAL_WITHDRAWN,
    DEPUTY_ENDED,
    DEPUTY_SET,
    OFFER_ACCEPTED,
    OFFER_APPROVED,
    OFFER_CREATED,
    OFFER_EXPIRED,
    OFFER_REJECTED,
    OFFER_RETURNED,
    VERSION_ADDED,
    VERSION_CHANGED,
    VERSION_SENT,
)
from apps.offers.application.leaving import require_ready_for_customer
from apps.offers.application.rules import valid_until
from apps.offers.application.writing import (
    about,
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
    require_complete,
    require_in_force,
    require_sent_once,
    save_change,
    save_content,
    saved_content,
    win_case,
)
from apps.offers.domain.approval import Change, Decision, WayOut
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.models import Approval, ApprovalDelegate, Offer, OfferVersion
from apps.offers.permissions import OFFERS_APPROVE, OFFERS_EDIT, OFFERS_SEND
from core.actions.application.command import command
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.domain.ids import ObjectRef
from core.domain.lines import BusinessLine
from core.permissions.application.access import has_permission

LONGEST_WHY, LONGEST_REMARK = 500, 1000
_LONGEST_LEAVE = timedelta(days=60)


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
    now = ctx.clock.now()
    today, line = company_day(now), BusinessLine(offer.line)
    draft = draft_of(offer, person, today)
    before = content_of(draft, saved_content(draft))
    case = open_case(person, offer.case_id)
    moves = takes_customer_of_case and customer_changed(offer, case.customer_id)
    if takes_customer_of_case:
        offer.customer_id = case.customer_id
    variants = built(person, draft, content, line=line, day=today)
    save_content(draft, variants)
    changed = changes_between(before, content_of(draft, variants))
    if moves:
        changed.append(Change.CUSTOMER)
    is_undone = undo_approval(offer, draft, changed, person, now)
    undone = {"undone": changed} if is_undone else {}
    save_change(offer)
    _record(ctx, VERSION_CHANGED.name, offer, version=draft.number, **undone)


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
    offer = offer_for_change(ctx, offer_id, version)
    how = agreed_how(offer, newest_version(offer), ctx.require_person(), ctx.clock.now())
    _send(ctx, offer, how)


@command(
    name="offers.ask_approval",
    description="Oddaje pełną ofertę właścicielowi do decyzji",
    permission=OFFERS_EDIT,
    emits=APPROVAL_ASKED.name,
    idempotent=True,
    human_only=True,
)
def ask_approval(ctx: Context, *, offer_id: UUID, version: int) -> None:
    person, now = ctx.require_person(), ctx.clock.now()
    offer = offer_for_change(ctx, offer_id, version)
    if offer.kind == OfferKind.QUICK:
        raise OfferNeedsNoApprovalError
    move(offer, OfferState.WAITING)
    draft = newest_version(offer)
    require_complete(person, offer, draft, now)
    Approval.objects.create(version=draft, asked_by=person, asked_at=now)
    save_change(offer)
    ctx.record(APPROVAL_ASKED.name, **about(offer), data={"version": draft.number})


@command(
    name="offers.withdraw_approval",
    description="Cofa ofertę od właściciela do poprawy, zanim zdecyduje",
    permission=OFFERS_EDIT,
    emits=APPROVAL_WITHDRAWN.name,
    idempotent=False,
    human_only=True,
)
def withdraw_approval(ctx: Context, *, offer_id: UUID, version: int) -> None:
    offer = offer_for_change(ctx, offer_id, version)
    question = waiting_question(offer)
    decide(question, Decision.WITHDRAWN, ctx.require_person(), ctx.clock.now())
    move(offer, OfferState.DRAFT)
    save_change(offer)
    ctx.record(APPROVAL_WITHDRAWN.name, **about(offer), data={"version": question.version.number})


@command(
    name="offers.approve",
    description="Zatwierdza ofertę; wysyła ją potem osoba prowadząca",
    permission=OFFERS_EDIT,
    emits=OFFER_APPROVED.name,
    idempotent=False,
    human_only=True,
)
def approve_offer(ctx: Context, *, offer_id: UUID, version: int) -> None:
    offer = offer_for_change(ctx, offer_id, version)
    person, now = _approver(ctx), ctx.clock.now()
    question = waiting_question(offer)
    require_complete(person, offer, question.version, now)
    decide(question, Decision.APPROVED, person, now)
    move(offer, OfferState.APPROVED)
    save_change(offer)
    ctx.record(OFFER_APPROVED.name, **about(offer), data=_said(question))


@command(
    name="offers.approve_and_send",
    description="Zatwierdza ofertę i od razu oznacza ją jako wysłaną",
    permission=OFFERS_EDIT,
    emits=VERSION_SENT.name,
    idempotent=True,
    human_only=True,
)
def approve_and_send(ctx: Context, *, offer_id: UUID, version: int) -> None:
    """One event, the same as of any other sending; it says that the decision came with it."""
    ctx.require_right(OFFERS_SEND)
    offer = offer_for_change(ctx, offer_id, version)
    person, now = _approver(ctx), ctx.clock.now()
    decide(waiting_question(offer), Decision.APPROVED, person, now)
    _send(ctx, offer, "WITH_SENDING")


@command(
    name="offers.return",
    description="Odsyła ofertę do poprawy z uwagą",
    permission=OFFERS_EDIT,
    emits=OFFER_RETURNED.name,
    idempotent=False,
    human_only=True,
)
def return_offer(ctx: Context, *, offer_id: UUID, version: int, note: str) -> None:
    offer = offer_for_change(ctx, offer_id, version)
    person, now = _approver(ctx), ctx.clock.now()
    question = waiting_question(offer)
    if not (remark := text_of(note, longest=LONGEST_REMARK)):
        raise OfferNoteMissingError
    decide(question, Decision.RETURNED, person, now, note=remark)
    move(offer, OfferState.DRAFT)
    save_change(offer)
    ctx.record(OFFER_RETURNED.name, **about(offer), data=_said(question))


@command(
    name="offers.set_deputy",
    description="Wskazuje, kto zatwierdza oferty do dnia powrotu",
    permission=OFFERS_APPROVE,
    emits=DEPUTY_SET.name,
    idempotent=True,
    human_only=True,
)
def set_deputy(ctx: Context, *, person_id: UUID, last_day: date) -> UUID:
    owner, today = ctx.require_person(), company_day(ctx.clock.now())
    if not today <= last_day <= today + _LONGEST_LEAVE:
        raise DeputyDaysError
    person = StaffUser.objects.filter(pk=person_id).exclude(pk=owner.pk).first()
    if person is None or not has_permission(person, OFFERS_EDIT):
        raise DeputyError
    now = ctx.clock.now()
    # Two at once would not see each other, and both people could approve.
    StaffUser.objects.select_for_update(no_key=True).get(pk=owner.pk)
    ApprovalDelegate.objects.filter(set_by=owner, ended_at=None).update(ended_at=now)
    added = ApprovalDelegate.objects.create(
        person=person, first_day=today, last_day=last_day, set_by=owner, set_at=now
    )
    ctx.record(
        DEPUTY_SET.name,
        subject=ObjectRef("offer_deputy", added.pk),
        data={
            "person_id": str(person.pk),
            "first_day": today.isoformat(),
            "last_day": last_day.isoformat(),
        },
    )
    return added.pk


@command(
    name="offers.end_deputy",
    description="Kończy zastępstwo w zatwierdzaniu ofert",
    permission=OFFERS_APPROVE,
    emits=DEPUTY_ENDED.name,
    idempotent=False,
    human_only=True,
)
def end_deputy(ctx: Context, *, deputy_id: UUID) -> None:
    """Any approver may do it: it only takes a right away, and the other one may have forgotten."""
    known = ApprovalDelegate.objects.select_for_update().filter(pk=deputy_id, ended_at=None)
    if (current := known.first()) is None:
        raise DeputyMissingError
    current.ended_at = ctx.clock.now()
    current.save()
    ctx.record(
        DEPUTY_ENDED.name,
        subject=ObjectRef("offer_deputy", current.pk),
        data={"person_id": str(current.person_id)},
    )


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
    require_sent_once(offer)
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
        cheaper_way=old.cheaper_way if same_customer else "",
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


def _send(ctx: Context, offer: Offer, how: str) -> None:
    """Every way of sending ends here. `how` tells the log on what ground."""
    person, now = ctx.require_person(), ctx.clock.now()
    move(offer, OfferState.SENT)
    draft = newest_version(offer)
    require_complete(person, offer, draft, now)
    require_ready_for_customer(draft, WayOut.SENDING)
    draft.customer_id, draft.sent_at, draft.sent_by = offer.customer_id, now, person
    draft.save()
    save_change(offer)
    _record(ctx, VERSION_SENT.name, offer, version=draft.number, kind=offer.kind, approval=how)


def _approver(ctx: Context) -> StaffUser:
    """Asked once the offer is locked: while it was not, somebody may have ended the deputy."""
    person = ctx.require_person()
    require_approver(person, company_day(ctx.clock.now()))
    return person


def _said(question: Approval) -> dict[str, object]:
    return {"version": question.version.number, "as_deputy": question.as_deputy}


def _record(ctx: Context, name: str, offer: Offer, **data: object) -> None:
    ctx.record(name, **about(offer), data=data)
