from dataclasses import replace
from uuid import UUID

from django.db.models import CharField, Exists, OuterRef, Q, QuerySet, Subquery, Value
from django.db.models.functions import Coalesce

from apps.customers.application.dto import (
    AddressOnCard,
    ConsentOnCard,
    CustomerCard,
    CustomerFilters,
    CustomerName,
    CustomerPage,
    CustomerRow,
    DuplicatePage,
    DuplicatePair,
    History,
    PersonOnCard,
    PossibleOwner,
    UndoableMerge,
)
from apps.customers.application.events import DUPLICATE_DISMISSED, EVENTS
from apps.customers.domain.cards import (
    AddressKind,
    ConsentChannel,
    ConsentPurpose,
    ConsentSource,
    CustomerKind,
    CustomerSource,
    CustomerState,
    DuplicateReason,
)
from apps.customers.domain.identity import name_key
from apps.customers.models import (
    Address,
    Consent,
    Contact,
    Customer,
    CustomerMerge,
    DuplicateCandidate,
)
from apps.customers.permissions import CUSTOMERS_VIEW
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.events.application.queries import TimelineEntry, events_of_customers
from core.permissions.application.access import (
    has_line,
    has_permission,
    lines_switched_on,
    require_permission,
)
from core.permissions.application.records import get_visible, visible
from core.permissions.roles import Role

PAGE = 50
# why: two digits fit half of all numbers.
_FEWEST_DIGITS = 3


def current_id(customer_id: UUID) -> UUID:
    """Where the card is now, also after it has been merged more than once."""
    current = customer_id
    while (
        following := Customer.objects.filter(pk=current)
        .values_list("merged_into", flat=True)
        .first()
    ):
        current = following
    return current


def family_of(customer_id: UUID) -> set[UUID]:
    """The card and all those that have been merged into it, also through another one."""
    family = {customer_id}
    joined = family
    while joined := {*Customer.objects.filter(merged_into__in=joined).values_list("pk", flat=True)}:
        family |= joined
    return family


def customer_card(user: StaffUser, customer_id: UUID) -> CustomerCard:
    require_permission(user, CUSTOMERS_VIEW)
    cards = Customer.objects.select_related("owner").prefetch_related(
        "contacts__consents", "addresses"
    )
    card = get_visible(user, cards, current_id(customer_id))
    pointed = {pk for pk in (card.referred_by_id, card.payer_id) if pk}
    names = _names(user, pointed)
    return CustomerCard(
        id=card.pk,
        version=card.version,
        state=CustomerState(card.state),
        kind=CustomerKind(card.kind),
        name=card.name,
        short_name=card.short_name,
        nip=card.nip,
        regon=card.regon,
        lines=_lines(card),
        source=CustomerSource(card.source),
        how_to_talk=card.how_to_talk,
        owner_id=card.owner_id,
        owner_name=card.owner.full_name,
        referred_by=names.get(card.referred_by_id) if card.referred_by_id else None,
        payer=names.get(card.payer_id) if card.payer_id else None,
        people=tuple(map(_person, sorted(card.contacts.all(), key=_main_first))),
        addresses=tuple(map(_address, sorted(card.addresses.all(), key=lambda one: one.pk))),
        undoable_merge=_undoable_merge(user, card),
    )


def customer_timeline(user: StaffUser, customer_id: UUID, *, before: UUID | None = None) -> History:
    """What happened to this card and to those that have been merged into it."""
    require_permission(user, CUSTOMERS_VIEW)
    card = get_visible(user, Customer.objects.all(), current_id(customer_id))
    # Events of other apps join the list together with their own rule of who may see them.
    # A dismissed pair says that a similar card exists, and it may be a card of another line.
    types = {event_type.name for event_type in EVENTS} - {DUPLICATE_DISMISSED.name}
    read = events_of_customers(family_of(card.pk), types=types, before=before, limit=PAGE + 1)
    return History(_without_hidden_cards(user, read[:PAGE]), has_more=len(read) > PAGE)


