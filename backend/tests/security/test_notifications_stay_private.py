"""Nobody reads or marks messages of another person, and owners learn about changes of access."""

import pytest

from core.actions.application.context import Context
from core.auth.application.accounts import disable_account, reset_second_factor
from core.auth.models import StaffUser
from core.auth.tests.browser import logged_in
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import new_id
from core.events.application.deliveries import deliver_due
from core.modules.application.commands import switch_module
from core.modules.tests.builders import register_examples
from core.notifications.models import Notification
from core.permissions.application.switches import change_access
from core.permissions.roles import Role
from core.permissions.switches import Switch, SwitchKind

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner() -> StaffUser:
    return staff("szef@example.test", role=Role.OWNER)


def told() -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for one in Notification.objects.order_by("id"):
        seen.setdefault(one.recipient.email, []).append(one.text)
    return seen


def test_message_of_another_person_can_be_neither_read_nor_marked() -> None:
    piotr = staff("piotr@example.test")
    message = Notification.objects.create(
        recipient=piotr, text="tylko dla Piotra", event_id=new_id(), source="x.y", created_at=NOW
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


def test_every_owner_learns_about_changes_of_access_also_their_own(owner: StaffUser) -> None:
    """A thief on the account of one owner cannot stay unnoticed by the other."""
    staff("krystian@example.test", role=Role.OWNER)
    staff("dawny@example.test", role=Role.OWNER, is_active=False)
    anna = staff()

    change_access(anna, Switch(SwitchKind.EXPORT), enabled=True, actor=owner, clock=CLOCK)
    reset_second_factor(anna, actor=owner, clock=CLOCK)
    disable_account(anna, actor=owner, clock=CLOCK)
    deliver_due(CLOCK)

    texts = [
        "Zmieniono dostęp: Anna Testowa. Kto: Anna Testowa.",
        "Wyzerowano drugi składnik logowania: Anna Testowa. Kto: Anna Testowa.",
        "Wyłączono konto: Anna Testowa. Kto: Anna Testowa.",
    ]
    assert told() == {"szef@example.test": texts, "krystian@example.test": texts}


def test_owners_learn_who_got_or_lost_a_module(
    owner: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    register_examples(monkeypatch)
    ctx = Context.for_person(owner, clock=CLOCK)

    switch_module(ctx, module="customers", enabled=False)
    switch_module(ctx, module="customers", enabled=True, person_id=staff().pk)
    deliver_due(CLOCK)

    assert told() == {
        "szef@example.test": [
            "Zmieniono moduł „Klienci” dla firmy. Kto: Anna Testowa.",
            "Zmieniono moduł „Klienci” dla jednej osoby. Kto: Anna Testowa.",
        ]
    }
