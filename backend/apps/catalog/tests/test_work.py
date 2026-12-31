"""Goods for other apps, which show their costs only to those who may see them."""

from dataclasses import fields
from datetime import date, timedelta
from typing import Any

import pytest

from apps.catalog.application.commands import add_purchase_price, set_rate
from apps.catalog.application.dto import Parameter
from apps.catalog.application.work import (
    CostOnDay,
    ToCopy,
    products_to_copy,
    services_to_copy,
)
from apps.catalog.tests.builders import TODAY, as_, boss, pln, price, priced, product, rate, service
from core.auth.tests.builders import staff
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
TOMORROW = TODAY + timedelta(days=1)
BUSINESS = BusinessLine.BUSINESS


def product_cost(thing: Any, day: date) -> CostOnDay | None:
    return products_to_copy(boss(), {thing.pk}, day=day)[thing.pk].cost


def service_on(work: Any, day: date) -> ToCopy:
    return services_to_copy(boss(), {work.pk}, day=day, line=BUSINESS)[work.pk]


def test_cost_of_a_product_is_the_one_in_force_on_that_day() -> None:
    thing = priced("100.00", supplier="Hurtownia Tajna")
    add_purchase_price(as_(boss()), product_id=thing.pk, price=price("110.00", TOMORROW))

    assert product_cost(thing, TODAY) == CostOnDay(pln("100.00"), "MANUAL", TODAY, None)
    assert product_cost(thing, TOMORROW) == CostOnDay(pln("110.00"), "MANUAL", TOMORROW, None)


def test_many_products_come_each_with_its_own_cost() -> None:
    first, second = priced("100.00"), priced("200.00")
    unknown = product("Kabel", parameters=(Parameter("Długość", "5 m"),))

    found = products_to_copy(boss(), {first.pk, second.pk, unknown.pk, new_id()}, day=TODAY)

    assert found.keys() == {first.pk, second.pk, unknown.pk}
    costs = {one.id: one.cost.net if one.cost else None for one in found.values()}
    assert costs == {first.pk: pln("100.00"), second.pk: pln("200.00"), unknown.pk: None}
    assert found[unknown.pk].parameters == (("Długość", "5 m"),)


def test_service_comes_with_the_price_and_the_cost_of_that_day() -> None:
    work = service()
    set_rate(
        as_(boss()),
        service_id=work.pk,
        rate=rate("180.00", cost_net=pln("70.00")),
        valid_from=TOMORROW,
    )

    today, tomorrow = service_on(work, TODAY), service_on(work, TOMORROW)

    assert (today.net, tomorrow.net) == (pln("150.00"), pln("180.00"))
    assert today.cost == CostOnDay(pln("62.00"), "SERVICE_RATE", None, None)
    assert tomorrow.cost == CostOnDay(pln("70.00"), "SERVICE_RATE", None, None)


def test_service_of_another_line_or_without_a_rate_yet_is_left_out() -> None:
    work, shop = service(), service("Serwis kasy", line=BusinessLine.SHOPS)
    before = TODAY - timedelta(days=1)

    assert services_to_copy(boss(), {shop.pk}, day=TODAY, line=BUSINESS) == {}
    assert services_to_copy(boss(), {work.pk}, day=before, line=BUSINESS) == {}


def test_goods_are_only_for_those_who_see_the_catalog() -> None:
    person = staff(role=Role.TIME_ONLY)

    with pytest.raises(AccessDeniedError):
        products_to_copy(person, set(), day=TODAY)
    with pytest.raises(AccessDeniedError):
        services_to_copy(person, set(), day=TODAY, line=BUSINESS)


def test_supplier_is_not_given_away_and_the_cost_stays_out_of_logs() -> None:
    thing = priced("123.45", supplier="Hurtownia Tajna")

    found = products_to_copy(boss(), {thing.pk}, day=TODAY)[thing.pk]

    assert {one.name for one in fields(CostOnDay)} == {"net", "source", "known_since", "valid_to"}
    for secret in ("123.45", "MANUAL", "Hurtownia Tajna"):
        assert secret not in repr((found, found.cost))
