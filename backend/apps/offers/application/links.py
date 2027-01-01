"""A link that opens one version of one offer, without an account (docs/07 §5).

Only a sent version has one. It never changes again, so a link cannot start to show another price
or another customer.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from django.conf import settings
from django.db.models import QuerySet

from apps.customers.application.work import same_customer
from apps.offers.application.errors import (
    OfferLinkExpiredError,
    OfferLinkOverError,
    OfferLinkUnknownError,
    OfferNotSentError,
    OfferRefusedError,
)
from apps.offers.application.leaving import require_ready_for_customer
from apps.offers.application.page import CustomerPage, page_for_customer
from apps.offers.application.rules import company
from apps.offers.domain.approval import WayOut
from apps.offers.domain.states import OfferState
from apps.offers.models import OfferLink, OfferVersion
from core.auth.application.encryption import decrypt, encrypt
from core.calendar.business_calendar import company_day

_BYTES = 32
_PURPOSE = "offers.link"
_TOKEN = re.compile(r"[\w-]{43}", re.ASCII)


@dataclass(frozen=True, slots=True)
class OpenedOffer:
    page: CustomerPage = field(repr=False)
    # The customer has got a newer version, under another link.
    has_newer: bool
    is_accepted: bool


def require_ready_for_link(version: OfferVersion) -> None:
    require_ready_for_customer(version, WayOut.LINK)
    if not version.sent_at:
        raise OfferNotSentError


def require_open_link(version: OfferVersion) -> None:
    if OfferLink.objects.filter(version=version).exclude(closed_at=None).exists():
        raise OfferRefusedError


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


def close_links(newest: OfferVersion, now: datetime) -> None:
    """After a refusal: of everything that this customer has got, and of nobody else."""
    open_ones = OfferLink.objects.filter(version__offer=newest.offer_id, closed_at=None)
    for link in open_ones.select_related("version"):
        if _is_same(link.version.customer_id, newest.customer_id):
            link.closed_at = now
            link.save(update_fields=["closed_at"])


def address_of(version: OfferVersion) -> str:
    """Empty when there is no link, or when the key that sealed it is gone."""
    link = OfferLink.objects.filter(version=version).first()
    token = decrypt(link.token_sealed, purpose=_PURPOSE) if link else None
    return f"{settings.PANEL_ORIGIN}/oferta/{token}" if token else ""


def offer_under(token: str, *, now: datetime) -> OpenedOffer:
    if not _TOKEN.fullmatch(token):
        raise OfferLinkUnknownError
    version = (
        OfferVersion.objects.select_related("offer", "issuer", "link")
        .filter(link__token_digest=_digest_of(token), sent_at__isnull=False)
        .first()
    )
    if version is None:
        raise OfferLinkUnknownError
    has_newer = _has_newer(version)
    contact = {"phone": company().phone, "email": company().email, "has_newer": has_newer}
    if version.link.closed_at:
        raise OfferLinkOverError(**contact)
    if company_day(now) > version.valid_until:
        raise OfferLinkExpiredError(valid_until=version.valid_until, **contact)
    # The state is of the newest version, and after an acceptance there is no next one.
    is_accepted = version.offer.state == OfferState.ACCEPTED and not _later(version).exists()
    return OpenedOffer(page_for_customer(version), has_newer=has_newer, is_accepted=is_accepted)


def _has_newer(version: OfferVersion) -> bool:
    """Only one that the same customer has got: the case may have moved to somebody else."""
    later = _later(version).filter(sent_at__isnull=False)
    return any(_is_same(version.customer_id, one.customer_id) for one in later)


def _later(version: OfferVersion) -> QuerySet[OfferVersion]:
    return OfferVersion.objects.filter(offer_id=version.offer_id, number__gt=version.number)


def _is_same(first: UUID | None, second: UUID | None) -> bool:
    if first is None or second is None:
        return first == second
    return same_customer(first, second)


def _digest_of(token: str) -> str:
    # why: a plain digest is enough, unlike for a password: nobody guesses 256 random bits.
    return sha256(token.encode()).hexdigest()
