"""What we pay stays with those who may see it (docs/05 §2, docs/07 §2)."""

from collections.abc import Callable
from typing import Any

import pytest
import time_machine

from apps.catalog.application import commands, queries
from apps.catalog.application.dto import ItemData, ServiceData
from apps.catalog.models import Bundle
from apps.catalog.tests.builders import (
    TODAY,
    as_,
    boss,
    pln,
    price,
    priced,
    product,
    rate,
    service,
)
from core.actions.application.context import Context, HumanOnlyError
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.auth.tests.panel import Panel
from core.domain.ids import new_id
from core.events.domain.actor import Actor
from core.permissions.application.access import AccessDeniedError
from core.permissions.models import AccessSwitch
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind

pytestmark = pytest.mark.django_db
PAID, COST, SUPPLIER = "123.45", "67.89", "Hurtownia Tajna"
SECRETS = (PAID, COST, SUPPLIER)


def with_switch(user: StaffUser, *, enabled: bool) -> StaffUser:
    AccessSwitch.objects.update_or_create(
        user=user, kind=SwitchKind.PURCHASE_PRICES, defaults={"enabled": enabled}
    )
    return user


def catalog() -> tuple[Any, Any]:
    """A product, a service and a bundle, each with something to hide."""
    thing = priced(PAID, supplier=SUPPLIER)
    data = ServiceData(name="Montaż", unit="punkt")
    costs = rate(cost_net=pln(COST))
    work = commands.add_service(as_(boss()), service=data, rate=costs)
    items = [ItemData(product_id=thing.pk), ItemData(service_id=work)]
    commands.add_bundle(as_(boss()), name="Zestaw", items=items)
    return thing, work


def answers_for(user: StaffUser) -> str:
    thing, _work = catalog()
    addresses = (
        "/products",
        "/products?text=Tajna",
        f"/products/{thing.pk}",
        "/services",
        "/bundles",
    )
    with time_machine.travel(NOW, tick=False):
        panel = Panel(user, "/api/v1/catalog")
        answers = [panel.read(address) for address in addresses]
    assert [answer.status_code for answer in answers] == [200] * len(addresses)
    return "".join(answer.content.decode() for answer in answers)


@pytest.mark.parametrize("role", [Role.SHOP, Role.SALES])
def test_no_answer_holds_a_cost_for_a_person_without_the_right(role: Role) -> None:
    seen = answers_for(with_switch(staff(role=role), enabled=False))

    for secret in (*SECRETS, "cost", "price", "supplier"):
        assert secret not in seen


def test_person_with_the_right_sees_all_of_them() -> None:
    seen = answers_for(staff(role=Role.SALES))

    for secret in SECRETS:
        assert secret in seen


def test_taken_right_also_stops_a_repeated_answer() -> None:
    seller, thing = staff(role=Role.SALES), product()

    def add() -> object:
        return commands.add_purchase_price(as_(seller, "k1"), product_id=thing.pk, price=price())

    add()
    with_switch(seller, enabled=False)

    with pytest.raises(AccessDeniedError):
        add()


@pytest.mark.parametrize(
    "ask",
    [
        queries.product_list,
        queries.bundle_list,
        lambda user: queries.product_card(user, product().pk, day=TODAY),
        lambda user: queries.purchase_price_on(user, product().pk, TODAY),
        lambda user: queries.service_list(user, day=TODAY),
    ],
)
def test_every_question_asks_for_the_right_itself(ask: Callable[[StaffUser], object]) -> None:
    with pytest.raises(AccessDeniedError):
        ask(staff(role=Role.TIME_ONLY))


def test_costs_do_not_show_when_an_object_gets_into_a_log() -> None:
    thing, _work = catalog()
    shown = (
        price(PAID, supplier=SUPPLIER),
        rate(cost_net=pln(COST)),
        queries.purchase_price_on(boss(), thing.pk, TODAY),
        queries.product_card(boss(), thing.pk, day=TODAY),
        queries.service_list(boss(), day=TODAY),
    )

    for secret in SECRETS:
        assert secret not in repr(shown)


@pytest.mark.parametrize(
    ("name", "inputs"),
    [
        ("add_purchase_price", lambda: {"product_id": product().pk, "price": price()}),
        ("add_service", lambda: {"service": ServiceData(name="a", unit="b"), "rate": rate()}),
        (
            "set_rate",
            lambda: {"service_id": service().pk, "rate": rate(), "valid_from": TODAY},
        ),
        ("import_products", lambda: {"products": []}),
    ],
)
def test_agent_never_sets_a_price(name: str, inputs: Callable[[], dict[str, object]]) -> None:
    ready, owner = inputs(), boss()
    agent = Actor.agent(new_id(), on_behalf_of=owner.pk)
    ctx = Context(actor=agent, user=owner, clock=CLOCK, idempotency_key="k1")

    with pytest.raises(HumanOnlyError):
        getattr(commands, name)(ctx, **ready)


def test_only_these_actions_of_the_catalog_are_open_to_an_agent() -> None:
    """A new one has to be thought over (docs/05 §4)."""
    of_catalog = [action.info for action in registry if action.info.name.startswith("catalog.")]

    assert {info.name for info in of_catalog if not info.human_only} == {
        "catalog.add_bundle",
        "catalog.add_product",
        "catalog.change_bundle",
        "catalog.change_product",
    }
    assert not Bundle.objects.exists()
