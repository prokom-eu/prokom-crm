from uuid import UUID

from django.db.models import Q, QuerySet

from apps.customers.application.dto import AddressData, CardData, ConsentData, PersonData
from apps.customers.application.duplicates import refresh_duplicates
from apps.customers.application.errors import (
    CityMissingError,
    ConsentExistsError,
    ConsentWithdrawnError,
    CustomerChangedError,
    DuplicateDecidedError,
    InvalidConsentError,
    NothingChangedError,
    SameCardError,
)
from apps.customers.application.events import (
    ADDRESS_ADDED,
    CONSENT_GIVEN,
    CONSENT_WITHDRAWN,
    CONTACT_ADDED,
    CONTACT_CHANGED,
    CUSTOMER_ARCHIVED,
    CUSTOMER_ASSIGNED,
    CUSTOMER_CHANGED,
    CUSTOMER_CREATED,
    CUSTOMER_MERGED,
    DUPLICATE_DISMISSED,
    MERGE_UNDONE,
)
from apps.customers.application.merging import TAKEABLE, join, part
from apps.customers.application.writing import (
    locked_card,
    open_card,
    ref,
    require_owner_sees,
    save_change,
    save_person,
    staff_member,
    write_card,
    write_person,
)
from apps.customers.domain.cards import CustomerState, DuplicateDecision
from apps.customers.models import (
    Address,
    Consent,
    Contact,
    Customer,
    CustomerMerge,
    DuplicateCandidate,
)
from apps.customers.permissions import CUSTOMERS_EDIT
from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.clock import require_zone
from core.domain.ids import ObjectRef
from core.permissions.application.records import RecordDeniedError


@command(
    name="customers.create",
    description="Zakłada kartę klienta",
    permission=CUSTOMERS_EDIT,
    emits=CUSTOMER_CREATED.name,
    idempotent=True,
    human_only=False,
)
def create_customer(
    ctx: Context, *, card: CardData, owner_id: UUID, person: PersonData | None = None
) -> UUID:
    customer = Customer(owner=staff_member(owner_id), lines=[], created_at=ctx.clock.now())
    write_card(ctx, customer, card)
    customer.save()
    require_owner_sees(customer)
    if person:
        contact = Contact(customer=customer)
        write_person(contact, person)
        save_person(contact)
    refresh_duplicates(customer)
    ctx.record(
        CUSTOMER_CREATED.name,
        subject=ref(customer),
        customer_id=customer.pk,
        after={
            "kind": card.kind,
            "lines": customer.lines,
            "source": card.source,
            "owner_id": str(owner_id),
        },
    )
    return customer.pk


@command(
    name="customers.edit",
    description="Zmienia dane na karcie klienta",
    permission=CUSTOMERS_EDIT,
    emits=CUSTOMER_CHANGED.name,
    idempotent=False,
    human_only=False,
)
def edit_customer(ctx: Context, *, customer_id: UUID, version: int, card: CardData) -> None:
    """`version` is the one the person had on the screen."""
    customer = open_card(ctx, customer_id)
    if customer.version != version:
        raise CustomerChangedError
    changed = write_card(ctx, customer, card)
    if not changed:
        raise NothingChangedError
    save_change(customer)
    if "lines" in changed:
        require_owner_sees(customer)
    refresh_duplicates(customer)
    ctx.record(
        CUSTOMER_CHANGED.name,
        subject=ref(customer),
        customer_id=customer.pk,
        data={"fields": changed},
    )


@command(
    name="customers.assign",
    description="Przekazuje klienta innemu opiekunowi",
    permission=CUSTOMERS_EDIT,
    emits=CUSTOMER_ASSIGNED.name,
    idempotent=False,
    human_only=False,
)
def assign_owner(ctx: Context, *, customer_id: UUID, owner_id: UUID) -> None:
    customer = open_card(ctx, customer_id)
    previous = customer.owner_id
    if previous == owner_id:
        raise NothingChangedError
    customer.owner = staff_member(owner_id)
    save_change(customer)
    require_owner_sees(customer)
    ctx.record(
        CUSTOMER_ASSIGNED.name,
        subject=ref(customer),
        customer_id=customer.pk,
        before={"owner_id": str(previous)},
        after={"owner_id": str(owner_id)},
    )


