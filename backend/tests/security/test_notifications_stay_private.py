"""Nobody reads or marks messages of another person, and owners learn about changes of access."""

import pytest

from core.actions.application.context import Context
from core.auth.application import reactions
from core.auth.application.accounts import disable_account, reset_second_factor
from core.auth.application.passwords import set_password
from core.auth.application.security_log import SecurityEventType
from core.auth.models import StaffUser
from core.auth.tests.browser import logged_in
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import ObjectRef, new_id
from core.events.application.deliveries import deliver_due
from core.events.application.log import record_event
from core.events.domain.actor import Actor
from core.modules.application.commands import switch_module
from core.modules.registry import modules
from core.modules.tests.builders import register_examples
from core.notifications.application.inbox import mark_read
from core.notifications.models import Notification
from core.permissions.application.switches import change_access
from core.permissions.roles import Role
from core.permissions.switches import Switch, SwitchKind

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner() -> StaffUser:
    return staff("szef@example.test", role=Role.OWNER, full_name="Jan Szefowski")


def told() -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for one in Notification.objects.order_by("id"):
        seen.setdefault(one.recipient.email, []).append(one.text)
    return seen


def test_message_of_another_person_can_be_neither_read_nor_marked() -> None:
    piotr = staff("piotr@example.test")
    message = Notification.objects.create(
        recipient=piotr,
        text="tylko dla Piotra",
        event_id=new_id(),
        source="x.y",
        created_at=NOW,
        occurred_at=NOW,
    )
    browser = logged_in(staff())[0]
    token = {"X-CSRFToken": browser.cookies["csrftoken"].value, "Origin": browser.origin}

    seen = browser.get("/api/v1/notifications")
    answer = browser.post(
        "/api/v1/notifications/read", {"ids": [str(message.pk)]}, format="json", headers=token
    )

    assert "Piotra" not in seen.content.decode()
    # The same answer as for an identifier that does not exist.
    assert (answer.status_code, answer.json()) == (200, {"unread": 0})
    message.refresh_from_db()
    assert message.read_at is None


def test_foreign_identifier_among_own_ones_changes_only_the_own_ones() -> None:
    anna, piotr = staff(), staff("piotr@example.test")
    own, foreign = (
        Notification.objects.create(
            recipient=person,
            text="x",
            event_id=new_id(),
            source="x.y",
            created_at=NOW,
            occurred_at=NOW,
        )
        for person in (anna, piotr)
    )

    assert mark_read(anna, [own.pk, foreign.pk], clock=CLOCK) == 0

    own.refresh_from_db()
    foreign.refresh_from_db()
    assert (own.read_at, foreign.read_at) == (NOW, None)


def test_every_owner_learns_what_changed_and_who_did_it(owner: StaffUser) -> None:
    """Also the owner who did it: it may have been somebody else on their account."""
    staff("krystian@example.test", role=Role.OWNER)
    anna = staff()

    for enabled in (True, False, None):
        change_access(anna, Switch(SwitchKind.EXPORT), enabled=enabled, actor=owner, clock=CLOCK)
    change_access(anna, Switch(SwitchKind.LINE, "ALARMS"), enabled=True, actor=owner, clock=CLOCK)
    reset_second_factor(anna, actor=owner, clock=CLOCK)
    disable_account(anna, actor=owner, clock=CLOCK)
    deliver_due(CLOCK)

    texts = [
        "Włączono eksport danych: Anna Testowa. Kto: Jan Szefowski.",
        "Wyłączono eksport danych: Anna Testowa. Kto: Jan Szefowski.",
        "Przywrócono z roli eksport danych: Anna Testowa. Kto: Jan Szefowski.",
        "Włączono linię ALARMS: Anna Testowa. Kto: Jan Szefowski.",
        "Wyzerowano drugi składnik logowania: Anna Testowa. Kto: Jan Szefowski.",
        "Wyłączono konto: Anna Testowa. Kto: Jan Szefowski.",
    ]
    assert told() == {"szef@example.test": texts, "krystian@example.test": texts}


def test_owner_disabled_by_a_thief_finds_every_warning_after_coming_back(
    owner: StaffUser,
) -> None:
    """The queue may be slower than the thief, so the moment of delivery must not decide."""
    other = staff("krystian@example.test", role=Role.OWNER)

    change_access(staff(), Switch(SwitchKind.EXPORT), enabled=True, actor=owner, clock=CLOCK)
    disable_account(other, actor=owner, clock=CLOCK)
    deliver_due(CLOCK)

    assert len(told()["krystian@example.test"]) == 2


def test_owners_learn_who_got_or_lost_a_module(
    owner: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    register_examples(monkeypatch)
    ctx, anna = Context.for_person(owner, clock=CLOCK), staff()

    switch_module(ctx, module="customers", enabled=False)
    switch_module(ctx, module="customers", enabled=True, person_id=anna.pk)
    switch_module(ctx, module="customers", enabled=None, person_id=anna.pk)
    # The module has left the code before the queue got to its events.
    monkeypatch.setattr(modules, "_modules", {})
    deliver_due(CLOCK)

    assert told() == {
        "szef@example.test": [
            "Wyłączono moduł „customers” dla firmy. Kto: Jan Szefowski.",
            "Włączono moduł „customers”: Anna Testowa. Kto: Jan Szefowski.",
            "Usunięto przełącznik modułu „customers”: Anna Testowa. Kto: Jan Szefowski.",
        ]
    }


@pytest.mark.parametrize(
    ("actor", "who"),
    [
        (Actor.automated("accounts.nightly"), "automat accounts.nightly"),
        (Actor.agent(new_id(), on_behalf_of=new_id()), "AI w imieniu: nieznana osoba"),
    ],
)
def test_warning_never_shows_a_machine_as_an_unknown_person(
    owner: StaffUser, actor: Actor, who: str
) -> None:
    record_event(
        SecurityEventType.ACCOUNT_DISABLED,
        actor=actor,
        correlation_id=new_id(),
        occurred_at=NOW,
        subject=ObjectRef("staff_user", staff().pk),
    )
    deliver_due(CLOCK)

    assert told() == {owner.email: [f"Wyłączono konto: Anna Testowa. Kto: {who}."]}


def test_person_learns_about_a_new_way_into_their_account(owner: StaffUser) -> None:
    """A thief who adds a key of their own would otherwise stay for good."""
    staff("krystian@example.test", role=Role.OWNER)
    anna = staff()

    set_password(anna, "Granatowa-Kawa-42", actor=anna, clock=CLOCK)
    set_password(owner, "Granatowa-Kawa-43", actor=owner, clock=CLOCK)
    deliver_due(CLOCK)

    own = "Zmieniono hasło: Jan Szefowski. Kto: Jan Szefowski."
    assert told() == {
        "anna@example.test": ["Zmieniono hasło: Anna Testowa. Kto: Anna Testowa."],
        "szef@example.test": [own],
        "krystian@example.test": [own],
    }


def test_every_kind_of_security_event_either_warns_or_is_quiet_on_purpose() -> None:
    warns = {*reactions.TOLD_TO_OWNERS, *reactions.TOLD_TO_THE_PERSON}

    assert warns.isdisjoint(reactions.QUIET)
    assert warns | reactions.QUIET == {event.value for event in SecurityEventType}
