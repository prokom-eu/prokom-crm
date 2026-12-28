"""Small helpers shared by the views of this module."""

from collections.abc import Callable
from typing import Any

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import NotAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from core.api.serializers import ProblemSerializer, StrictSerializer
from core.auth.api.serializers import EmptySerializer, SessionSerializer
from core.auth.api.sessions import person_after_password
from core.auth.application.login import second_factors_of
from core.auth.models import StaffUser
from core.calendar.clock import SystemClock

clock = SystemClock()


def documented[View: Callable[..., Any]](  # noqa: PLR0913 why: a declaration, every part named
    operation_id: str,
    answer: Any,
    *,
    body: type[StrictSerializer] | None = None,
    problems: tuple[int, ...] = (),
    status: int = 200,
    with_key: bool = False,
) -> Callable[[View], View]:
    """Description of an endpoint for `shared/openapi.yaml`."""
    # why: every request that writes may be refused for a missing CSRF token.
    codes = sorted({*problems, 403} if body else problems)
    refusals = {(code, "application/problem+json"): ProblemSerializer for code in codes}
    answers = answer if isinstance(answer, dict) else {status: answer}
    key = OpenApiParameter(
        "Idempotency-Key", str, OpenApiParameter.HEADER, required=True, description="Jeden klik."
    )
    return extend_schema(
        operation_id=operation_id,
        request=body,
        responses={**answers, **refusals},
        parameters=[key] if with_key else None,
    )


def data_of(request: Request, serializer: type[StrictSerializer] = EmptySerializer) -> Any:
    checked = serializer(data=request.data)
    checked.is_valid(raise_exception=True)
    return checked.validated_data


def own_account(request: Request) -> StaffUser:
    """The logged-in person; the permission of the view has already checked that there is one."""
    if not isinstance(request.user, StaffUser):
        raise NotAuthenticated
    return request.user


def person_in_session(request: Request) -> StaffUser | None:
    """Logged in, or at least after the first step of logging in."""
    if isinstance(request.user, StaffUser):
        return request.user
    return person_after_password(request._request)


def session_owner(request: Request) -> StaffUser | None:
    """Whose session is open, if any: somebody who has gone through both steps."""
    return request.user if isinstance(request.user, StaffUser) else None


def known_person(request: Request) -> StaffUser:
    """Somebody who gave the password: during logging in or confirming who they are."""
    user = person_in_session(request)
    if user is None:
        raise NotAuthenticated
    return user


def session_answer(person: StaffUser | None, *, logged_in: bool) -> Response:
    if person is None:
        return Response(SessionSerializer({"state": "anonymous", "methods": []}).data)
    methods = second_factors_of(person)
    waiting_for = "second_factor" if methods else "enrollment"
    state = "logged_in" if logged_in else waiting_for
    return Response(SessionSerializer({"state": state, "methods": methods}).data)
