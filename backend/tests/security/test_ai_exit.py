"""Ways to get secret data out to an AI model past the classes of data (docs/05 §5)."""

from typing import Any

import pytest
from django.db import models

from core.actions.models import IdempotencyRecord
from core.auth.models import Passkey, RecoveryCode, StaffUser, TotpDevice
from core.dataclass.ai import NeverForAiError, fields_for_ai
from core.dataclass.classes import DataClass
from core.dataclass.fields import AlreadyClassifiedError, never_for_ai, public
from core.events.models import Event, EventDelivery
from core.modules.models import ModuleSwitch
from core.notifications.models import Notification
from core.permissions.models import AccessSwitch

EVERYTHING_ALLOWED = {DataClass.PUBLIC, DataClass.INTERNAL, DataClass.CONFIDENTIAL}


def test_account_shows_only_who_the_person_is() -> None:
    assert fields_for_ai(StaffUser(), allowed=EVERYTHING_ALLOWED).keys() == {
        "id",
        "email",
        "full_name",
    }


@pytest.mark.parametrize(
    "record",
    [
        AccessSwitch(),
        ModuleSwitch(),
        Notification(),
        TotpDevice(),
        RecoveryCode(),
        Passkey(),
        EventDelivery(),
        IdempotencyRecord(),
    ],
    ids=lambda record: type(record).__name__,
)
def test_access_and_activity_of_people_stay_inside(record: models.Model) -> None:
    assert fields_for_ai(record, allowed=EVERYTHING_ALLOWED) == {}


@pytest.mark.parametrize("record_class", ["never_for_ai", "", None, "mistyped"])
def test_record_without_a_valid_class_does_not_leave(record_class: Any) -> None:
    event = Event(type="login.failed", data_class=record_class)

    assert fields_for_ai(event, allowed=EVERYTHING_ALLOWED) == {}


def test_content_of_an_event_does_not_leave_with_it() -> None:
    event = Event(data_class="internal", payload={"after": {"purchase_price": "90.00"}})

    assert "payload" not in fields_for_ai(event, allowed=EVERYTHING_ALLOWED)


@pytest.mark.parametrize("forbidden", [DataClass.NEVER_FOR_AI, None, "secret"])
def test_list_of_allowed_classes_cannot_be_stretched(forbidden: Any) -> None:
    with pytest.raises(NeverForAiError):
        fields_for_ai(StaffUser(), allowed={*EVERYTHING_ALLOWED, forbidden})


def test_secret_field_cannot_be_declared_public_by_a_second_mark() -> None:
    with pytest.raises(AlreadyClassifiedError):
        public(never_for_ai(models.CharField(max_length=20)))
