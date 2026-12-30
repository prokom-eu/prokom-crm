"""Steps shared by the actions of this app: reading a card for a change and saving it."""

from collections.abc import Iterable
from uuid import UUID

from apps.customers.application.dto import AddressData, CardData, PersonData
from apps.customers.application.errors import (
    CityMissingError,
    CustomerChangedError,
    CustomerClosedError,
    LineMissingError,
    NameMissingError,
    NotYourLineError,
    OwnerWithoutAccessError,
    PersonEmptyError,
    PointerHiddenError,
    PointsAtItselfError,
)
from apps.customers.application.queries import current_id, family_of
from apps.customers.domain.cards import CustomerState
from apps.customers.domain.identity import Email, Nip, Phone, Regon, name_key
from apps.customers.models import Address, Contact, Customer, CustomerMerge
from apps.customers.permissions import CUSTOMERS_VIEW
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.ids import ObjectRef
from core.permissions.application.access import has_line, has_permission
from core.permissions.application.records import RecordDeniedError, visible


def ref(customer: Customer) -> ObjectRef:
    return ObjectRef("customer", customer.pk)


def locked_card(ctx: Context, customer_id: UUID) -> Customer:
    """Nobody else changes it until the end of the action."""
    # why: `no_key`, because a full lock would also stop others from saving a row that only points
    # at this card, and two people adding the same customer would wait for each other.
    customer = Customer.objects.select_for_update(no_key=True).filter(pk=customer_id).first()
    if customer is None:
        raise RecordDeniedError
    ctx.require_object(customer)
    return customer


def open_card(ctx: Context, customer_id: UUID) -> Customer:
    """As above, and refuses a card that nobody works on any more."""
    customer = locked_card(ctx, customer_id)
    require_open(customer)
    return customer


def require_open(customer: Customer) -> None:
    if customer.state != CustomerState.ACTIVE:
        raise CustomerClosedError


def require_version(customer: Customer, version: int) -> None:
    if customer.version != version:
        raise CustomerChangedError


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
        "referred_by_id": _pointer(ctx, customer, customer.referred_by_id, card.referred_by),
        "payer_id": _pointer(ctx, customer, customer.payer_id, card.payer),
    }
    _require_own_lines(ctx.user, before=customer.lines or [], after=card.lines)
    changed = [name for name, value in wanted.items() if getattr(customer, name) != value]
    for name in changed:
        setattr(customer, name, wanted[name])
    customer.name_key = name_key(customer.name)
    return sorted(name.removesuffix("_id") for name in changed)


def save_change(customer: Customer) -> None:
    customer.version += 1
    customer.save()
    # No earlier merge can be undone any more, so the copies of personal data serve nothing.
    earlier = CustomerMerge.objects.filter(target__in=family_of(customer.pk))
    earlier.exclude(target_before={}).update(target_before={})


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
    """Without another main person this one is the main one, whatever the screen says."""
    others = Contact.objects.filter(customer=contact.customer).exclude(pk=contact.pk)
    wanted = {
        "first_name": person.first_name.strip(),
        "last_name": person.last_name.strip(),
        "role": person.role.strip(),
        "phone": Phone(person.phone).value if person.phone.strip() else "",
        "email": Email(person.email).value if person.email.strip() else "",
        "is_main": person.is_main or not others.filter(is_main=True).exists(),
    }
    if not any(wanted[name] for name in ("first_name", "last_name", "phone", "email")):
        raise PersonEmptyError
    changed = [name for name, value in wanted.items() if getattr(contact, name) != value]
    for name in changed:
        setattr(contact, name, wanted[name])
    return changed


def save_person(contact: Contact) -> None:
    """A new main person takes the place of the previous one."""
    others = Contact.objects.filter(customer=contact.customer).exclude(pk=contact.pk)
    if contact.is_main:
        others.filter(is_main=True).update(is_main=False)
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


def _pointer(ctx: Context, customer: Customer, old: UUID | None, new: UUID | None) -> UUID | None:
    """The other card that this one will point at, as its payer or as who recommended it."""
    if new is None:
        # why: a hidden card shows as none, so an empty field from somebody who does not see it
        # says nothing. Taking it away silently would lose what nobody can recreate.
        return old if old and not _sees(ctx, old) else None
    now = current_id(new)
    if old and now == current_id(old):
        return old
    if old and not _sees(ctx, old):
        raise PointerHiddenError
    if now == customer.pk:
        raise PointsAtItselfError
    if not _sees(ctx, now):
        raise RecordDeniedError
    return now


def _sees(ctx: Context, customer_id: UUID) -> bool:
    cards = Customer.objects.filter(pk=current_id(customer_id))
    return (visible(ctx.user, cards) if ctx.user else cards).exists()


def write_address(known: Address, address: AddressData) -> list[str]:
    """Returns the names of the fields that differ."""
    wanted = {
        "kind": address.kind,
        "street": address.street.strip(),
        "postal_code": address.postal_code.strip(),
        "city": address.city.strip(),
    }
    if not wanted["city"]:
        raise CityMissingError
    changed = [name for name, value in wanted.items() if getattr(known, name) != value]
    for name in changed:
        setattr(known, name, wanted[name])
    return changed
