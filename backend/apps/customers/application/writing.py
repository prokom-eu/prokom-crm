"""Steps shared by the actions of this app: reading a card for a change and saving it."""

from collections.abc import Iterable
from uuid import UUID

from apps.customers.application.dto import CardData, PersonData
from apps.customers.application.errors import (
    CustomerClosedError,
    LineMissingError,
    NameMissingError,
    NotYourLineError,
    OwnerWithoutAccessError,
    PersonEmptyError,
    PointsAtItselfError,
)
from apps.customers.domain.cards import CustomerState
from apps.customers.domain.identity import Email, Nip, Phone, Regon, name_key
from apps.customers.models import Contact, Customer
from apps.customers.permissions import CUSTOMERS_VIEW
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.ids import ObjectRef
from core.permissions.application.access import has_line, has_permission
from core.permissions.application.records import RecordDeniedError, get_visible, visible


def ref(customer: Customer) -> ObjectRef:
    return ObjectRef("customer", customer.pk)


def locked_card(ctx: Context, customer_id: UUID) -> Customer:
    """Nobody else changes it until the end of the action."""
    customer = Customer.objects.select_for_update().filter(pk=customer_id).first()
    if customer is None:
        raise RecordDeniedError
    ctx.require_object(customer)
    return customer


def open_card(ctx: Context, customer_id: UUID) -> Customer:
    """As above, and refuses a card that nobody works on any more."""
    customer = locked_card(ctx, customer_id)
    if customer.state != CustomerState.ACTIVE:
        raise CustomerClosedError
    return customer


def write_card(ctx: Context, customer: Customer, card: CardData) -> list[str]:
    """Puts the data on the card and returns the names of the fields that differ."""
    wanted = {
        "kind": card.kind,
        "name": _name(card.name),
        "short_name": card.short_name.strip(),
        "nip": Nip(card.nip).value if card.nip.strip() else "",
        "regon": Regon(card.regon).value if card.regon.strip() else "",
        "lines": sorted({*card.lines}),
        "source": card.source,
        "how_to_talk": card.how_to_talk.strip(),
        "referred_by_id": card.referred_by,
        "payer_id": card.payer,
    }
    _require_own_lines(ctx.user, before=customer.lines or [], after=card.lines)
    changed = [name for name, value in wanted.items() if getattr(customer, name) != value]
    for name in {"referred_by_id", "payer_id"} & {*changed}:
        _require_pointed(ctx, customer, wanted[name])
    for name in changed:
        setattr(customer, name, wanted[name])
    customer.name_key = name_key(customer.name)
    return sorted(name.removesuffix("_id") for name in changed)


def save_change(customer: Customer) -> None:
    customer.version += 1
    customer.save()


def require_owner_sees(customer: Customer) -> None:
    """Call after saving: the same rule decides that will later show them the card."""
    owner = customer.owner
    sees = visible(owner, Customer.objects.filter(pk=customer.pk)).exists()
    if not sees or not has_permission(owner, CUSTOMERS_VIEW):
        raise OwnerWithoutAccessError


def staff_member(user_id: UUID) -> StaffUser:
    user = StaffUser.objects.filter(pk=user_id).first()
    if user is None:
        raise OwnerWithoutAccessError
    return user


def write_person(contact: Contact, person: PersonData) -> list[str]:
    wanted = {
        "first_name": person.first_name.strip(),
        "last_name": person.last_name.strip(),
        "role": person.role.strip(),
        "phone": Phone(person.phone).value if person.phone.strip() else "",
        "email": Email(person.email).value if person.email.strip() else "",
        "is_main": person.is_main,
    }
    if not any(wanted[name] for name in ("first_name", "last_name", "phone", "email")):
        raise PersonEmptyError
    changed = [name for name, value in wanted.items() if getattr(contact, name) != value]
    for name in changed:
        setattr(contact, name, wanted[name])
    return changed


def save_person(contact: Contact) -> None:
    """The first person is the main one; a new main one takes the place of the previous."""
    others = Contact.objects.filter(customer=contact.customer).exclude(pk=contact.pk)
    if contact.is_main:
        others.filter(is_main=True).update(is_main=False)
    elif not others.filter(is_main=True).exists():
        contact.is_main = True
    contact.save()


def _name(text: str) -> str:
    name = " ".join(text.split())
    if not name:
        raise NameMissingError
    return name


def _require_own_lines(
    user: StaffUser | None, *, before: Iterable[str], after: Iterable[str]
) -> None:
    """Anybody may bring another line in, but only a person of a line may take the card from it."""
    old, new = {*before}, {*after}
    if not new:
        raise LineMissingError
    if user is None:
        return
    taken_away = old - new
    if any(not has_line(user, line) for line in taken_away):
        raise NotYourLineError
    if not old and not any(has_line(user, line) for line in new):
        raise NotYourLineError


def _require_pointed(ctx: Context, customer: Customer, pointed: object) -> None:
    if pointed is None:
        return
    if pointed == customer.pk:
        raise PointsAtItselfError
    if not isinstance(pointed, UUID):
        raise TypeError(type(pointed))
    if ctx.user:
        get_visible(ctx.user, Customer.objects.all(), pointed)
    elif not Customer.objects.filter(pk=pointed).exists():
        raise RecordDeniedError
