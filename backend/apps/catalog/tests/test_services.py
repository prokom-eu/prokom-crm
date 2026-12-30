"""The price list of services (step 1.12, KA 3)."""

from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest

from apps.catalog.application.commands import add_service, change_service, set_rate
from apps.catalog.application.dto import ServiceData
from apps.catalog.application.errors import (
    CatalogChangedError,
    InvalidAmountOfMoneyError,
    RateInThePastError,
    ServiceNotInPolishMoneyError,
)
from apps.catalog.application.queries import service_list
from apps.catalog.models import ServiceItem, ServiceRate
from apps.catalog.tests.builders import TODAY, as_, boss, pln, rate, service
from core.auth.tests.builders import staff
from core.domain.lines import BusinessLine
from core.domain.money import Money
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
DAY = timedelta(days=1)


def test_service_has_a_price_a_cost_a_time_and_a_line() -> None:
    service("Montaż kamery", line=BusinessLine.INSTALLATIONS, unit="punkt")

    (shown,) = service_list(boss(), day=TODAY)

    assert (shown.name, shown.unit, shown.line) == (
        "Montaż kamery",
        "punkt",
        BusinessLine.INSTALLATIONS,
    )
    assert (shown.net, shown.cost_net, shown.minutes) == (pln("150.00"), pln("62.00"), 60)
    assert (shown.is_example, shown.valid_from) == (False, TODAY)


def test_new_rate_is_a_new_row_with_its_day() -> None:
    added = service()

    set_rate(as_(boss()), service_id=added.pk, rate=rate("170.00"), valid_from=TODAY + 7 * DAY)

    by_day = [
        [str(one.net.amount) for one in service_list(boss(), day=TODAY + days * DAY)]
        for days in (-1, 0, 6, 7)
    ]
    assert by_day == [[], ["150.00"], ["150.00"], ["170.00"]]
    assert ServiceRate.objects.count() == 2
    assert Event.objects.get(type="catalog.rate.set").payload == {
        "data": {"net": "170.00", "valid_from": "2027-01-21"}
    }


def test_rate_cannot_change_a_day_that_has_passed() -> None:
    added = service()

    with pytest.raises(RateInThePastError):
        set_rate(as_(boss()), service_id=added.pk, rate=rate(), valid_from=TODAY - DAY)
    with pytest.raises(InvalidAmountOfMoneyError):
        set_rate(as_(boss()), service_id=added.pk, rate=rate("-1.00"), valid_from=TODAY)
    with pytest.raises(ServiceNotInPolishMoneyError):
        euro = rate(cost_net=Money(Decimal(62), "EUR"))
        set_rate(as_(boss()), service_id=added.pk, rate=euro, valid_from=TODAY)
    assert ServiceRate.objects.count() == 1


def test_line_gets_its_own_services_and_those_of_every_line() -> None:
    service("Dojazd")
    service("Montaż", line=BusinessLine.INSTALLATIONS)
    service("Przeniesienie danych", line=BusinessLine.SHOPS)

    shown = service_list(boss(), day=TODAY, line=BusinessLine.SHOPS)

    assert [one.name for one in shown] == ["Dojazd", "Przeniesienie danych"]


def test_cost_of_a_service_is_only_for_those_who_may_see_it() -> None:
    service()

    (for_sales,) = service_list(staff("a@example.test", role=Role.SALES), day=TODAY)
    (for_shop,) = service_list(staff("b@example.test", role=Role.SHOP), day=TODAY)

    assert for_sales.cost_net == pln("62.00")
    assert (for_shop.net, for_shop.cost_net) == (pln("150.00"), None)
    assert "62.00" not in repr(for_sales)


def test_only_the_owner_sets_rates() -> None:
    added = service()
    sales = staff(role=Role.SALES)
    data = ServiceData(name="Inna", unit="szt.")

    for action in (
        lambda: add_service(as_(sales), service=data, rate=rate()),
        lambda: change_service(as_(sales), service_id=added.pk, version=1, service=data),
        lambda: set_rate(as_(sales), service_id=added.pk, rate=rate(), valid_from=TODAY),
    ):
        with pytest.raises(AccessDeniedError):
            action()


def test_description_can_be_corrected_without_touching_the_rate() -> None:
    added = service()
    better = ServiceData(name="Godzina pracy serwisanta", unit="godzina", description="zdalnie")

    change_service(as_(boss()), service_id=added.pk, version=1, service=better)

    assert ServiceItem.objects.get().name == "Godzina pracy serwisanta"
    assert ServiceRate.objects.count() == 1
    with pytest.raises(CatalogChangedError):
        change_service(as_(boss()), service_id=added.pk, version=1, service=better)


def test_price_list_takes_the_same_number_of_queries_for_any_length(
    django_assert_num_queries: Any,
) -> None:
    user = boss()
    for name in ("Dojazd", "Montaż", "Szkolenie"):
        service(name)

    with django_assert_num_queries(3):
        assert len(service_list(user, day=TODAY)) == 3
