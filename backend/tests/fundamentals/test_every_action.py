"""Fundaments 1, 3 and 7 (docs/05 §10) and the ban on machines, on every action of the system.

A new action without an example here stops CI. Made-up actions show that the checks work.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

import pytest

from apps.bridge.models import Batch, BridgeClient, StagedRecord, TokenRefusal
from apps.bridge.tests.builders import batch, computer
from apps.catalog.application.dto import ImportedProduct, ItemData, ProductData, ServiceData
from apps.catalog.models import Bundle, Product, PurchasePrice, ServiceItem, ServiceRate
from apps.catalog.tests import builders as catalog
from apps.customers.application.dto import AddressData, PersonData
from apps.customers.domain.cards import AddressKind, CustomerState
from apps.customers.models import Address, Consent, Contact, Customer, CustomerMerge
from apps.customers.models import DuplicateCandidate as Pair
from apps.customers.tests import builders as customers
from core.actions.application.context import Context, HumanOnlyError
from core.actions.registry import Action, ActionInfo, registry
from core.actions.tests.example import CATALOGUE, codes, register_example
from core.auth.application.session_time import IDLE_MINUTES
from core.auth.tests.builders import CLOCK, staff
from core.domain.ids import ObjectRef, new_id
from core.events.domain.actor import Actor
from core.events.models import Event
from core.events.registry import event_types
from core.feedback.models import Feedback
from core.files.application.commands import Content
from core.files.models import StoredFile
from core.files.tests.builders import OWNER_KIND, customer_of, register_file_owner
from core.modules.models import ModuleSwitch
from core.permissions.application.access import AccessDeniedError
from core.permissions.registry import registry as permissions
from core.permissions.roles import Role
from core.settings.models import Setting

pytestmark = pytest.mark.django_db
MONTAGE = ServiceData(name="Montaż kamery", unit="punkt")


@dataclass(frozen=True)
class Example:
    """How to try an action: it has to add one record and one event."""

    # May first create what the action needs, also with other actions.
    inputs: Callable[[], dict[str, object]]
    count_records: Callable[[], int]


EXAMPLES = {
    "bridge.accept_batch": Example(
        lambda: {"client_id": computer().pk, "batch": batch(), "program_version": "0.1.0"},
        StagedRecord.objects.count,
    ),
    "bridge.add_client": Example(lambda: {"name": "Serwer w biurze"}, BridgeClient.objects.count),
    "bridge.issue_token": Example(
        lambda: {"client_id": computer(token=None).pk, "token_digest": "ab" * 32},
        BridgeClient.objects.filter(token_digest__isnull=False).count,
    ),
    "bridge.note_refused_token": Example(lambda: {"client_id": None}, TokenRefusal.objects.count),
    "bridge.refuse_batch": Example(
        lambda: {
            "client_id": computer().pk,
            "label": batch().label,
            "size": 1,
            "program_version": "0.1.0",
            "problem": "unknown_batch_format",
        },
        Batch.objects.count,
    ),
    "bridge.withdraw_token": Example(
        lambda: {"client_id": computer().pk},
        BridgeClient.objects.filter(token_withdrawn_at__isnull=False).count,
    ),
    "catalog.add_bundle": Example(
        lambda: {"name": "Zestaw", "items": [ItemData(product_id=catalog.product().pk)]},
        Bundle.objects.count,
    ),
    "catalog.add_product": Example(
        lambda: {"product": ProductData(name="Router")}, Product.objects.count
    ),
    "catalog.add_purchase_price": Example(
        lambda: {"product_id": catalog.product().pk, "price": catalog.price()},
        PurchasePrice.objects.count,
    ),
    "catalog.add_service": Example(
        lambda: {"service": MONTAGE, "rate": catalog.rate()}, ServiceItem.objects.count
    ),
    "catalog.change_bundle": Example(
        lambda: {
            "bundle_id": catalog.bundle().pk,
            "version": 1,
            "name": "Zmieniony",
            "items": [ItemData(product_id=catalog.product().pk)],
        },
        Bundle.objects.filter(version=2).count,
    ),
    "catalog.change_product": Example(
        lambda: {
            "product_id": catalog.product().pk,
            "version": 1,
            "product": ProductData(name="Zmieniony"),
        },
        Product.objects.filter(version=2).count,
    ),
    "catalog.change_service": Example(
        lambda: {"service_id": catalog.service().pk, "version": 1, "service": MONTAGE},
        ServiceItem.objects.filter(version=2).count,
    ),
    "catalog.import": Example(
        lambda: {"products": [ImportedProduct(key="101", name="Router")]}, Product.objects.count
    ),
    "catalog.set_rate": Example(
        lambda: {
            "service_id": catalog.service().pk,
            "rate": catalog.rate(),
            "valid_from": catalog.TODAY,
        },
        ServiceRate.objects.count,
    ),
    "customers.add_address": Example(
        lambda: {
            "customer_id": customers.customer().pk,
            "address": AddressData(kind=AddressKind.DELIVERY, city="Rabka-Zdrój"),
        },
        Address.objects.count,
    ),
    "customers.add_person": Example(
        lambda: {"customer_id": customers.customer().pk, "person": customers.ANNA},
        Contact.objects.count,
    ),
    "customers.archive": Example(
        lambda: {"customer_id": customers.customer().pk},
        Customer.objects.filter(state=CustomerState.ARCHIVED).count,
    ),
    "customers.assign": Example(
        lambda: {
            "customer_id": customers.customer().pk,
            "owner_id": customers.seller(email="nowa@example.test").pk,
        },
        Customer.objects.filter(owner__email="nowa@example.test").count,
    ),
    "customers.change_address": Example(
        lambda: {
            "address_id": (known := customers.address_of(customers.customer())).pk,
            "customer_id": known.customer_id,
            "version": 1,
            "address": AddressData(kind=AddressKind.DELIVERY, city="Zakopane"),
        },
        Address.objects.filter(city="Zakopane").count,
    ),
    "customers.change_person": Example(
        lambda: {
            **customers.on_screen(customers.customer(person=customers.ANNA).contacts.get()),
            "person": PersonData(first_name="Maria"),
        },
        Contact.objects.filter(first_name="Maria").count,
    ),
    "customers.create": Example(
        lambda: {"card": customers.card(), "owner_id": customers.boss().pk},
        Customer.objects.count,
    ),
    "customers.dismiss_duplicate": Example(
        lambda: {"pair_id": customers.duplicates().pk}, Pair.objects.exclude(decision="").count
    ),
    "customers.edit": Example(
        lambda: {
            "customer_id": customers.customer().pk,
            "version": 1,
            "card": customers.card("Nowa nazwa"),
        },
        Customer.objects.filter(name="Nowa nazwa").count,
    ),
    "customers.give_consent": Example(
        lambda: {
            "contact_id": customers.customer(person=customers.ANNA).contacts.get().pk,
            "consent": customers.YES,
        },
        Consent.objects.count,
    ),
    "customers.merge": Example(
        lambda: {
            "source_id": customers.customer("Watra").pk,
            "target_id": customers.customer("Karczma Watra").pk,
        },
        CustomerMerge.objects.count,
    ),
    "customers.remove_address": Example(
        lambda: {
            "address_id": (known := customers.address_of(customers.customer())).pk,
            "customer_id": known.customer_id,
            "version": 1,
        },
        lambda: int(Customer.objects.exists() and not Address.objects.exists()),
    ),
    "customers.undo_merge": Example(
        lambda: {"merge_id": customers.merged().pk},
        CustomerMerge.objects.filter(undone_at__isnull=False).count,
    ),
    "customers.withdraw_consent": Example(
        lambda: {"consent_id": customers.consented().pk},
        Consent.objects.filter(withdrawn_at__isnull=False).count,
    ),
    "example.add": Example(lambda: {"name": "a"}, lambda: len(codes())),
    "example.send": Example(lambda: {"name": "a"}, lambda: len(codes())),
    "feedback.send": Example(
        lambda: {"screen": "/klienci", "text": "Za małe litery"}, Feedback.objects.count
    ),
    "files.add": Example(
        lambda: {
            "owner": ObjectRef(OWNER_KIND, customer_of(staff("klient@example.test")).pk),
            "name": "umowa.pdf",
            "content": Content(sha256="ab" * 32, size=1, media_type="application/pdf"),
        },
        StoredFile.objects.count,
    ),
    "modules.switch": Example(
        lambda: {"module": "customers", "enabled": False}, ModuleSwitch.objects.count
    ),
    "settings.change": Example(
        lambda: {"key": IDLE_MINUTES.key, "value": 30}, Setting.objects.count
    ),
}
ACTIONS = [*registry, *CATALOGUE]


def only(wanted: Callable[[ActionInfo], bool]) -> list[Action]:
    return [action for action in ACTIONS if wanted(action.info)]


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_example(monkeypatch)
    register_file_owner(monkeypatch)


def without_example(actions: Iterable[Action]) -> set[str]:
    return {action.info.name for action in actions} - EXAMPLES.keys()


@dataclass(frozen=True)
class Trial:
    """One action with its input ready, and what it has added since then."""

    action: Action
    inputs: dict[str, object]
    before: tuple[int, int]

    @classmethod
    def of(cls, action: Action) -> Trial:
        inputs = EXAMPLES[action.info.name].inputs()
        return cls(action, inputs, _count(action))

    def run(self, ctx: Context) -> object:
        return self.action(ctx, **self.inputs)

    def added(self) -> tuple[int, int]:
        records, events = _count(self.action)
        return records - self.before[0], events - self.before[1]


def _count(action: Action) -> tuple[int, int]:
    return EXAMPLES[action.info.name].count_records(), Event.objects.count()


def person(role: Role = Role.OWNER, *, is_active: bool = True) -> Context:
    user = staff(role=role, is_active=is_active)
    return Context.for_person(user, clock=CLOCK, idempotency_key="k1")


def somebody_without(right: str) -> Context:
    allowed = permissions.get(right).roles | {Role.OWNER}
    others = [role for role in Role if role not in allowed]
    # why: a right that every role has is still refused to a disabled account.
    return person(others[0]) if others else person(is_active=False)


def machines(right: str) -> list[Context]:
    owner = staff("szef@example.test", role=Role.OWNER)
    agent = Actor.agent(new_id(), on_behalf_of=owner.pk)
    automation = Actor.automated("example.nightly")
    return [
        Context(actor=agent, user=owner, clock=CLOCK, idempotency_key="k1"),
        Context(actor=automation, granted={right}, clock=CLOCK, idempotency_key="k1"),
    ]


def test_every_action_has_an_example() -> None:
    assert ACTIONS
    assert without_example(ACTIONS) == set()


def test_missing_example_is_noticed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(EXAMPLES, "example.add")

    assert without_example(ACTIONS) == {"example.add"}


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_is_declared_with_a_known_right_and_event(action: Action) -> None:
    assert permissions.get(action.info.permission)
    assert event_types.get(action.info.emits)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_records_its_event(action: Action) -> None:
    trial = Trial.of(action)
    ctx = person()

    trial.run(ctx)

    event = Event.objects.order_by("id").last()
    assert event
    assert (event.type, event.actor_id) == (action.info.emits, ctx.actor.id)
    assert trial.added() == (1, 1)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_refuses_without_the_right(action: Action) -> None:
    trial = Trial.of(action)

    with pytest.raises(AccessDeniedError):
        trial.run(somebody_without(action.info.permission))

    assert trial.added() == (0, 0)


@pytest.mark.parametrize(
    "action", only(lambda info: info.idempotent), ids=lambda one: one.info.name
)
def test_every_idempotent_action_acts_once_for_one_key(action: Action) -> None:
    trial = Trial.of(action)
    ctx = person()

    first, second = trial.run(ctx), trial.run(ctx)

    assert first == second
    assert trial.added() == (1, 1)


@pytest.mark.parametrize(
    "action", only(lambda info: info.human_only), ids=lambda one: one.info.name
)
def test_every_action_for_people_refuses_machines(action: Action) -> None:
    trial = Trial.of(action)

    for ctx in machines(action.info.permission):
        with pytest.raises(HumanOnlyError):
            trial.run(ctx)

    assert trial.added() == (0, 0)
