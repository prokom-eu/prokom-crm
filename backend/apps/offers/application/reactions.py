"""Who hears about an offer (docs/07 §3). The text names the number and nothing of the customer."""

from contextlib import suppress
from datetime import date, datetime, timedelta
from uuid import UUID

from apps.offers.application.commands import deliver_mail, give_up_mail, keep_pdf
from apps.offers.application.deputies import concerned_by_deputy
from apps.offers.application.errors import MailLostError, MailNotWaitingError, OfferPdfKeptError
from apps.offers.application.events import (
    APPROVAL_ASKED,
    DECISION_DUE,
    DEPUTY_SET,
    LEAD_CHANGED,
    MAIL_ASKED,
    MAIL_FAILED,
    OFFER_APPROVED,
    OFFER_RETURNED,
    SENDING_DUE,
    VERSION_CHANGED,
    VERSION_SENT,
)
from apps.offers.application.mailing import who_asked, why_late
from apps.offers.application.work import (
    OfferForRule,
    People,
    PeopleOfOffer,
    offer_for_rule,
    people_of,
    person_of,
)
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.countdown import Step
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.permissions import MODULE, OFFERS_EDIT
from core.actions.application.context import Context
from core.auth.application.people import name_of
from core.calendar.business_calendar import COMPANY_ZONE, company_day
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.notifications.application.inbox import notify

_REASONS = {
    WithoutReason.ON_THE_ROAD: "Szef w trasie",
    WithoutReason.NO_ANSWER: "Nie odbiera",
    WithoutReason.CUSTOMER_WAITS: "Klient czeka",
    WithoutReason.BY_PHONE: "Ustalone telefonicznie",
    # why: these words may name the customer, so they stay with the offer.
    WithoutReason.OTHER: "inny, opisany przy ofercie",
}
_TO_APPROVERS = {
    Step.ASKED: "Oferta {number} czeka na Twoją decyzję.{until}",
    Step.HALF: "Minęła połowa czasu na decyzję o ofercie {number}.{until}",
    Step.SOON: "Pilne: oferta {number} czeka na Twoją decyzję.{until}",
    Step.LAST: "Oferta {number} może zaraz wyjść bez Ciebie.{until}",
    Step.OVERDUE: "Po terminie: oferta {number} nadal czeka na Twoją decyzję.{until}",
}
# To whoever may send without the owner. The other steps bring them no message, and the one after
# the deadline only when the message before it has not come.
_TO_SENDERS = {
    Step.SOON: "Czas się kończy, szef jeszcze nie zdecydował o ofercie {number}.{until}",
    Step.LAST: "Szef nie zdążył. Ofertę {number} możesz wysłać bez niego.{until}",
    Step.OVERDUE: (
        "Termin minął, a szef nie zdecydował. Ofertę {number} możesz wysłać bez niego.{until}"
    ),
}
# To the lead, by the ground on which somebody else has sent their offer.
_SENT = "Oferta {number} jest wysłana do klienta: {who}."
_TO_LEAD = {
    "APPROVED": _SENT,
    "NOT_NEEDED": _SENT,
    "WITH_SENDING": "Oferta {number} jest zatwierdzona i wysłana: {who}.",
    "BY_SENDER": _SENT,
    "WITHOUT": "Oferta {number} wyszła do klienta bez decyzji szefa: {who}.",
}


@subscriber("offers.tell_about_decision", events={APPROVAL_ASKED.name, DECISION_DUE.name})
def tell_about_decision(event: RecordedEvent, clock: Clock) -> None:
    """With little time left, the first message is already the urgent one."""
    if (told := _offer_of(event)) is None:
        return
    offer, people = told
    data = event.payload["data"]
    step = Step(str(data["step"]))
    said = {"number": offer.number, "until": _until(offer.answer_due_at, event.occurred_at)}
    _tell(event, people.approvers, _TO_APPROVERS[step].format(**said), clock)
    if step in {Step.SOON, Step.LAST} or data.get("opens_sending"):
        _tell(event, people.without_owner, _TO_SENDERS[step].format(**said), clock)


@subscriber("offers.tell_decision", events={OFFER_APPROVED.name, OFFER_RETURNED.name})
def tell_decision(event: RecordedEvent, clock: Clock) -> None:
    if (told := _offer_of(event)) is None:
        return
    offer, people = told
    text = (
        f"Oferta {offer.number} jest zatwierdzona. Wyślij ją do klienta."
        if event.type == OFFER_APPROVED.name
        else f"Oferta {offer.number} wróciła do poprawy. Uwaga jest przy ofercie."
    )
    _tell(event, people.lead, text, clock)


