from collections.abc import Mapping, Sequence
from datetime import date, datetime, timedelta
from uuid import UUID

from apps.offers.application.approvals import agreed_how, decide, waiting_question
from apps.offers.application.content import (
    added,
    built,
    copied,
    counted,
    counted_again,
    may_sign,
    rewritten,
    text_of,
)
from apps.offers.application.deadlines import (
    is_ending,
    is_long_unsent,
    opens_sending,
    reached_step,
    tell,
    told_step,
)
from apps.offers.application.deputies import require_approver
from apps.offers.application.drafts import Draft, open_draft, save_draft
from apps.offers.application.dto import LineData, VersionData
from apps.offers.application.errors import (
    DeputyDaysError,
    DeputyError,
    DeputyMissingError,
    NothingToTellError,
    OfferAlreadyOpenedError,
    OfferAnswerDueError,
    OfferChangedError,
    OfferCommentEmptyError,
    OfferCustomerChangedError,
    OfferFrozenError,
    OfferLineChangedError,
    OfferLineUnknownError,
    OfferLinkHiddenError,
    OfferLinkUnreadableError,
    OfferNeedsNoApprovalError,
    OfferNoteMissingError,
    OfferNotSentError,
    OfferPdfKeptError,
    OfferReasonMissingError,
    OfferStillValidError,
    OfferTakenError,
    OfferUnchangedError,
    OfferVariantMissingError,
    OwnUnapprovedError,
    UnapprovedSeenError,
)
from apps.offers.application.events import (
    ANSWER_DUE_SET,
    APPROVAL_ASKED,
    APPROVAL_OPENED,
    APPROVAL_WITHDRAWN,
    COMMENT_ADDED,
    DECISION_DUE,
    DEPUTY_ENDED,
    DEPUTY_SET,
    LEAD_CHANGED,
    LINK_GIVEN,
    MAIL_ASKED,
    MAIL_FAILED,
    MAIL_SENT,
    MEMBER_JOINED,
    OFFER_ACCEPTED,
    OFFER_APPROVED,
    OFFER_CREATED,
    OFFER_ENDING,
    OFFER_EXPIRED,
    OFFER_REJECTED,
    OFFER_RETURNED,
    PDF_MADE,
    SENDING_DUE,
    UNAPPROVED_SEEN,
    VERSION_ADDED,
    VERSION_CHANGED,
    VERSION_SENT,
)
from apps.offers.application.leaving import approvals_in_force, require_ready_for_customer
from apps.offers.application.links import (
    address_of,
    close_links,
    ensure_link,
    require_open_link,
    require_ready_for_link,
)
from apps.offers.application.mailing import (
    MailData,
    keep_mail,
    require_still_wanted,
    require_worth_mailing,
    send_out,
    waiting_mail,
)
from apps.offers.application.page import keep_names, page_for_customer, page_for_staff
from apps.offers.application.printing import stored_pdf
from apps.offers.application.rules import valid_until
from apps.offers.application.team import colleague, lead_at_work, lead_of, make_lead, require_lead
from apps.offers.application.writing import (
    about,
    chosen_variant,
    customer_changed,
    locked_offer,
    move,
    new_answer_due,
    new_offer,
    newest_version,
    offer_for_change,
    open_case,
    ref,
    require_complete,
    require_in_force,
    require_open_case,
    require_sent_once,
    save_change,
    save_content,
    unlocked_offer,
    win_case,
)
from apps.offers.domain.approval import Change, Decision, WayOut, WithoutReason
from apps.offers.domain.countdown import Reached, Step
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.domain.states import OfferKind, OfferState, OfferStateError
from apps.offers.domain.team import Part
from apps.offers.models import (
    Approval,
    ApprovalDelegate,
    Offer,
    OfferComment,
    OfferLine,
    OfferMember,
    OfferPdf,
    OfferVariant,
    OfferVersion,
    UnapprovedSend,
)
from apps.offers.permissions import (
    OFFERS_APPROVE,
    OFFERS_EDIT,
    OFFERS_SEND,
    OFFERS_SEND_UNAPPROVED,
)
from core.actions.application.command import command
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.domain.ids import ObjectRef
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError

LONGEST_WHY, LONGEST_REMARK, LONGEST_COMMENT = 500, 1000, 5000
_LONGEST_LEAVE, _LONGEST_WAIT = timedelta(days=60), timedelta(days=90)


