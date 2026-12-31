"""What the bar at the top finds here (docs/22)."""

from typing import Any

from django.db.models import F, OuterRef, Q, QuerySet, Subquery, Value
from django.db.models.functions import Concat

from apps.customers.application.finding import city_of_card, says
from apps.customers.domain.cards import CustomerState
from apps.customers.models import Contact, Customer
from apps.customers.permissions import CUSTOMERS_VIEW, MODULE
from core.search.application.fitting import fitting
from core.search.registry import SearchSource


def _find(text: str) -> QuerySet[Any]:
    """By the name, a person, the NIP, the phone or the e-mail."""
    names = fitting(Customer.objects.all(), Concat("name", Value(" "), "short_name"), text)
    # The person who fits is shown, or nobody would know why this customer has been found.
    full_name = Concat("first_name", Value(" "), "last_name")
    people = fitting(Contact.objects.filter(customer=OuterRef("pk")), full_name, text)
    person = people.annotate(full_name=full_name).values("full_name")[:1]
    active = Customer.objects.filter(state=CustomerState.ACTIVE)
    return (
        active.annotate(
            person=Subquery(person),
            city=city_of_card(),
            fit=Subquery(names.filter(pk=OuterRef("pk")).values("fit")[:1]),
        )
        .filter(Q(fit__isnull=False) | Q(person__isnull=False) | says(text))
        .order_by(F("fit").desc(nulls_last=True), "name", "id")
    )


def _detail(customer: Customer) -> str:
    return ", ".join(filter(None, (getattr(customer, "person", ""), getattr(customer, "city", ""))))


SOURCE = SearchSource(
    kind="customer",
    model=Customer,
    module=MODULE.code,
    view=CUSTOMERS_VIEW,
    find=_find,
    title=lambda customer: customer.name,
    detail=_detail,
)