@subscriber("offers.tell_sent", events={VERSION_SENT.name})
def tell_sent(event: RecordedEvent, clock: Clock) -> None:
    how = str(event.payload.get("data", {}).get("approval"))
    if how not in _TO_LEAD or (told := _offer_of(event)) is None:
        return
    offer, people = told
    # An owner reads about an offer sent without them in `tell_sent_without_owner`, with the reason.
    knows = people.owners if how == "WITHOUT" else []
    text = _TO_LEAD[how].format(number=offer.number, who=name_of(event.actor.id))
    _tell(event, [one for one in people.lead if one not in knows], text, clock)


@subscriber("offers.tell_sent_without_owner", events={VERSION_SENT.name})
def tell_sent_without_owner(event: RecordedEvent, clock: Clock) -> None:
    said = event.payload.get("data", {})
    if said.get("approval") != "WITHOUT" or (told := _offer_of(event)) is None:
        return
    offer, people = told
    reason = _REASONS[WithoutReason(str(said["reason"]))]
    text = (
        f"Oferta {offer.number} wyszła bez Twojej zgody: {name_of(event.actor.id)}, "
        f"{_moment(event.occurred_at)}. Powód: {reason}."
    )
    _tell(event, people.owners, text, clock)


@subscriber("offers.tell_undone", events={VERSION_CHANGED.name})
def tell_undone(event: RecordedEvent, clock: Clock) -> None:
    """The lead asks again; whoever approved learns that their word is about another offer."""
    data = event.payload["data"]
    if not data.get("undone") or event.subject is None or (told := _offer_of(event)) is None:
        return
    offer, people = told
    who = name_of(event.actor.id)
    approver = person_of(event.subject.id, UUID(str(data["approved_by"])))
    to_lead = f"{who} zmienia zatwierdzoną ofertę {offer.number}, więc potrzebna jest nowa decyzja."
    to_approver = (
        f"{who} zmienia ofertę {offer.number} po Twoim zatwierdzeniu. "
        "Zatwierdzenie przestaje obowiązywać."
    )
    _tell(event, approver, to_approver, clock)
    _tell(event, [one for one in people.lead if one not in approver], to_lead, clock)


@subscriber("offers.tell_unsent", events={SENDING_DUE.name})
def tell_unsent(event: RecordedEvent, clock: Clock) -> None:
    if (told := _offer_of(event)) is None:
        return
    offer, people = told
    others = [one for one in people.owners if one not in people.lead]
    _tell(event, people.lead, f"Zatwierdzona oferta {offer.number} czeka na wysłanie.", clock)
    _tell(event, others, f"Oferta {offer.number} jest zatwierdzona i jeszcze niewysłana.", clock)


@subscriber("offers.tell_lead", events={LEAD_CHANGED.name})
def tell_lead(event: RecordedEvent, clock: Clock) -> None:
    """Taken: the owners learn who has it. Handed over: the new lead learns that it is theirs."""
    if event.subject is None or (told := _offer_of(event)) is None:
        return
    offer, people = told
    # why from the event: the message may come late, when somebody else leads already.
    who, lead_id = name_of(event.actor.id), UUID(str(event.payload["data"]["person_id"]))
    if lead_id == event.actor.id:
        _tell(event, people.owners, f"{who} zajmuje się ofertą {offer.number}.", clock)
    else:
        new_lead = person_of(event.subject.id, lead_id)
        _tell(event, new_lead, f"{who} oddaje Ci prowadzenie oferty {offer.number}.", clock)


@subscriber("offers.tell_deputy", events={DEPUTY_SET.name})
def tell_deputy(event: RecordedEvent, clock: Clock) -> None:
    """Also whoever has set it: if it was not them, this is the only sign."""
    said = event.payload["data"]
    person_id, last_day = UUID(str(said["person_id"])), date.fromisoformat(str(said["last_day"]))
    text = (
        f"{name_of(person_id)} zatwierdza oferty do {last_day:%d.%m.%Y} włącznie. "
        f"Zastępstwo ustawia: {name_of(event.actor.id)}."
    )
    notify(
        event,
        recipients=concerned_by_deputy(person_id),
        text=text,
        clock=clock,
        module=MODULE.code,
        even_disabled=True,
    )


