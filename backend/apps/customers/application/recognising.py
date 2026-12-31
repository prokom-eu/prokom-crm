"""Whose number is it: for apps that get a text before anybody knows the customer (docs/06 §4)."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from django.db.models import Q

from apps.customers.application.work import NamedCustomer
from apps.customers.domain.cards import CustomerState
from apps.customers.domain.recognising import Numbers, numbers_in
from apps.customers.models import Contact, Customer
from apps.customers.permissions import CUSTOMERS_VIEW, MODULE
from core.auth.models import StaffUser
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import visible


@dataclass(frozen=True, slots=True)
class Recognised:
    numbers: Numbers
    # Only those that this person may see. More than one means that a person has to choose.
    customers: tuple[NamedCustomer, ...]


def recognise(user: StaffUser, notes: Sequence[tuple[str, ...]]) -> list[Recognised]:
    """One answer for each note, also when it has many texts, without a question for each."""
    found = [numbers_in(*texts) for texts in notes]
    cards = _cards_with(user, {number for one in found for number in (*one.nips, *one.phones)})
    return [
        Recognised(
            one, tuple(card for card, numbers in cards if numbers & {*one.nips, *one.phones})
        )
        for one in found
    ]


def _cards_with(user: StaffUser, numbers: set[str]) -> list[tuple[NamedCustomer, set[str]]]:
    """Each card with the numbers it is known by."""
    is_open = is_on(MODULE.code, user) and has_permission(user, CUSTOMERS_VIEW)
    if not numbers or not is_open:
        return []
    known: dict[UUID, set[str]] = {}
    people = Contact.objects.filter(phone__in=numbers).values_list("customer", "phone")
    for customer_id, phone in people:
        known.setdefault(customer_id, set()).add(phone)
    active = Customer.objects.filter(state=CustomerState.ACTIVE)
    cards = visible(user, active.filter(Q(nip__in=numbers) | Q(pk__in=known))).order_by("pk")
    return [
        (NamedCustomer(card.pk, card.name), {card.nip} | known.get(card.pk, set()))
        for card in cards
    ]
