"""Fundament 3 (docs/05 §10): without the right there is no answer, also for a known identifier.

The core has no records of customers yet, so an example app is played by views written here.
"""

from uuid import UUID

import pytest
from django.db.models import QuerySet
from django.test import override_settings
from django.urls import include, path
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.models import RecoveryCode, StaffUser
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import staff
from core.domain.ids import new_id
from core.permissions.api.permissions import RequirePermission
from core.permissions.application.records import get_visible, record_rules, visible
from core.permissions.registry import Permission, registry
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


class RecordsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = "example.view"

    def get(self, request: Request, pk: UUID | None = None) -> Response:
        assert isinstance(request.user, StaffUser)
        records = RecoveryCode.objects.all()
        if pk:
            return Response(str(get_visible(request.user, records, pk).pk))
        return Response([str(record.pk) for record in visible(request.user, records)])


urlpatterns = [
    path("", include("config.urls")),
    path("records", RecordsView.as_view()),
    path("records/<uuid:pk>", RecordsView.as_view()),
]


def own(user: StaffUser, records: QuerySet[RecoveryCode]) -> QuerySet[RecoveryCode]:
    return records.filter(user=user)


@pytest.fixture(autouse=True)
def example_app(monkeypatch: pytest.MonkeyPatch) -> object:
    monkeypatch.setattr(registry, "_permissions", dict(registry._permissions))
    monkeypatch.setattr(record_rules, "_rules", {RecoveryCode: own})
    registry.register(Permission("example.view", "Przykład", {Role.SALES}))
    with override_settings(ROOT_URLCONF=__name__):
        yield


@pytest.fixture
def foreign() -> RecoveryCode:
    return RecoveryCode.objects.create(user=staff("piotr@example.test"), code_hash="x")


def browser_of(role: Role) -> Browser:
    return logged_in(staff(role=role))[0]


def test_role_without_the_right_gets_nothing(foreign: RecoveryCode) -> None:
    browser = browser_of(Role.SHOP)

    for address in ("/records", f"/records/{foreign.pk}"):
        response = browser.get(address)
        assert (response.status_code, response.json()["code"]) == (403, "permission_denied")


def test_foreign_and_missing_record_are_refused_in_the_same_words(foreign: RecoveryCode) -> None:
    browser = browser_of(Role.SALES)

    answers = [browser.get(f"/records/{pk}") for pk in (foreign.pk, new_id())]

    assert [answer.status_code for answer in answers] == [403, 403]
    assert answers[0].content == answers[1].content


def test_list_leaves_out_foreign_records(foreign: RecoveryCode) -> None:
    listed = browser_of(Role.SALES).get("/records").json()

    assert len(listed) == 10
    assert str(foreign.pk) not in listed


def test_nobody_logged_in_gets_401(foreign: RecoveryCode) -> None:
    assert Browser().get(f"/records/{foreign.pk}").status_code == 401