@subscriber("offers.print_sent", events={VERSION_SENT.name})
def print_sent(event: RecordedEvent, clock: Clock) -> None:
    """A delivery counts its attempts and waits longer after each, so a broken printout or a
    computer without the engine holds nothing back. Also with the module turned off: the data stay
    complete.
    """
    if event.subject is None:
        return
    ctx = Context.for_reaction(event, granted={OFFERS_EDIT}, clock=clock)
    with suppress(OfferPdfKeptError):
        keep_pdf(ctx, offer_id=event.subject.id, number=int(str(event.payload["data"]["version"])))


# Long enough for a mailbox that is out of order, short enough to call the customer the same day.
GIVE_UP_AFTER = timedelta(hours=2)
_NOT_MAILED = {
    WhyNotMailed.ADDRESS: "nie ma takiego adresu. Sprawdź go i wyślij jeszcze raz.",
    WhyNotMailed.REJECTED: "serwer poczty go nie przyjął. Wyślij ofertę ze swojej skrzynki.",
    WhyNotMailed.CHANGED: "oferta zmieniła się, zanim mail wyszedł.",
    WhyNotMailed.STOPPED: "wysyłanie ofert jest wyłączone.",
    WhyNotMailed.NO_FILE: "nie udało się przygotować pliku PDF. Daj klientowi link.",
    WhyNotMailed.LATE: (
        "poczta nie działa od dłuższego czasu. Zadzwoń do klienta albo wyślij ofertę ze swojej "
        "skrzynki."
    ),
}


@subscriber("offers.send_mail", events={MAIL_ASKED.name})
def send_asked_mail(event: RecordedEvent, clock: Clock) -> None:
    """Tries again like `print_sent`, but not for ever: an offer that comes after days harms.

    why the time comes first: after a long break of the system, the first try could still succeed.
    """
    if event.subject is None:
        return
    ctx = Context.for_reaction(event, granted={OFFERS_EDIT}, clock=clock)
    offer_id, mail_id = event.subject.id, UUID(str(event.payload["data"]["mail_id"]))
    with suppress(MailNotWaitingError):
        is_late = clock.now() >= event.occurred_at + GIVE_UP_AFTER
        why = why_late(mail_id) if is_late else _not_delivered(ctx, offer_id, mail_id)
        if why:
            give_up_mail(ctx, offer_id=offer_id, mail_id=mail_id, why=why)


def _not_delivered(ctx: Context, offer_id: UUID, mail_id: UUID) -> WhyNotMailed | None:
    try:
        deliver_mail(ctx, offer_id=offer_id, mail_id=mail_id)
    except MailLostError as error:
        return error.why
    return None


@subscriber("offers.tell_mail_failed", events={MAIL_FAILED.name})
def tell_mail_failed(event: RecordedEvent, clock: Clock) -> None:
    """To whoever has sent it: until they know, the customer waits for nothing."""
    if event.subject is None:
        return
    data, number = event.payload["data"], offer_for_rule(event.subject.id).number
    why = WhyNotMailed(str(data["why"]))
    text = (
        f"Nie wiemy, czy mail z ofertą {number} doszedł. Zapytaj klienta, zanim wyślesz go drugi "
        "raz."
        if why == WhyNotMailed.UNKNOWN
        else f"Mail z ofertą {number} nie doszedł: {_NOT_MAILED[why]}"
    )
    sender = who_asked(UUID(str(data["mail_id"])))
    _tell(event, person_of(event.subject.id, sender), text, clock)


def _offer_of(event: RecordedEvent) -> tuple[OfferForRule, PeopleOfOffer] | None:
    if event.subject is None:
        return None
    day = company_day(event.occurred_at)
    return offer_for_rule(event.subject.id), people_of(event.subject.id, day)


def _tell(event: RecordedEvent, people: People, text: str, clock: Clock) -> None:
    """Nobody hears about what they have just done themselves."""
    others = [one for one in people if one.pk != event.actor.id]
    notify(event, recipients=others, text=text, clock=clock, module=MODULE.code)


def _until(due_at: datetime | None, now: datetime) -> str:
    if due_at is None:
        return ""
    is_today = company_day(due_at) == company_day(now)
    hour = f"{due_at.astimezone(COMPANY_ZONE):%H:%M}" if is_today else _moment(due_at)
    return f" Klient czeka do {hour}."


def _moment(at: datetime) -> str:
    return f"{at.astimezone(COMPANY_ZONE):%d.%m.%Y, %H:%M}"
