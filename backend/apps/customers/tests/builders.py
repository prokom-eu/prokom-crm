"""Customers for tests. Companies, people and numbers are made up."""

from dataclasses import replace
from datetime import timedelta
from typing import Any
from uuid import UUID

from apps.customers.application.commands import (
    change_person,
    create_customer,
    give_consent,
    merge_customers,
)
from apps.customers.application.dto import CardData, ConsentData, PersonData
from apps.customers.domain.cards import (
    AddressKind,
    ConsentChannel,
    ConsentPurpose,
    ConsentSource,
    CustomerKind,
    CustomerSource,
    CustomerState,
)
from apps.customers.models import (
    Address,
    Consent,
    Contact,
    Customer,
    CustomerMerge,
    DuplicateCandidate,
)
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.permissions.models import AccessSwitch
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind

NIP = "1234563218"
OTHER_NIP = "1111111111"
BUSINESS, SHOPS = BusinessLine.BUSINESS, BusinessLine.SHOPS
ANNA = PersonData(
    first_name="Anna", last_name="Zmyślona", phone="600 000 000", email="anna@przyklad.pl"
)
YES = ConsentData(
    channel=ConsentChannel.EMAIL,
    purpose=ConsentPurpose.ADVERTISING,
    source=ConsentSource.IN_PERSON,
    text_version="2027-01",
    given_at=NOW - timedelta(days=1),
    given_for="anna@przyklad.pl",
)
YES_BY_SMS = replace(YES, channel=ConsentChannel.SMS, given_for="+48600000000")


def seller(
    *lines: BusinessLine, email: str = "anna@example.test", role: Role = Role.SALES
) -> StaffUser:
    user = staff(email, role=role)
    for line in lines or (BUSINESS,):
        AccessSwitch.objects.create(user=user, kind=SwitchKind.LINE, target=line, enabled=True)
    return user


def boss() -> StaffUser:
    return StaffUser.objects.filter(role=Role.OWNER).first() or staff(
        "wlasciciel@example.test", role=Role.OWNER
    )


def as_(user: StaffUser, key: str = "") -> Context:
    return Context.for_person(user, clock=CLOCK, idempotency_key=key or str(new_id()))


def card(name: str = "Hotel Halny (przykład)", *lines: BusinessLine, **fields: object) -> CardData:
    wanted = {"kind": CustomerKind.COMPANY, "lines": lines or (BUSINESS,), **fields}
    return CardData(name=name, **wanted)  # type: ignore[arg-type]  # why: fields given by a test


def customer(
    name: str = "Hotel Halny (przykład)",
    *lines: BusinessLine,
    person: PersonData | None = None,
    owner: StaffUser | None = None,
    **fields: object,
) -> Customer:
    """Added by the owner of the system, so nothing here depends on rights."""
    who = boss()
    added: UUID = create_customer(
        as_(who), card=card(name, *lines, **fields), owner_id=(owner or who).pk, person=person
    )
    return Customer.objects.get(pk=added)


def change(contact: Contact, person: PersonData) -> None:
    """From a fresh screen."""
    on = Customer.objects.get(contacts=contact)
    change_person(
        as_(boss()), contact_id=contact.pk, customer_id=on.pk, version=on.version, person=person
    )


def address_of(owner: Customer) -> Address:
    return Address.objects.create(
        customer=owner, kind=AddressKind.DELIVERY, street="Zmyślona 1", city="Rabka-Zdrój"
    )


def on_screen(contact: Contact) -> dict[str, Any]:
    """What the screen sends back about a person on a card that nobody has changed yet."""
    return {"contact_id": contact.pk, "customer_id": contact.customer.pk, "version": 1}


def duplicates() -> DuplicateCandidate:
    """Two cards with one NIP."""
    customer("Karczma Watra", nip=NIP)
    customer("Watra Maria W.", nip=NIP)
    return DuplicateCandidate.objects.get()


def merged() -> CustomerMerge:
    pair = duplicates()
    merge_customers(as_(boss()), source_id=pair.first_id, target_id=pair.second_id)
    return CustomerMerge.objects.get()


def consented() -> Consent:
    contact = customer(person=ANNA).contacts.get()
    give_consent(as_(boss()), contact_id=contact.pk, consent=YES)
    return Consent.objects.get()


def _company(pk: UUID, *, merged_into: Customer | None = None) -> Customer:
    return Customer.objects.create(
        pk=pk,
        kind=CustomerKind.COMPANY,
        name="Karczma Watra",
        lines=[BUSINESS],
        owner=boss(),
        source=CustomerSource.UNKNOWN,
        state=CustomerState.MERGED if merged_into else CustomerState.ACTIVE,
        merged_into=merged_into,
        created_at=NOW,
    )


def customer_with_everything(user: StaffUser, pk: UUID) -> None:
    """Under one identifier, so one address leads to each of them; the user may see it all."""
    AccessSwitch.objects.create(user=user, kind=SwitchKind.LINE, target=BUSINESS, enabled=True)
    kept = _company(pk)
    gone = _company(new_id(), merged_into=kept)
    person = Contact.objects.create(pk=pk, customer=kept, first_name="Maria")
    Consent.objects.create(
        pk=pk,
        contact=person,
        channel=YES.channel,
        purpose=YES.purpose,
        source=YES.source,
        text_version=YES.text_version,
        given_at=YES.given_at,
    )
    DuplicateCandidate.objects.create(
        pk=pk, first_id=min(pk, gone.pk), second_id=max(pk, gone.pk), reasons=["NAME"]
    )
    CustomerMerge.objects.create(
        pk=pk,
        source=gone,
        target=kept,
        target_version=1,
        moved={"contacts": [], "addresses": [], "refs": []},
        target_before={},
        merged_by=boss(),
        merged_at=NOW,
    )
