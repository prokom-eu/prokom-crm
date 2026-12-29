"""Customers for tests. Companies, people and numbers are made up."""

from uuid import UUID

from apps.customers.application.commands import create_customer
from apps.customers.application.dto import CardData, PersonData
from apps.customers.domain.cards import CustomerKind
from apps.customers.models import Customer
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, staff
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


def seller(
    *lines: BusinessLine, email: str = "anna@example.test", role: Role = Role.SALES
) -> StaffUser:
    user = staff(email, role=role)
    for line in lines or (BUSINESS,):
        AccessSwitch.objects.create(user=user, kind=SwitchKind.LINE, target=line, enabled=True)
    return user


def boss() -> StaffUser:
    return StaffUser.objects.filter(role=Role.OWNER).first() or staff(
        "szef@example.test", role=Role.OWNER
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