@command(
    name="offers.create",
    description="Zakłada pustą ofertę w sprawie i nadaje jej numer",
    permission=OFFERS_EDIT,
    emits=OFFER_CREATED.name,
    idempotent=True,
    human_only=True,
)
def create_offer(ctx: Context, *, case_id: UUID, kind: OfferKind, is_to_take: bool = False) -> UUID:
    """Whoever makes it leads it, unless they leave it for somebody else to take."""
    case = open_case(ctx.require_person(), case_id)
    offer, first = new_offer(ctx, case, kind)
    if not is_to_take:
        make_lead(offer, ctx.require_person(), ctx.clock.now())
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
    offer = offer_for_change(ctx, offer_id, version)
    draft = open_draft(ctx, offer)
    moves = takes_customer_of_case and customer_changed(offer, draft.case.customer_id)
    if takes_customer_of_case:
        offer.customer_id = draft.case.customer_id
    variants = built(draft.person, draft.version, content, line=draft.line, day=draft.day)
    undone = save_draft(draft, variants, also=[Change.CUSTOMER] if moves else [])
    _record(ctx, VERSION_CHANGED.name, offer, version=draft.version.number, **undone)


@command(
    name="offers.save_line",
    description="Zapisuje jedną pozycję oferty i liczy sumy",
    permission=OFFERS_EDIT,
    emits=VERSION_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def save_line(ctx: Context, *, offer_id: UUID, line_version: int, line: LineData) -> None:
    """Two people write two lines at once and both stay; the version is of the line."""
    draft = open_draft(ctx, locked_offer(ctx, offer_id))
    known = _line_as_seen(draft, line.id, line_version)
    rewritten(draft.person, known, line, day=draft.day)
    _save_lines(ctx, draft, {one.variant.pk: one.lines for one in draft.saved}, known.pk)


@command(
    name="offers.add_line",
    description="Dopisuje pozycję na końcu wariantu oferty i liczy sumy",
    permission=OFFERS_EDIT,
    emits=VERSION_CHANGED.name,
    idempotent=True,
    human_only=True,
)
def add_line(ctx: Context, *, offer_id: UUID, variant_id: UUID, line: LineData) -> UUID:
    draft = open_draft(ctx, locked_offer(ctx, offer_id))
    lines = {one.variant.pk: one.lines for one in draft.saved}
    if variant_id not in lines:
        # Saving the whole offer writes the variants anew, so an older screen may name one gone.
        if OfferVariant.objects.filter(pk=variant_id).exists():
            raise OfferVariantMissingError
        raise OfferChangedError
    new = added(draft.person, line, line=draft.line, day=draft.day)
    _save_lines(ctx, draft, {**lines, variant_id: (*lines[variant_id], new)}, new.pk)
    return new.pk


@command(
    name="offers.remove_line",
    description="Zdejmuje pozycję z oferty i liczy sumy",
    permission=OFFERS_EDIT,
    emits=VERSION_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def remove_line(ctx: Context, *, offer_id: UUID, line_id: UUID, line_version: int) -> None:
    draft = open_draft(ctx, locked_offer(ctx, offer_id))
    known = _line_as_seen(draft, line_id, line_version)
    left = {
        one.variant.pk: tuple(line for line in one.lines if line is not known)
        for one in draft.saved
    }
    _save_lines(ctx, draft, left, known.pk)


@command(
    name="offers.take",
    description="Bierze ofertę, której nikt jeszcze nie prowadzi",
    permission=OFFERS_EDIT,
    emits=LEAD_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def take_offer(ctx: Context, *, offer_id: UUID) -> None:
    """Two people at once: the second one learns who was first."""
    offer, person = locked_offer(ctx, offer_id), ctx.require_person()
    lead = lead_of(offer)
    if lead == person:
        raise OfferUnchangedError
    if lead_at_work(offer):
        raise OfferTakenError
    _give_lead(ctx, offer, person, previous=lead)


@command(
    name="offers.join",
    description="Dołącza do pracy nad ofertą jako osoba pomagająca",
    permission=OFFERS_EDIT,
    emits=MEMBER_JOINED.name,
    idempotent=False,
    human_only=True,
)
def join_offer(ctx: Context, *, offer_id: UUID) -> None:
    offer, person = locked_offer(ctx, offer_id), ctx.require_person()
    if offer.members.filter(person=person).exists():
        raise OfferUnchangedError
    OfferMember.objects.create(offer=offer, person=person, part=Part.HELP, since=ctx.clock.now())
    _record(ctx, MEMBER_JOINED.name, offer, person_id=str(person.pk))


@command(
    name="offers.hand_over",
    description="Oddaje prowadzenie oferty innej osobie",
    permission=OFFERS_EDIT,
    emits=LEAD_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def hand_over(ctx: Context, *, offer_id: UUID, person_id: UUID) -> None:
    offer = locked_offer(ctx, offer_id)
    require_lead(offer, ctx.require_person(), ctx.clock.now())
    lead, person = lead_of(offer), colleague(offer, person_id)
    if lead == person:
        raise OfferUnchangedError
    _give_lead(ctx, offer, person, previous=lead)


@command(
    name="offers.comment",
    description="Dodaje wpis do wewnętrznej rozmowy o ofercie",
    permission=OFFERS_EDIT,
    emits=COMMENT_ADDED.name,
    idempotent=True,
    human_only=True,
)
def add_comment(ctx: Context, *, offer_id: UUID, text: str, line_id: UUID | None = None) -> UUID:
    offer = locked_offer(ctx, offer_id)
    if not (written := text_of(text, longest=LONGEST_COMMENT)):
        raise OfferCommentEmptyError
    if line_id and not OfferLine.objects.filter(pk=line_id, variant__version__offer=offer):
        raise OfferLineUnknownError
    new = OfferComment.objects.create(
        offer=offer,
        author=ctx.require_person(),
        text=written,
        line_id=line_id,
        created_at=ctx.clock.now(),
    )
    about_line = {"line_id": str(line_id)} if line_id else {}
    _record(ctx, COMMENT_ADDED.name, offer, comment_id=str(new.pk), **about_line)
    return new.pk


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
    make_lead(offer, ctx.require_person(), ctx.clock.now())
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
def mark_sent(ctx: Context, *, offer_id: UUID, version: int, mail: MailData | None = None) -> None:
    offer = offer_for_change(ctx, offer_id, version)
    how = agreed_how(offer, newest_version(offer), ctx.require_person(), ctx.clock.now())
    _send(ctx, offer, how, mail)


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
    question = Approval(version=draft, asked_by=person, asked_at=now)
    # why: with little time left the first message already says so, and no reminder repeats it.
    reached = reached_step(offer, question, now)
    tell(question, reached)
    save_change(offer)
    late = opens_sending(Step.ASKED, reached.step)
    _record(ctx, APPROVAL_ASKED.name, offer, version=draft.number, step=reached.step, **late)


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
    question, person, now = waiting_question(offer), ctx.require_person(), ctx.clock.now()
    require_lead(offer, person, now)
    decide(question, Decision.WITHDRAWN, person, now)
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
def approve_and_send(
    ctx: Context, *, offer_id: UUID, version: int, mail: MailData | None = None
) -> None:
    """One event, the same as of any other sending; it says that the decision came with it."""
    ctx.require_right(OFFERS_SEND)
    offer = offer_for_change(ctx, offer_id, version)
    person, now = _approver(ctx), ctx.clock.now()
    decide(waiting_question(offer), Decision.APPROVED, person, now)
    _send(ctx, offer, "WITH_SENDING", mail)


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
    name="offers.send_unapproved",
    description="Wysyła ofertę bez decyzji właściciela, z podanym powodem",
    permission=OFFERS_SEND_UNAPPROVED,
    emits=VERSION_SENT.name,
    idempotent=True,
    human_only=True,
)
def send_unapproved(  # noqa: PLR0913 why: one sending, every part of it named
    ctx: Context,
    *,
    offer_id: UUID,
    version: int,
    reason: WithoutReason,
    words: str = "",
    mail: MailData | None = None,
) -> None:
    """Only a person ever does it: the system proposes it before the deadline and no more."""
    ctx.require_right(OFFERS_SEND)
    person, now = ctx.require_person(), ctx.clock.now()
    offer = offer_for_change(ctx, offer_id, version)
    question = waiting_question(offer)
    own_words = text_of(words, longest=LONGEST_WHY)
    if reason == WithoutReason.OTHER and not own_words:
        raise OfferReasonMissingError
    decide(question, Decision.BYPASSED, person, now)
    UnapprovedSend.objects.create(
        version=question.version,
        reason=reason,
        words=own_words,
        sent_by=person,
        sent_at=now,
        answer_due_at=offer.answer_due_at,
    )
    _send(ctx, offer, "WITHOUT", mail, reason=reason)


@command(
    name="offers.note_unapproved_seen",
    description="Oznacza, że właściciel widział ofertę wysłaną bez niego",
    permission=OFFERS_APPROVE,
    emits=UNAPPROVED_SEEN.name,
    idempotent=False,
    human_only=True,
)
def note_unapproved_seen(ctx: Context, *, offer_id: UUID, number: int) -> None:
    """`number` is the version that went out, because the offer may already have a newer one."""
    person, offer = ctx.require_person(), locked_offer(ctx, offer_id)
    unseen = UnapprovedSend.objects.filter(version__offer=offer, version__number=number)
    if (sent := unseen.filter(seen_at=None).first()) is None:
        raise UnapprovedSeenError
    if sent.sent_by_id == person.pk:
        raise OwnUnapprovedError
    sent.seen_at, sent.seen_by = ctx.clock.now(), person
    sent.save()
    _record(ctx, UNAPPROVED_SEEN.name, offer, version=number)


@command(
    name="offers.note_opening",
    description="Zapisuje, że właściciel otworzył ofertę, która na niego czeka",
    permission=OFFERS_EDIT,
    emits=APPROVAL_OPENED.name,
    idempotent=False,
    human_only=True,
)
def note_opening(ctx: Context, *, offer_id: UUID) -> None:
    offer = locked_offer(ctx, offer_id)
    question, person = waiting_question(offer), _approver(ctx)
    if question.opened_at:
        raise OfferAlreadyOpenedError
    question.opened_at, question.opened_by = ctx.clock.now(), person
    question.save()
    _record(ctx, APPROVAL_OPENED.name, offer, version=question.version.number)


@command(
    name="offers.set_answer_due",
    description="Zapisuje godzinę, do której klient czeka na ofertę",
    permission=OFFERS_EDIT,
    emits=ANSWER_DUE_SET.name,
    idempotent=False,
    human_only=True,
)
def set_answer_due(ctx: Context, *, offer_id: UUID, answer_due_at: datetime) -> None:
    """It changes nothing that the owner is reading, so it does not count as a save."""
    offer, now = locked_offer(ctx, offer_id), ctx.clock.now()
    if offer.state not in {OfferState.DRAFT, OfferState.WAITING, OfferState.APPROVED}:
        raise OfferFrozenError
    if offer.kind == OfferKind.QUICK or not now < answer_due_at <= now + _LONGEST_WAIT:
        raise OfferAnswerDueError
    if offer.state == OfferState.WAITING:
        # The owner races against it, so a helper does not move it behind their backs.
        require_lead(offer, ctx.require_person(), now)
    offer.answer_due_at, offer.answer_due_is_exact = answer_due_at, True
    offer.save()
    if offer.state == OfferState.WAITING:
        # The steps are counted anew; those that have passed come as one message.
        tell(waiting_question(offer), Reached(Step.ASKED))
    _record(ctx, ANSWER_DUE_SET.name, offer, answer_due_at=answer_due_at.isoformat())


@command(
    name="offers.remind_decision",
    description="Przypomina, że oferta czeka na decyzję, a czas ucieka",
    permission=OFFERS_EDIT,
    emits=DECISION_DUE.name,
    idempotent=False,
    human_only=False,
)
def remind_decision(ctx: Context, *, offer_id: UUID) -> None:
    """Each step once. After the deadline the offer still waits: nothing here sends it."""
    offer = locked_offer(ctx, offer_id)
    question = waiting_question(offer)
    require_open_case(offer)
    reached = reached_step(offer, question, ctx.clock.now())
    told = told_step(question)
    if offer.answer_due_at is None or reached.order <= told.order:
        raise NothingToTellError
    tell(question, reached)
    _record(
        ctx,
        DECISION_DUE.name,
        offer,
        version=question.version.number,
        step=reached.step,
        count=reached.count,
        answer_due_at=offer.answer_due_at.isoformat(),
        **opens_sending(told.step, reached.step),
    )


@command(
    name="offers.remind_sending",
    description="Przypomina, że zatwierdzonej oferty nikt jeszcze nie wysłał",
    permission=OFFERS_EDIT,
    emits=SENDING_DUE.name,
    idempotent=False,
    human_only=False,
)
def remind_sending(ctx: Context, *, offer_id: UUID) -> None:
    """Once for each approval, after an hour of work."""
    offer, now = locked_offer(ctx, offer_id), ctx.clock.now()
    if offer.state != OfferState.APPROVED:
        raise OfferStateError(state=offer.state)
    approval = approvals_in_force(newest_version(offer)).get()
    if approval.unsent_told_at or not is_long_unsent(approval, now):
        raise NothingToTellError
    require_open_case(offer)
    approval.unsent_told_at = now
    approval.save()
    _record(ctx, SENDING_DUE.name, offer, version=approval.version.number)


@command(
    name="offers.remind_ending",
    description="Przypomina, że ważność oferty u klienta zaraz się kończy",
    permission=OFFERS_EDIT,
    emits=OFFER_ENDING.name,
    idempotent=False,
    human_only=False,
)
def remind_ending(ctx: Context, *, offer_id: UUID) -> None:
    """Once for each version that the customer has got."""
    offer = locked_offer(ctx, offer_id)
    if offer.state != OfferState.SENT:
        raise OfferStateError(state=offer.state)
    version = newest_version(offer)
    if offer.ending_told_for == version.number or not is_ending(
        version, company_day(ctx.clock.now())
    ):
        raise NothingToTellError
    require_open_case(offer)
    offer.ending_told_for = version.number
    offer.save()
    valid_until_day = version.valid_until.isoformat()
    _record(ctx, OFFER_ENDING.name, offer, version=version.number, valid_until=valid_until_day)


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
    # The customer waits again. The promise of the case was about the first offer, so it is over.
    offer.answer_due_at = new_answer_due(OfferKind(offer.kind), case.line, now)
    offer.answer_due_is_exact = False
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
    refused = newest_version(offer)
    close_links(refused, ctx.clock.now())
    _record(ctx, OFFER_REJECTED.name, offer, version=refused.number)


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


@command(
    name="offers.make_link",
    description="Daje link, pod którym klient otwiera ofertę bez konta",
    permission=OFFERS_SEND,
    emits=LINK_GIVEN.name,
    idempotent=False,
    human_only=True,
)
def make_link(ctx: Context, *, offer_id: UUID, number: int) -> str:
    """The same link every time. Only versions from before the links have none yet."""
    offer = locked_offer(ctx, offer_id)
    version = _version_to_give(ctx, offer, number)
    address = _readable_link(version, ctx.clock.now())
    _record(ctx, LINK_GIVEN.name, offer, version=number)
    return address


@command(
    name="offers.send_mail",
    description="Wysyła klientowi mail z wysłaną wersją oferty, także drugi raz",
    permission=OFFERS_SEND,
    emits=MAIL_ASKED.name,
    idempotent=True,
    human_only=True,
)
def send_mail(ctx: Context, *, offer_id: UUID, number: int, mail: MailData) -> UUID:
    offer = locked_offer(ctx, offer_id)
    version, now = _version_to_give(ctx, offer, number), ctx.clock.now()
    require_worth_mailing(version, now)
    _readable_link(version, now)
    kept = keep_mail(version, mail, ctx.require_person(), now)
    _record(ctx, MAIL_ASKED.name, offer, version=number, mail_id=str(kept.pk))
    return kept.pk


@command(
    name="offers.deliver_mail",
    description="Oddaje serwerowi poczty mail, o który poprosił człowiek",
    permission=OFFERS_EDIT,
    emits=MAIL_SENT.name,
    idempotent=False,
    human_only=False,
)
def deliver_mail(ctx: Context, *, offer_id: UUID, mail_id: UUID) -> None:
    """Chooses neither the address nor the words: both stay as the person has sent them.

    why without a lock on the offer: nobody should wait for a mailbox to refuse or to change it.
    """
    offer = unlocked_offer(ctx, offer_id)
    mail, now = waiting_mail(offer, mail_id), ctx.clock.now()
    require_still_wanted(mail, now)
    send_out(mail)
    mail.went_out_at = now
    mail.save(update_fields=["went_out_at"])
    _record(ctx, MAIL_SENT.name, offer, version=mail.version.number, mail_id=str(mail_id))


@command(
    name="offers.give_up_mail",
    description="Kończy próby wysłania maila, który nie może dojść",
    permission=OFFERS_EDIT,
    emits=MAIL_FAILED.name,
    idempotent=False,
    human_only=False,
)
def give_up_mail(ctx: Context, *, offer_id: UUID, mail_id: UUID, why: WhyNotMailed) -> None:
    offer = unlocked_offer(ctx, offer_id)
    mail = waiting_mail(offer, mail_id)
    mail.failed_at, mail.failed_because = ctx.clock.now(), why
    mail.save(update_fields=["failed_at", "failed_because"])
    said = {"version": mail.version.number, "mail_id": str(mail_id), "why": why}
    _record(ctx, MAIL_FAILED.name, offer, **said)


@command(
    name="offers.keep_pdf",
    description="Zapisuje plik PDF wysłanej wersji; później się nie zmienia",
    permission=OFFERS_EDIT,
    emits=PDF_MADE.name,
    idempotent=False,
    human_only=False,
)
def keep_pdf(ctx: Context, *, offer_id: UUID, number: int) -> None:
    """Prints it here and takes no file: whoever could name a content would also read it.

    why without a lock on the offer: a version that went out never changes, and nobody should wait
    for a printer. The database keeps one file for a version.
    """
    offer = unlocked_offer(ctx, offer_id)
    version = offer.versions.select_related("offer", "issuer").filter(number=number).first()
    if version is None or not version.sent_at:
        raise OfferNotSentError
    if OfferPdf.objects.filter(version=version).exists():
        raise OfferPdfKeptError
    sha256, size = stored_pdf(version)
    OfferPdf.objects.create(version=version, sha256=sha256, size=size, made_at=ctx.clock.now())
    _record(ctx, PDF_MADE.name, offer, version=number)


def _line_as_seen(draft: Draft, line_id: UUID | None, line_version: int) -> OfferLine:
    """Also a line that is no longer there has changed since the person saw it."""
    lines = {line.pk: line for one in draft.saved for line in one.lines}
    known = lines.get(line_id) if line_id else None
    if known is None or known.version != line_version:
        raise OfferLineChangedError
    return known


def _save_lines(
    ctx: Context, draft: Draft, lines: Mapping[UUID, Sequence[OfferLine]], line_id: UUID
) -> None:
    variants = [
        counted_again(draft.version, one, lines[one.variant.pk], day=draft.day)
        for one in draft.saved
    ]
    undone = save_draft(draft, variants)
    said = {"version": draft.version.number, "line_id": str(line_id), **undone}
    _record(ctx, VERSION_CHANGED.name, draft.offer, **said)


def _give_lead(
    ctx: Context, offer: Offer, person: StaffUser, *, previous: StaffUser | None
) -> None:
    make_lead(offer, person, ctx.clock.now())
    before = {"previous_id": str(previous.pk)} if previous else {}
    _record(ctx, LEAD_CHANGED.name, offer, person_id=str(person.pk), **before)


def _send(ctx: Context, offer: Offer, how: str, mail: MailData | None, **more: object) -> None:
    """Every way of sending ends here. `how` tells the log on what ground."""
    person, now = ctx.require_person(), ctx.clock.now()
    move(offer, OfferState.SENT)
    draft = newest_version(offer)
    require_complete(person, offer, draft, now)
    require_ready_for_customer(draft, WayOut.SENDING)
    draft.customer_id, draft.sent_at, draft.sent_by = offer.customer_id, now, person
    keep_names(draft)
    draft.save()
    ensure_link(draft, now)
    save_change(offer)
    said = {"version": draft.number, "kind": offer.kind, "approval": how}
    _record(ctx, VERSION_SENT.name, offer, **said, **more)
    if mail:
        send_mail(ctx, offer_id=offer.pk, number=draft.number, mail=mail)


def _version_to_give(ctx: Context, offer: Offer, number: int) -> OfferVersion:
    """One that the customer has already got, or may still get."""
    version = offer.versions.select_related("offer", "issuer").filter(number=number).first()
    if version is None:
        raise RecordDeniedError
    require_ready_for_link(version)
    require_in_force(version, company_day(ctx.clock.now()))
    require_open_link(version)
    # Whoever gives the page to somebody could read it there.
    if page_for_staff(ctx.require_person(), version) != page_for_customer(version):
        raise OfferLinkHiddenError
    return version


def _readable_link(version: OfferVersion, now: datetime) -> str:
    ensure_link(version, now)
    if address := address_of(version):
        return address
    raise OfferLinkUnreadableError


def _approver(ctx: Context) -> StaffUser:
    """Asked once the offer is locked: while it was not, somebody may have ended the deputy."""
    person = ctx.require_person()
    require_approver(person, company_day(ctx.clock.now()))
    return person


def _said(question: Approval) -> dict[str, object]:
    return {"version": question.version.number, "as_deputy": question.as_deputy}


def _record(ctx: Context, name: str, offer: Offer, **data: object) -> None:
    ctx.record(name, **about(offer), data=data)
