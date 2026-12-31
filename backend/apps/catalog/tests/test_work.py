"""Costs for other apps, which show them only to those who may see them."""

from dataclasses import fields
from datetime import timedelta

import pytest

from apps.catalog.application.commands import add_purchase_price, set_rate
from apps.catalog.application.work import CostOnDay, product_cost, service_cost
from apps.catalog.tests.builders import TODAY, as_, boss, pln, price, priced, product, rate, service

pytestmark = pytest.mark.django_db
TOMORROW = TODAY + timedelta(days=1)


def test_cost_of_a_product_is_the_one_in_force_on_that_day() -> None:
    thing = priced("100.00", supplier="Hurtownia Tajna")
    add_purchase_price(as_(boss()), product_id=thing.pk, price=price("110.00", TOMORROW))

    assert product_cost(thing.pk, TODAY) == CostOnDay(pln("100.00"), "MANUAL", TODAY, None)
    assert product_cost(thing.pk, TOMORROW) == CostOnDay(pln("110.00"), "MANUAL", TOMORROW, None)


def test_product_that_nobody_has_bought_has_no_cost() -> None:
    assert product_cost(product().pk, TODAY) is None


def test_cost_of_a_service_follows_its_rate_and_never_gets_old() -> None:
    work = service()
    set_rate(as_(boss()), service_id=work.pk, rate=rate(cost_net=pln("70.00")), valid_from=TOMORROW)

    assert service_cost(work.pk, TODAY) == CostOnDay(pln("62.00"), "SERVICE_RATE", None, None)
    assert service_cost(work.pk, TOMORROW) == CostOnDay(pln("70.00"), "SERVICE_RATE", None, None)
    assert service_cost(product().pk, TODAY) is None


def test_supplier_is_not_given_away_and_the_amount_stays_out_of_logs() -> None:
    cost = product_cost(priced("123.45", supplier="Hurtownia Tajna").pk, TODAY)

    assert {one.name for one in fields(CostOnDay)} == {"net", "source", "known_since", "valid_to"}
    assert "123.45" not in repr(cost)
