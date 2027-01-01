"""A link that opens one version of one offer, without an account (docs/07 §5).

The link works to the last day of the offer. Whether it may open at all is asked each time, so a
change after the approval closes it.
"""

from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
from secrets import token_urlsafe

from django.conf import settings
from django.db import transaction

from apps.offers.application.errors import (
    OfferLinkClosedError,
    OfferLinkExpiredError,
    OfferLinkUnknownError,
    OfferNotApprovedError,
    OfferNotSentError,
)
from apps.offers.application.leaving import require_ready_for_customer
from apps.offers.application.page import CustomerPage, page_for_customer
from apps.offers.application.rules import company
from apps.offers.domain.approval import WayOut
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer, OfferLink, OfferVersion
from core.auth.application.encryption import decrypt, encrypt
from core.calendar.business_calendar import company_day

_BYTES = 32
_PURPOSE = "offers.link"


@dataclass(frozen=True, slots=True)
class OpenedOffer:
    page: CustomerPage = field(repr=False)
    # The customer has got a newer version, under another link.
    has_newer: bool


def require_ready_for_link(version: OfferVersion) -> None:
    """A quick offer needs no approval, so until it goes out it is only somebody's draft."""
    if version.offer.kind == OfferKind.QUICK and not version.sent_at:
        raise OfferNotSentError
    require_ready_for_customer(version, WayOut.LINK)


def ensure_link(version: OfferVersion, now: datetime) -> None:
    """One for a version, for ever. The offer has to be locked."""
    if OfferLink.objects.filter(version=version).exists():
        return
    token = token_urlsafe(_BYTES)
    OfferLink.objects.create(
        version=version,
        token_digest=_digest_of(token),
        token_sealed=encrypt(token, purpose=_PURPOSE),
        made_at=now,
    )


def address_of(version: OfferVersion) -> str:
    """Empty when there is no link, or when the key that sealed it is gone."""
    link = OfferLink.objects.filter(version=version).first()
    token = decrypt(link.token_sealed, purpose=_PURPOSE) if link else None
    return f"{settings.PANEL_ORIGIN}/oferta/{token}" if token else ""


@transaction.atomic
def offer_under(token: str, *, now: datetime) -> OpenedOffer:
    link = OfferLink.objects.filter(token_digest=_digest_of(token)).first()
    if link is None:
        raise OfferLinkUnknownError
    version = OfferVersion.objects.select_related("offer", "issuer").get(pk=link.version_id)
    if not version.sent_at:
        # why: a price saved between the question and the reading would go out unapproved.
        Offer.objects.select_for_update().get(pk=version.offer_id)
        version.refresh_from_db()
    contact = {"phone": company().phone, "email": company().email}
    if company_day(now) > version.valid_until:
        raise OfferLinkExpiredError(valid_until=version.valid_until, **contact)
    try:
        require_ready_for_link(version)
    except (OfferNotApprovedError, OfferNotSentError) as error:
        raise OfferLinkClosedError(**contact) from error
    newer = version.offer.versions.filter(number__gt=version.number, sent_at__isnull=False)
    return OpenedOffer(page_for_customer(version), newer.exists())


def _digest_of(token: str) -> str:
    # why: a plain digest is enough, unlike for a password: nobody guesses 256 random bits.
    return sha256(token.encode()).hexdigest()
