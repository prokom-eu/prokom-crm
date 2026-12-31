"""Who leads an offer and who helps (docs/07 §3)."""

from datetime import datetime
from uuid import UUID

from apps.offers.application.content import may_sign
from apps.offers.application.deputies import may_approve
from apps.offers.application.errors import OfferNotLeadError, OfferPersonError
from apps.offers.domain.team import Part
from apps.offers.models import Offer, OfferMember
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.domain.lines import BusinessLine


def lead_of(offer: Offer) -> StaffUser | None:
    found = offer.members.filter(part=Part.LEAD).select_related("person").first()
    return found.person if found else None


def lead_at_work(offer: Offer) -> StaffUser | None:
    """Nobody when the lead has left the company or works with this line no more.

    Otherwise their offer would wait for ever.
    """
    lead = lead_of(offer)
    return lead if lead and may_sign(lead, BusinessLine(offer.line)) else None


def make_lead(offer: Offer, person: StaffUser, now: datetime) -> None:
    """Whoever led it before stays and helps."""
    offer.members.filter(part=Part.LEAD).update(part=Part.HELP)
    OfferMember.objects.update_or_create(
        offer=offer,
        person=person,
        defaults={"part": Part.LEAD},
        create_defaults={"part": Part.LEAD, "since": now},
    )


def require_lead(offer: Offer, person: StaffUser, now: datetime) -> None:
    """Or somebody who approves offers. With nobody in the lead, anybody from the line."""
    if lead_at_work(offer) in {None, person} or may_approve(person, company_day(now)):
        return
    raise OfferNotLeadError


def colleague(offer: Offer, person_id: UUID) -> StaffUser:
    """Only somebody who can work on this offer."""
    person = StaffUser.objects.filter(pk=person_id).first()
    if person is None or not may_sign(person, BusinessLine(offer.line)):
        raise OfferPersonError
    return person
