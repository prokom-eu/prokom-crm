"""What other apps may ask when they start work for a customer (docs/03 §3)."""

from dataclasses import dataclass
from uuid import UUID

from django.db.models import QuerySet

from apps.customers.application.errors import CustomerClosedError
from apps.customers.application.queries import current_id
from apps.customers.domain.cards import CustomerState
from apps.customers.models import Customer
from apps.customers.permissions import CUSTOMERS_VIEW
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError, visible


@dataclass(frozen=True, slots=True)
class CustomerForWork:
    # Of the card as it is now, also when another one has been merged into it.
    id: UUID
    lines: tuple[BusinessLine, ...]


def customer_for_work(user: StaffUser | None, customer_id: UUID) -> CustomerForWork:
    """`user` is None for an automation, which has no records of its own."""
    card = _seen(user, customer_id).first()
    if card is None:
        raise RecordDeniedError
    if card.state != CustomerState.ACTIVE:
        raise CustomerClosedError
    return CustomerForWork(card.pk, tuple(map(BusinessLine, card.lines)))


def same_customer(first: UUID, second: UUID) -> bool:
    """Also when one of the cards has been merged into the other."""
    return current_id(first) == current_id(second)


def has_nip(customer_id: UUID) -> bool:
    """Ask `sees_customer` first: the answer says something about the card."""
    return Customer.objects.filter(pk=current_id(customer_id)).exclude(nip="").exists()


def sees_customer(user: StaffUser | None, customer_id: UUID) -> bool:
    return user is None or _seen(user, customer_id).exists()


def _seen(user: StaffUser | None, customer_id: UUID) -> QuerySet[Customer]:
    cards = Customer.objects.filter(pk=current_id(customer_id))
    if user is None:
        return cards
    return visible(user, cards) if has_permission(user, CUSTOMERS_VIEW) else cards.none()
