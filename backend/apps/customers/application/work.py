"""What other apps may ask when they start work for a customer (docs/03 §3)."""

from dataclasses import dataclass
from uuid import UUID

from apps.customers.application.errors import CustomerClosedError
from apps.customers.application.queries import current_id
from apps.customers.domain.cards import CustomerState
from apps.customers.models import Customer
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.records import RecordDeniedError, visible


@dataclass(frozen=True, slots=True)
class CustomerForWork:
    # Of the card as it is now, also when another one has been merged into it.
    id: UUID
    lines: tuple[BusinessLine, ...]


def customer_for_work(user: StaffUser | None, customer_id: UUID) -> CustomerForWork:
    """`user` is None for an automation, which has no records of its own."""
    cards = Customer.objects.filter(pk=current_id(customer_id))
    card = (visible(user, cards) if user else cards).first()
    if card is None:
        raise RecordDeniedError
    if card.state != CustomerState.ACTIVE:
        raise CustomerClosedError
    return CustomerForWork(card.pk, tuple(map(BusinessLine, card.lines)))


def has_nip(customer_id: UUID) -> bool:
    """Ask `sees_customer` first: the answer says something about the card."""
    return Customer.objects.filter(pk=current_id(customer_id)).exclude(nip="").exists()


def sees_customer(user: StaffUser | None, customer_id: UUID) -> bool:
    cards = Customer.objects.filter(pk=current_id(customer_id))
    return user is None or visible(user, cards).exists()
