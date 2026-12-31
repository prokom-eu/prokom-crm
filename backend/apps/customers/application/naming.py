"""Customers for the sentences of the bar (docs/22 §3)."""

from functools import reduce
from operator import add
from typing import Any

from django.db.models import Case, Exists, OuterRef, Q, QuerySet, Value, When
from django.db.models.functions import Concat

from apps.customers.domain.cards import CustomerState
from apps.customers.domain.recognising import numbers_in
from apps.customers.models import Contact, Customer
from apps.customers.permissions import CUSTOMERS_EDIT, CUSTOMERS_VIEW, MODULE
from core.command.domain.sentence import Alias, Named, Need, Verb
from core.command.registry import BarCommand, CustomerNames
from core.search.application.fitting import plain


def _begins(pattern: str) -> Q:
    return Q(searched__regex=rf"\m{pattern}")


def _find(beginnings: tuple[str, ...]) -> QuerySet[Any]:
    """Those with a word that begins like this, in the name or in the name of a person."""
    people = Contact.objects.alias(
        searched=plain(Concat("first_name", Value(" "), "last_name"))
    ).filter(customer=OuterRef("pk"))
    fitting = [
        Case(When(_begins(one) | Q(Exists(people.filter(_begins(one)))), then=1), default=0)
        for one in beginnings
    ]
    return (
        Customer.objects.filter(state=CustomerState.ACTIVE)
        .alias(searched=plain(Concat("name", Value(" "), "short_name")))
        .annotate(points=reduce(add, fitting, Value(0)))
        .filter(points__gt=0)
        .prefetch_related("contacts")
        .order_by("-points", "name", "id")
    )


def _named(customer: Customer) -> Named:
    # The main person first: a call to the company is a call to them.
    people = sorted(customer.contacts.all(), key=lambda one: (not one.is_main, one.pk))
    also = [Alias(f"{one.first_name} {one.last_name}", one.phone, is_person=True) for one in people]
    if customer.short_name:
        also.append(Alias(customer.short_name))
    return Named(
        customer.pk,
        customer.name,
        tuple(also),
        phone=next((one.phone for one in people if one.phone), ""),
        line=customer.lines[0] if len(customer.lines) == 1 else "",
    )


def number_of(text: str) -> tuple[str, str] | None:
    """The NIP or the phone that is the whole text."""
    numbers = numbers_in(text)
    if numbers.nips:
        return "tax_id", numbers.nips[0]
    return ("phone", numbers.phones[0]) if numbers.phones else None


NAMES = CustomerNames(
    model=Customer, module=MODULE.code, view=CUSTOMERS_VIEW, find=_find, named=_named
)
CALL = BarCommand(
    verb=Verb(
        kind="call",
        starts=("zadzwon", "zadzwon do", "oddzwon", "oddzwon do"),
        about_customer=True,
        needs=(Need.NUMBER,),
    ),
    module=MODULE.code,
    # Because the call is written down on the timeline.
    permission=CUSTOMERS_EDIT,
)