def customer_list(
    user: StaffUser, filters: CustomerFilters, *, after: CustomerName | None = None
) -> CustomerPage:
    """`after` is the last card that the person already has on the screen."""
    require_permission(user, CUSTOMERS_VIEW)
    # why: a merged card only leads to another one, which this person may not be allowed to see.
    cards = Customer.objects.filter(state=filters.state).exclude(state=CustomerState.MERGED)
    found = _found(visible(user, cards), filters)
    if after:
        # why: a number of a page would skip or repeat a card when somebody adds another one.
        found = found.filter(Q(name__gt=after.name) | Q(name=after.name, pk__gt=after.id))
    rows = found.select_related("owner").annotate(city=_city()).order_by("name", "id")
    # One more than the page says whether there is a next one.
    read = list(rows[: PAGE + 1])
    return CustomerPage(tuple(map(_row, read[:PAGE])), has_more=len(read) > PAGE)


def duplicates_to_decide(user: StaffUser, *, customer_id: UUID | None = None) -> DuplicatePage:
    """All that wait, or those of one card."""
    require_permission(user, CUSTOMERS_VIEW)
    waiting = DuplicateCandidate.objects.filter(
        decision="", first__state=CustomerState.ACTIVE, second__state=CustomerState.ACTIVE
    )
    if customer_id:
        waiting = waiting.filter(Q(first=customer_id) | Q(second=customer_id))
    pairs = visible(user, waiting).select_related("first", "second").order_by("id")
    read = list(pairs[: PAGE + 1])
    shown = tuple(
        DuplicatePair(
            id=pair.pk,
            reasons=tuple(map(DuplicateReason, pair.reasons)),
            first=CustomerName(pair.first_id, pair.first.name),
            second=CustomerName(pair.second_id, pair.second.name),
        )
        for pair in read[:PAGE]
    )
    return DuplicatePage(shown, has_more=len(read) > PAGE)


def possible_owners(user: StaffUser) -> list[PossibleOwner]:
    """Who may take care of a customer, with the lines that decide of which one."""
    require_permission(user, CUSTOMERS_VIEW)
    team = StaffUser.objects.filter(is_active=True).order_by("full_name", "pk")
    owners = [
        PossibleOwner(one.pk, one.full_name, _lines_of(one))
        for one in team
        if has_permission(one, CUSTOMERS_VIEW)
    ]
    return [one for one in owners if one.lines]


def _lines_of(user: StaffUser) -> tuple[BusinessLine, ...]:
    if user.role == Role.OWNER:
        return tuple(BusinessLine)
    switched_on = lines_switched_on(user)
    return tuple(line for line in BusinessLine if line in switched_on)


def _sees_lines(user: StaffUser, lines: list[str]) -> bool:
    return any(has_line(user, line) for line in lines)


def _undoable_merge(user: StaffUser, card: Customer) -> UndoableMerge | None:
    merge = CustomerMerge.objects.filter(
        target=card, undone_at=None, target_version=card.version
    ).first()
    if merge is None or card.state != CustomerState.ACTIVE:
        return None
    if not _sees_lines(user, merge.target_before.get("lines", card.lines)):
        # why: after undoing, the card would not be theirs any more, so the action refuses.
        return None
    source = visible(user, Customer.objects.filter(pk=merge.source_id)).first()
    return UndoableMerge(merge.pk, CustomerName(source.pk, source.name)) if source else None


def _without_hidden_cards(
    user: StaffUser, events: list[TimelineEntry]
) -> tuple[TimelineEntry, ...]:
    """After undoing a merge the other card may belong to a line that this person does not have."""
    others = {event.id: UUID(other) for event in events if (other := _other_card(event))}
    cards = visible(user, Customer.objects.filter(pk__in=others.values()))
    seen = {*cards.values_list("pk", flat=True)}
    hidden = {event_id for event_id, other in others.items() if other not in seen}
    return tuple(replace(one, details={}) if one.id in hidden else one for one in events)