@command(
    name="customers.archive",
    description="Odkłada kartę klienta do archiwum",
    permission=CUSTOMERS_EDIT,
    emits=CUSTOMER_ARCHIVED.name,
    idempotent=False,
    human_only=True,
)
def archive_customer(ctx: Context, *, customer_id: UUID) -> None:
    customer = open_card(ctx, customer_id)
    customer.state = CustomerState.ARCHIVED
    save_change(customer)
    ctx.record(CUSTOMER_ARCHIVED.name, subject=ref(customer), customer_id=customer.pk)


@command(
    name="customers.add_person",
    description="Dodaje osobę kontaktową",
    permission=CUSTOMERS_EDIT,
    emits=CONTACT_ADDED.name,
    idempotent=True,
    human_only=False,
)
def add_person(ctx: Context, *, customer_id: UUID, person: PersonData) -> UUID:
    customer = open_card(ctx, customer_id)
    contact = Contact(customer=customer)
    write_person(contact, person)
    save_person(contact)
    save_change(customer)
    refresh_duplicates(customer)
    ctx.record(
        CONTACT_ADDED.name, subject=ObjectRef("contact", contact.pk), customer_id=customer.pk
    )
    return contact.pk


@command(
    name="customers.change_person",
    description="Zmienia dane osoby kontaktowej",
    permission=CUSTOMERS_EDIT,
    emits=CONTACT_CHANGED.name,
    idempotent=False,
    human_only=False,
)
def change_person(ctx: Context, *, contact_id: UUID, person: PersonData) -> None:
    customer, contact = _open_person(ctx, contact_id)
    changed = write_person(contact, person)
    if not changed:
        raise NothingChangedError
    save_person(contact)
    save_change(customer)
    refresh_duplicates(customer)
    ctx.record(
        CONTACT_CHANGED.name,
        subject=ObjectRef("contact", contact.pk),
        customer_id=customer.pk,
        data={"fields": changed},
    )


@command(
    name="customers.add_address",
    description="Dodaje adres klienta",
    permission=CUSTOMERS_EDIT,
    emits=ADDRESS_ADDED.name,
    idempotent=True,
    human_only=False,
)
def add_address(ctx: Context, *, customer_id: UUID, address: AddressData) -> UUID:
    customer = open_card(ctx, customer_id)
    if not address.city.strip():
        raise CityMissingError
    added = Address.objects.create(
        customer=customer,
        kind=address.kind,
        street=address.street.strip(),
        postal_code=address.postal_code.strip(),
        city=address.city.strip(),
    )
    save_change(customer)
    ctx.record(
        ADDRESS_ADDED.name,
        subject=ObjectRef("address", added.pk),
        customer_id=customer.pk,
        data={"kind": address.kind},
    )
    return added.pk


@command(
    name="customers.merge",
    description="Łączy dwie karty tego samego klienta",
    permission=CUSTOMERS_EDIT,
    emits=CUSTOMER_MERGED.name,
    idempotent=True,
    human_only=True,
)
def merge_customers(
    ctx: Context, *, source_id: UUID, target_id: UUID, taken: tuple[str, ...] = ()
) -> UUID:
    """The target stays. `taken` names the fields that it takes from the other card."""
    if source_id == target_id:
        raise SameCardError
    if unknown := {*taken} - TAKEABLE:
        raise ValueError(unknown)
    # why: always in the same order, so two people merging the same cards do not block each other.
    cards = {pk: open_card(ctx, pk) for pk in sorted((source_id, target_id))}
    source, target = cards[source_id], cards[target_id]
    person, now = ctx.require_person(), ctx.clock.now()
    merge = join(source, target, taken, by=person, at=now)
    _pairs_of(source, target).update(
        decision=DuplicateDecision.SAME, decided_by=person, decided_at=now
    )
    refresh_duplicates(target)
    ctx.record(
        CUSTOMER_MERGED.name,
        subject=ref(target),
        customer_id=target.pk,
        data={"from_id": str(source.pk)},
    )
    return merge.pk


@command(
    name="customers.undo_merge",
    description="Rozdziela połączone karty",
    permission=CUSTOMERS_EDIT,
    emits=MERGE_UNDONE.name,
    idempotent=False,
    human_only=True,
)
def undo_merge(ctx: Context, *, merge_id: UUID) -> None:
    merge = CustomerMerge.objects.filter(pk=merge_id).first()
    if merge is None:
        raise RecordDeniedError
    # why: both at once in one order, as in merging.
    pair = Customer.objects.select_for_update().filter(pk__in=(merge.source_id, merge.target_id))
    cards = {card.pk: card for card in pair.order_by("pk")}
    source, target = cards[merge.source_id], open_card(ctx, merge.target_id)
    # why: read again under the lock, because somebody may have just undone it.
    merge.refresh_from_db()
    part(merge, source=source, target=target, at=ctx.clock.now())
    _pairs_of(source, target).update(decision="", decided_by=None, decided_at=None)
    refresh_duplicates(source)
    refresh_duplicates(target)
    ctx.record(
        MERGE_UNDONE.name,
        subject=ref(target),
        customer_id=target.pk,
        data={"from_id": str(source.pk)},
    )


