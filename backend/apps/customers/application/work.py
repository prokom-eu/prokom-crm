"""What other apps may ask when they start work for a customer (docs/03 §3)."""

from collections.abc import Collection
from dataclasses import dataclass, field
from uuid import UUID

from django.db.models import Q, QuerySet

from apps.customers.application.errors import CustomerClosedError
from apps.customers.application.queries import current_id, family_of, names_of
from apps.customers.domain.cards import AddressKind, CustomerState
from apps.customers.models import Address, Contact, Customer
from apps.customers.permissions import CUSTOMERS_VIEW, MODULE
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError, visible


@dataclass(frozen=True, slots=True)
class CustomerForWork:
    # Of the card as it is now, also when another one has been merged into it.
    id: UUID
    lines: tuple[BusinessLine, ...]


@dataclass(frozen=True, slots=True)
class NamedCustomer:
    id: UUID
    name: str = field(repr=False)


def customer_for_work(user: StaffUser | None, customer_id: UUID) -> CustomerForWork:
    """`user` is None for an automation, which has no records of its own."""
    card = _seen(user, customer_id).first()
    if card is None:
        raise RecordDeniedError
    if card.state != CustomerState.ACTIVE:
        raise CustomerClosedError
    return CustomerForWork(card.pk, tuple(map(BusinessLine, card.lines)))


@dataclass(frozen=True, slots=True)
class Buyer:
    """What a document for the customer says about them."""

    name: str = field(repr=False)
    nip: str = field(repr=False)
    address: str = field(repr=False)


def buyer_of(customer_id: UUID) -> Buyer | None:
    """For a document to the customer. To show it to a person, ask `named_customers` first."""
    card = Customer.objects.filter(pk=current_id(customer_id)).first()
    if card is None:
        return None
    # The seat of the company before the places where we deliver and install.
    seat = card.addresses.filter(kind=AddressKind.HEADQUARTERS).order_by("pk").first()
    return Buyer(card.name, card.nip, _one_line(seat) if seat else "")


def _one_line(address: Address) -> str:
    place = f"{address.postal_code} {address.city}".strip()
    return f"{address.street}, {place}" if address.street else place


def same_customer(first: UUID, second: UUID) -> bool:
    """Also when one of the cards has been merged into the other."""
    return current_id(first) == current_id(second)


def has_nip(customer_id: UUID) -> bool:
    """Ask `sees_customer` first: the answer says something about the card."""
    return Customer.objects.filter(pk=current_id(customer_id)).exclude(nip="").exists()


def sees_customer(user: StaffUser | None, customer_id: UUID) -> bool:
    return user is None or _seen(user, customer_id).exists()


def seen_customers(user: StaffUser) -> QuerySet[Customer, UUID]:
    """Identifiers for a rule of another app. A merged card counts as the one that stayed.

    After more than two merges in a row the oldest card counts as unseen, which only hides.
    """
    if not has_permission(user, CUSTOMERS_VIEW):
        return Customer.objects.none().values_list("pk", flat=True)
    seen = visible(user, Customer.objects.filter(merged_into=None))
    return Customer.objects.filter(
        Q(pk__in=seen) | Q(merged_into__in=seen) | Q(merged_into__merged_into__in=seen)
    ).values_list("pk", flat=True)


def is_person_of(contact_id: UUID, customer_id: UUID) -> bool:
    """Ask `sees_customer` first."""
    family = family_of(current_id(customer_id))
    return Contact.objects.filter(pk=contact_id, customer__in=family).exists()


def _seen(user: StaffUser | None, customer_id: UUID) -> QuerySet[Customer]:
    cards = Customer.objects.filter(pk=current_id(customer_id))
    if user is None:
        return cards
    return visible(user, cards) if has_permission(user, CUSTOMERS_VIEW) else cards.none()


def _is_open(user: StaffUser) -> bool:
    return is_on(MODULE.code, user) and has_permission(user, CUSTOMERS_VIEW)


def named_customers(user: StaffUser, ids: Collection[UUID]) -> dict[UUID, NamedCustomer]:
    """Only those that this person may see, under the identifiers that were asked for."""
    if not _is_open(user):
        return {}
    return {asked: NamedCustomer(one.id, one.name) for asked, one in names_of(user, ids).items()}


def phones_of(user: StaffUser, ids: Collection[UUID]) -> dict[UUID, str]:
    """The phone of the main person, or of the first one who has any. `ids` as they are now."""
    if not _is_open(user):
        return {}
    seen = visible(user, Customer.objects.filter(pk__in=ids))
    people = Contact.objects.filter(customer__in=seen).exclude(phone="")
    # The last one written under a key wins, so the main person comes at the end.
    return dict(people.order_by("is_main", "-pk").values_list("customer", "phone"))


def email_of(user: StaffUser, customer_id: UUID) -> str:
    """Of the main person, or of the first one who has any. Empty also for a hidden customer."""
    if not _is_open(user):
        return ""
    people = Contact.objects.filter(customer__in=_seen(user, customer_id)).exclude(email="")
    return people.order_by("-is_main", "pk").values_list("email", flat=True).first() or ""


def phones_of_people(user: StaffUser, ids: Collection[UUID]) -> dict[UUID, str]:
    if not ids or not _is_open(user):
        return {}
    seen = visible(user, Customer.objects.all())
    people = Contact.objects.filter(pk__in=ids, customer__in=seen).exclude(phone="")
    return dict(people.values_list("pk", "phone"))


def cards_of_customer(user: StaffUser, customer_id: UUID) -> set[UUID]:
    """Records of other apps may still point at a card merged into this one."""
    now = current_id(customer_id)
    if not sees_customer(user, now):
        raise RecordDeniedError
    return family_of(now)
