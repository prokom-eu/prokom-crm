import pytest
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.permissions.api.permissions import LoggedIn, RequirePermission
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


class SendOfferView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = "offers.send"

    def get(self, _request: Request) -> Response:
        return Response({"sent": True})


class ForgottenNameView(SendOfferView):
    required_permission = property()  # type: ignore[assignment]  # why: reading it raises


class OwnProfileView(SendOfferView):
    permission_classes = (LoggedIn,)


def status(view: type[APIView], user: StaffUser | None) -> int:
    request = APIRequestFactory().get("/")
    force_authenticate(request, user)
    return view.as_view()(request).status_code


@pytest.mark.parametrize(("role", "expected"), [(Role.SALES, 200), (Role.SHOP, 403)])
def test_view_answers_only_with_its_permission(role: Role, expected: int) -> None:
    assert status(SendOfferView, staff(role=role)) == expected


@pytest.mark.parametrize("view", [SendOfferView, OwnProfileView])
def test_nobody_logged_in_is_refused(view: type[APIView]) -> None:
    assert status(view, None) == 403


@pytest.mark.parametrize("view", [SendOfferView, OwnProfileView])
def test_disabled_account_is_refused(view: type[APIView]) -> None:
    assert status(view, staff(is_active=False)) == 403


def test_view_that_forgot_to_name_the_permission_does_not_answer() -> None:
    with pytest.raises(AttributeError):
        status(ForgottenNameView, staff(role=Role.OWNER))
