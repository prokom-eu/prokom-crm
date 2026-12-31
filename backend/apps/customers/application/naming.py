"""Customers for the sentences of the bar (docs/22 §3)."""

import re
from typing import Any

from django.db.models import Exists, OuterRef, Q, QuerySet, Value
from django.db.models.functions import Concat

from apps.customers.domain.cards import CustomerState
from apps.customers.domain.recognising import numbers_in
from apps.customers.models import Contact, Customer
from apps.customers.permissions import CUSTOMERS_EDIT, CUSTOMERS_VIEW, MODULE
from core.command.domain.sentence import Named, Verb
from core.command.registry import BarCommand, CustomerNames
from core.search.application.fitting import plain


def _find(beginnings: tuple[str, ...]) -> QuerySet[Any]:
    """Those with a word that begins like this, in the name or in the name of a person."""
    word = rf"\m({'|'.join(re.escape(one) for one in beginnings)})"
    people = Contact.objects.alias(
        searched=plain(Concat("first_name", Value(" "), "last_name"))
    ).filter(customer=OuterRef("pk"), searched__regex=word)
    return (
        Customer.objects.filter(state=CustomerState.ACTIVE)
        .alias(searched=plain(Concat("name", Value(" "), "short_name")))
        .filter(Q(searched__regex=word) | Q(Exists(people)))
        .prefetch_related("contacts")
        .order_by("name", "id")
    )


def _named(customer: Customer) -> Named:
    # The main person first: the phone is theirs, if they have one.
    people = sorted(customer.contacts.all(), key=lambda one: (not one.is_main, one.pk))
    return Named(
        customer.pk,
        customer.name,
        tuple(
            filter(None, (customer.short_name, *(f"{p.first_name} {p.last_name}" for p in people)))
        ),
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
    ),
    module=MODULE.code,
    # Because the call is written down on the timeline.
    permission=CUSTOMERS_EDIT,
)