def _other_card(event: TimelineEntry) -> str | None:
    data = event.details.get("data")
    return data.get("from_id") if isinstance(data, dict) else None


def _found(customers: QuerySet[Customer], filters: CustomerFilters) -> QuerySet[Customer]:
    if filters.kind:
        customers = customers.filter(kind=filters.kind)
    if filters.line:
        customers = customers.filter(lines__contains=[filters.line])
    if filters.owner_id:
        customers = customers.filter(owner=filters.owner_id)
    if filters.text.strip():
        customers = customers.filter(_says(filters.text))
    return customers


def _says(text: str) -> Q:
    """The name, the NIP, the phone or the e-mail."""
    people = Contact.objects.filter(customer=OuterRef("pk"))
    if "@" in text:
        return Q(Exists(people.filter(email__contains=text.strip().lower())))
    # Ways of writing the country: PL before a NIP, 00 before a phone.
    number = text.strip().upper().removeprefix("PL")
    digits = "".join(sign for sign in number if sign.isascii() and sign.isdigit()).removeprefix(
        "00"
    )
    key = name_key(text)
    # Text of signs only, or of a legal form only, finds nothing rather than everybody.
    says = Q(name_key__contains=key) if key else Q(pk__in=[])
    if len(digits) >= _FEWEST_DIGITS and not any(sign.isalpha() for sign in number):
        says |= Q(nip__startswith=digits) | Q(Exists(people.filter(phone__contains=digits)))
    return says


def _city() -> Coalesce:
    addresses = Address.objects.filter(customer=OuterRef("pk")).order_by("id").values("city")
    headquarters = addresses.filter(kind=AddressKind.HEADQUARTERS)
    return Coalesce(
        Subquery(headquarters[:1]),
        Subquery(addresses[:1]),
        Value(""),
        output_field=CharField(),
    )


def _names(user: StaffUser, ids: set[UUID]) -> dict[UUID, CustomerName]:
    """Under the identifiers that were asked for, with those of the cards as they are now."""
    now = {asked: current_id(asked) for asked in ids}
    seen = visible(user, Customer.objects.filter(pk__in=now.values()))
    names = dict(seen.values_list("pk", "name"))
    return {
        asked: CustomerName(current, names[current])
        for asked, current in now.items()
        if current in names
    }


def _lines(customer: Customer) -> tuple[BusinessLine, ...]:
    return tuple(map(BusinessLine, customer.lines))


def _main_first(contact: Contact) -> tuple[bool, UUID]:
    return not contact.is_main, contact.pk


def _person(contact: Contact) -> PersonOnCard:
    return PersonOnCard(
        id=contact.pk,
        first_name=contact.first_name,
        last_name=contact.last_name,
        role=contact.role,
        phone=contact.phone,
        email=contact.email,
        is_main=contact.is_main,
        consents=tuple(
            map(_consent, sorted(contact.consents.all(), key=lambda one: one.pk, reverse=True))
        ),
    )


def _consent(consent: Consent) -> ConsentOnCard:
    return ConsentOnCard(
        id=consent.pk,
        channel=ConsentChannel(consent.channel),
        purpose=ConsentPurpose(consent.purpose),
        source=ConsentSource(consent.source),
        text_version=consent.text_version,
        given_for=consent.given_for,
        given_at=consent.given_at,
        withdrawn_at=consent.withdrawn_at,
        ended_by_new_address=consent.ended_by_new_address,
    )


def _address(address: Address) -> AddressOnCard:
    return AddressOnCard(
        id=address.pk,
        kind=AddressKind(address.kind),
        street=address.street,
        postal_code=address.postal_code,
        city=address.city,
    )


def _row(customer: Customer) -> CustomerRow:
    city: str | None = getattr(customer, "city", None)
    return CustomerRow(
        id=customer.pk,
        name=customer.name,
        kind=CustomerKind(customer.kind),
        city=city or "",
        lines=_lines(customer),
        owner_name=customer.owner.full_name,
    )