@command(
    name="customers.dismiss_duplicate",
    description="Zapisuje, że dwie podobne karty to różni klienci",
    permission=CUSTOMERS_EDIT,
    emits=DUPLICATE_DISMISSED.name,
    idempotent=False,
    human_only=True,
)
def dismiss_duplicate(ctx: Context, *, pair_id: UUID) -> None:
    pair = DuplicateCandidate.objects.select_for_update().filter(pk=pair_id).first()
    if pair is None:
        raise RecordDeniedError
    ctx.require_object(pair)
    if pair.decision:
        raise DuplicateDecidedError
    pair.decision = DuplicateDecision.SEPARATE
    pair.decided_by, pair.decided_at = ctx.require_person(), ctx.clock.now()
    pair.save()
    ctx.record(
        DUPLICATE_DISMISSED.name,
        subject=ObjectRef("duplicate_candidate", pair.pk),
        customer_id=pair.first_id,
        data={"other_id": str(pair.second_id)},
    )


@command(
    name="customers.give_consent",
    description="Zapisuje zgodę osoby na kontakt",
    permission=CUSTOMERS_EDIT,
    emits=CONSENT_GIVEN.name,
    idempotent=True,
    human_only=True,
)
def give_consent(ctx: Context, *, contact_id: UUID, consent: ConsentData) -> UUID:
    customer, contact = _open_person(ctx, contact_id)
    require_zone(consent.given_at)
    if consent.given_at > ctx.clock.now() or not consent.text_version.strip():
        raise InvalidConsentError
    valid = Consent.objects.filter(contact=contact, withdrawn_at=None)
    if valid.filter(channel=consent.channel, purpose=consent.purpose).exists():
        raise ConsentExistsError
    given = Consent.objects.create(
        contact=contact,
        channel=consent.channel,
        purpose=consent.purpose,
        source=consent.source,
        text_version=consent.text_version.strip(),
        given_at=consent.given_at,
    )
    save_change(customer)
    ctx.record(
        CONSENT_GIVEN.name,
        subject=ObjectRef("consent", given.pk),
        customer_id=customer.pk,
        data={
            "channel": consent.channel,
            "purpose": consent.purpose,
            "source": consent.source,
        },
    )
    return given.pk


@command(
    name="customers.withdraw_consent",
    description="Cofa zgodę osoby na kontakt",
    permission=CUSTOMERS_EDIT,
    emits=CONSENT_WITHDRAWN.name,
    idempotent=False,
    human_only=False,
)
def withdraw_consent(ctx: Context, *, consent_id: UUID) -> None:
    seen = Consent.objects.select_related("contact").filter(pk=consent_id).first()
    if seen is None:
        raise RecordDeniedError
    # why: also from the archive, because a person may say no at any time.
    customer = locked_card(ctx, seen.contact.customer_id)
    consent = Consent.objects.get(pk=consent_id)
    if consent.withdrawn_at:
        raise ConsentWithdrawnError
    consent.withdrawn_at = ctx.clock.now()
    consent.save(update_fields=["withdrawn_at"])
    save_change(customer)
    ctx.record(
        CONSENT_WITHDRAWN.name,
        subject=ObjectRef("consent", consent.pk),
        customer_id=customer.pk,
        data={"channel": consent.channel, "purpose": consent.purpose},
    )


def _open_person(ctx: Context, contact_id: UUID) -> tuple[Customer, Contact]:
    """The card of the person, locked."""
    seen = Contact.objects.filter(pk=contact_id).first()
    if seen is None:
        raise RecordDeniedError
    customer = open_card(ctx, seen.customer_id)
    # why: read again under the lock, because merging moves people to another card.
    contact = Contact.objects.filter(pk=contact_id, customer=customer).first()
    if contact is None:
        raise CustomerChangedError
    return customer, contact


def _pairs_of(one: Customer, other: Customer) -> QuerySet[DuplicateCandidate]:
    return DuplicateCandidate.objects.filter(
        Q(first=one, second=other) | Q(first=other, second=one)
    )
