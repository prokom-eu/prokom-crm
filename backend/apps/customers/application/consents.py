"""A consent is for one address: a new phone may belong to somebody else."""

from collections.abc import Collection
from datetime import datetime

from apps.customers.application.errors import ConsentWithoutAddressError
from apps.customers.domain.cards import ConsentChannel
from apps.customers.models import Consent, Contact

_FIELDS = {
    ConsentChannel.EMAIL: "email",
    ConsentChannel.SMS: "phone",
    ConsentChannel.PHONE: "phone",
}


def address_for(channel: ConsentChannel, contact: Contact) -> str:
    """Where we may write or call. The portal knows the person by the account."""
    if channel not in _FIELDS:
        return ""
    address: str = getattr(contact, _FIELDS[channel])
    if not address:
        raise ConsentWithoutAddressError
    return address


def end_consents_for_old_address(
    contact: Contact, changed: Collection[str], *, at: datetime
) -> list[str]:
    """Returns the identifiers of the ended ones."""
    channels = [channel for channel, name in _FIELDS.items() if name in changed]
    valid = Consent.objects.filter(contact=contact, channel__in=channels, withdrawn_at=None)
    ended = [str(pk) for pk in valid.values_list("pk", flat=True)]
    valid.update(withdrawn_at=at, ended_by_new_address=True)
    return ended
