"""An offer for an automation, which has no records of its own. Never for an answer to a person."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from apps.offers.application.content import may_sign
from apps.offers.application.deputies import deputies_on
from apps.offers.application.team import lead_at_work
from apps.offers.models import Approval, Offer
from apps.offers.permissions import OFFERS_APPROVE, OFFERS_SEND_UNAPPROVED
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError

type People = list[StaffUser]


@dataclass(frozen=True, slots=True)
class OfferForRule:
    id: UUID
    number: str
    line: BusinessLine
    answer_due_at: datetime | None


@dataclass(frozen=True, slots=True)
class PeopleOfOffer:
    """Who may be told about an offer; each of them sees it."""

    # Whoever has the right to approve, without the deputies.
    owners: People
    # The owners and whoever stands in for them on that day.
    approvers: People
    # May send without a decision, though they do not decide themselves.
    without_owner: People
    # Whoever leads the offer; without them, whoever has asked for the approval.
    lead: People


def offer_for_rule(offer_id: UUID) -> OfferForRule:
    offer = _found(offer_id)
    return OfferForRule(offer.pk, offer.number, BusinessLine(offer.line), offer.answer_due_at)


def people_of(offer_id: UUID, day: date) -> PeopleOfOffer:
    """Few enough people work here to ask about each of them."""
    offer = _found(offer_id)
    line = BusinessLine(offer.line)
    active = StaffUser.objects.filter(is_active=True).order_by("pk")
    team = [one for one in active if may_sign(one, line)]
    owners = [one for one in team if has_permission(one, OFFERS_APPROVE)]
    named = {one.person_id for one in deputies_on(day)}
    approvers = [one for one in team if one in owners or one.pk in named]
    return PeopleOfOffer(
        owners=owners,
        approvers=approvers,
        without_owner=[
            one
            for one in team
            if one not in approvers and has_permission(one, OFFERS_SEND_UNAPPROVED)
        ],
        lead=[one for one in team if one.pk == _who_leads(offer)],
    )


def person_of(offer_id: UUID, person_id: UUID) -> People:
    """Somebody whom the event names; nobody when they may no longer see the offer."""
    line = BusinessLine(_found(offer_id).line)
    return [one for one in StaffUser.objects.filter(pk=person_id) if may_sign(one, line)]


def _who_leads(offer: Offer) -> UUID | None:
    if lead := lead_at_work(offer):
        return lead.pk
    asked = Approval.objects.filter(version__offer=offer).order_by("-asked_at", "-pk").first()
    return asked.asked_by_id if asked else None


def _found(offer_id: UUID) -> Offer:
    offer = Offer.objects.filter(pk=offer_id).first()
    if offer is None:
        raise RecordDeniedError
    return offer
