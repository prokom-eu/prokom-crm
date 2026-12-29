"""Two cards become one, and one becomes two again (docs/06 §1)."""

from collections.abc import Collection, Mapping
from datetime import datetime
from typing import Any
from uuid import UUID

from apps.customers.application.errors import MergeCannotBeUndoneError
from apps.customers.application.queries import current_id
from apps.customers.domain.cards import CustomerState
from apps.customers.domain.identity import name_key
from apps.customers.models import Address, Contact, Customer, CustomerMerge, ExternalRef
from core.auth.models import StaffUser

# Fields that a person may choose from the card that disappears.
TAKEABLE = frozenset(
    {"kind", "name", "short_name", "nip", "regon", "source", "how_to_talk", "owner_id"}
)
# An empty one is filled from the other card, so nothing that we knew is lost.
_FILLED = ("short_name", "nip", "regon", "how_to_talk", "referred_by_id", "payer_id")
_MOVED: Mapping[str, type[Contact | Address | ExternalRef]] = {
    "contacts": Contact,
    "addresses": Address,
    "refs": ExternalRef,
}


def join(
    source: Customer, target: Customer, taken: Collection[str], *, by: StaffUser, at: datetime
) -> CustomerMerge:
    before = _put_on(target, _wanted(source, target, taken))
    moved: dict[str, Any] = {
        name: [str(pk) for pk in model.objects.filter(customer=source).values_list("pk", flat=True)]
        for name, model in _MOVED.items()
    }
    main = Contact.objects.filter(customer=source, is_main=True).first()
    if main and target.contacts.filter(is_main=True).exists():
        Contact.objects.filter(pk=main.pk).update(is_main=False)
        moved["main_contact"] = str(main.pk)
    for name, model in _MOVED.items():
        model.objects.filter(pk__in=moved[name]).update(customer=target)
    source.state, source.merged_into = CustomerState.MERGED, target
    source.version += 1
    source.save()
    target.version += 1
    target.save()
    return CustomerMerge.objects.create(
        source=source,
        target=target,
        target_version=target.version,
        moved=moved,
        target_before=before,
        merged_by=by,
        merged_at=at,
    )


def part(merge: CustomerMerge, *, source: Customer, target: Customer, at: datetime) -> None:
    """Only until the next change of the target: later nobody knows whose the change was."""
    if merge.undone_at or target.version != merge.target_version:
        raise MergeCannotBeUndoneError
    for name, model in _MOVED.items():
        model.objects.filter(pk__in=merge.moved[name]).update(customer=source)
    if main := merge.moved.get("main_contact"):
        Contact.objects.filter(pk=main).update(is_main=True)
    _put_on(target, merge.target_before)
    source.state, source.merged_into = CustomerState.ACTIVE, None
    for card in (source, target):
        _give_new_version(card)
    # The copy of personal data has nothing more to serve.
    merge.undone_at, merge.target_before = at, {}
    merge.save(update_fields=["undone_at", "target_before"])


def _give_new_version(card: Customer) -> None:
    """Both are again as they were before merging, so what could be undone then still can."""
    before_merging = card.version - 1
    card.version += 1
    card.save()
    CustomerMerge.objects.filter(target=card, undone_at=None, target_version=before_merging).update(
        target_version=card.version
    )


def _wanted(source: Customer, target: Customer, taken: Collection[str]) -> dict[str, Any]:
    empty = {name for name in _FILLED if not getattr(target, name)}
    # An empty field of the source takes nothing away.
    wanted = {name: value for name in empty | {*taken} if (value := getattr(source, name))}
    # Whoever worked with either of them still sees the card.
    wanted["lines"] = sorted({*source.lines, *target.lines})
    for name in ("referred_by_id", "payer_id"):
        pointed: UUID | None = wanted.get(name, getattr(target, name))
        if pointed and current_id(pointed) in {source.pk, target.pk}:
            wanted[name] = None
    return wanted


def _put_on(target: Customer, values: Mapping[str, Any]) -> dict[str, Any]:
    """Returns what was there, in a form that the database can keep."""
    before: dict[str, Any] = {}
    for name, value in values.items():
        old = getattr(target, name)
        if old != value:
            before[name] = str(old) if isinstance(old, UUID) else old
            setattr(target, name, value)
    target.name_key = name_key(target.name)
    return before
