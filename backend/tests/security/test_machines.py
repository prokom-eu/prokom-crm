"""Ways in for programs (docs/21 §2 step 0.7): a token opens one door, and only for a program."""

import logging
from datetime import timedelta
from typing import Any

import pytest
import time_machine
from django.test import override_settings
from django.urls import path, re_path
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from apps.bridge.api.machine_views import BatchesView, ComputerToken
from apps.bridge.models import Batch, BridgeClient, StagedRecord
from apps.bridge.tests.api import BATCHES, letter, send
from apps.bridge.tests.builders import TOKEN, computer
from core.api.checks import undeclared_public_views
from core.api.machines import MachineOnly, MachineToken
from core.auth.api.authentication import StaffSessionAuthentication
from core.auth.tests.browser import logged_in
from core.auth.tests.builders import NOW, staff
from core.dataclass.classes import DataClass
from core.dataclass.fields import class_of
from core.events.models import Event
from core.events.registry import event_types
from core.modules.tests.builders import turn
from core.permissions.api.permissions import LoggedIn, RequirePermission
from core.permissions.roles import Role
from tests.security.test_default_deny import resolver_of

pytestmark = pytest.mark.django_db
WRONG = "wrong-token-that-nobody-has-ever-issued"


def refusals() -> int:
    return Event.objects.filter(type="bridge.token_refused").count()


@pytest.mark.parametrize("header", ["", "Bearer", "Bearer ", "Basic abc", TOKEN])
def test_no_token_is_401(header: str) -> None:
    computer()

    response = send(letter(), header=header)

    assert response.status_code == 401
    assert response["WWW-Authenticate"] == "Bearer"
    assert not Batch.objects.exists()


def test_wrong_and_withdrawn_tokens_look_the_same_and_leave_a_trace(
    caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level(logging.DEBUG)
    office = computer()
    BridgeClient.objects.filter(pk=office.pk).update(token_withdrawn_at=NOW)

    withdrawn, wrong = send(letter()), send(letter(), token=WRONG)

    assert withdrawn.status_code == wrong.status_code == 401
    assert withdrawn.json() == wrong.json()
    assert withdrawn.json()["code"] == "invalid_token"
    assert refusals() == 2
    assert not Batch.objects.exists()
    printed = caplog.text + "".join(capsys.readouterr()) + str([*Event.objects.values()])
    assert TOKEN not in printed
    assert WRONG not in printed


def test_flood_of_wrong_tokens_leaves_one_trace_in_ten_minutes() -> None:
    with time_machine.travel(NOW, tick=False) as clock:
        for _attempt in range(5):
            send(letter(), token=WRONG)
        assert refusals() == 1
        clock.shift(timedelta(minutes=11))
        send(letter(), token=WRONG)

    assert refusals() == 2


@pytest.mark.parametrize("address", ["/api/v1/menu", "/api/v1/auth/me", "/api/v1/bridge/clients"])
def test_token_of_a_program_opens_nothing_for_people(address: str) -> None:
    computer()

    response = APIClient().get(address, headers={"Authorization": f"Bearer {TOKEN}"})

    assert response.status_code == 401


def test_owner_logged_in_cannot_deliver_without_a_token() -> None:
    browser, _ = logged_in(staff(role=Role.OWNER))

    response = browser.post(BATCHES, letter(), format="json")

    assert response.status_code == 401


def test_session_next_to_a_token_adds_no_rights() -> None:
    """The trace names the program and not the person whose cookie came with it."""
    computer()
    browser, _ = logged_in(staff(role=Role.OWNER))

    response = browser.post(
        BATCHES, letter(), format="json", headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 201
    event = Event.objects.get(type="bridge.batch_accepted")
    assert (event.actor_kind, event.actor_id) == ("automation", None)


def test_module_turned_off_does_not_exist_for_programs() -> None:
    computer()
    turn("bridge", on=False)

    assert send(letter()).status_code == 404
    assert not StagedRecord.objects.exists()


class OwnWayIn(MachineToken):
    def authenticate(self, request: Request) -> Any:  # noqa: ARG002 why: the port
        return None, None


class OwnHeader(MachineToken):
    def authenticate_header(self, request: Request) -> str:  # noqa: ARG002 why: the port
        return ""


class AnyoneView(APIView):
    required_permission = ""

    def get(self, _request: Request) -> Response:
        return Response()


urlpatterns = [
    path(
        "any",
        AnyoneView.as_view(
            permission_classes=[MachineOnly], authentication_classes=[ComputerToken]
        ),
    )
]


@override_settings(ROOT_URLCONF=__name__)
def test_door_is_closed_also_when_the_view_does_not_ask_who_came() -> None:
    computer()

    stranger = APIClient().get("/any")
    program = APIClient().get("/any", headers={"Authorization": f"Bearer {TOKEN}"})

    assert (stranger.status_code, program.status_code) == (401, 200)


@pytest.mark.parametrize(
    "options",
    [
        {"permission_classes": [LoggedIn]},
        {"permission_classes": [RequirePermission], "required_permission": "access.manage"},
        {"permission_classes": []},
        {"permission_classes": [MachineOnly, LoggedIn]},
        {"authentication_classes": []},
        {"authentication_classes": [StaffSessionAuthentication]},
        {"authentication_classes": [ComputerToken, StaffSessionAuthentication]},
        {"authentication_classes": [OwnWayIn]},
        {"authentication_classes": [OwnHeader]},
        {"get_permissions": list},
        {"initialize_request": lambda request: request},
    ],
)
def test_system_check_stops_an_address_for_programs_opened_another_way(
    options: dict[str, Any],
) -> None:
    view = AnyoneView.as_view(
        **{
            "permission_classes": [MachineOnly],
            "authentication_classes": [ComputerToken],
            **options,
        }
    )
    route = "api/bridge/v1/batches"

    assert undeclared_public_views(resolver_of(path(route, view))) == [route]


def test_system_check_stops_an_address_for_programs_that_is_only_similar() -> None:
    """A regular expression answers also at addresses that nobody has listed."""
    route = "api/bridge/v1/batches"

    assert undeclared_public_views(resolver_of(re_path(route, BatchesView.as_view()))) == [route]


def test_ai_never_reads_raw_records_nor_who_tried_to_get_in() -> None:
    assert class_of(StagedRecord._meta.get_field("content")) == DataClass.NEVER_FOR_AI
    for name in ("bridge.token_issued", "bridge.token_withdrawn", "bridge.token_refused"):
        assert event_types.get(name).data_class == DataClass.NEVER_FOR_AI


def test_system_check_stops_a_door_for_programs_outside_the_list() -> None:
    assert undeclared_public_views(resolver_of(path("x", BatchesView.as_view()))) == ["x"]
