"""Logging in, step by step. These endpoints are public, so each one checks the step by itself."""

from typing import Any

from django.contrib.auth import logout
from django.middleware.csrf import get_token
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.api.base import (
    clock,
    data_of,
    documented,
    known_person,
    person_in_session,
    session_answer,
    session_owner,
)
from core.auth.api.client_address import client_address
from core.auth.api.serializers import (
    CodeSerializer,
    EmptySerializer,
    EnrollmentSerializer,
    LoginSerializer,
    PasskeyAnswerSerializer,
    PasskeyOptionsSerializer,
    RecoveryCodesSerializer,
    SessionSerializer,
)
from core.auth.api.sessions import (
    confirm_identity,
    keep_challenge,
    remember_password_given,
    start_session,
    take_challenge,
)
from core.auth.application.login import (
    SecondFactor,
    check_passkey,
    check_password,
    check_second_factor,
)
from core.auth.application.passkeys import begin_check
from core.auth.application.totp import begin_enrollment, confirm_enrollment
from core.auth.models import StaffUser

CHECKING = "checking"


def let_in(request: Request, user: StaffUser) -> Response:
    """The second factor is right: finishes logging in, or confirms who is at the computer."""
    if request.user:
        confirm_identity(request._request)
    else:
        start_session(request._request, user)
    return session_answer(user, logged_in=True)


class SessionView(APIView):
    @documented("auth_session", SessionSerializer)
    def get(self, request: Request) -> Response:
        """At which step the person is. Sets the CSRF cookie that the next requests need."""
        get_token(request._request)
        return session_answer(person_in_session(request), logged_in=bool(request.user))


class LoginView(APIView):
    @documented("auth_login", SessionSerializer, body=LoginSerializer, problems=(400, 429))
    def post(self, request: Request) -> Response:
        data = data_of(request, LoginSerializer)
        user = check_password(
            data["email"],
            data["password"],
            address=client_address(request._request),
            session_of=session_owner(request),
            clock=clock,
        )
        remember_password_given(request._request, user)
        return session_answer(user, logged_in=False)


class LogoutView(APIView):
    @documented("auth_logout", None, body=EmptySerializer, problems=(400,), status=204)
    def post(self, request: Request) -> Response:
        """Ends the session at any step, also right after the password."""
        data_of(request)
        logout(request._request)
        return Response(status=204)


class TotpView(APIView):
    @documented(
        "auth_second_factor_totp", SessionSerializer, body=CodeSerializer, problems=(400, 401, 429)
    )
    def post(self, request: Request) -> Response:
        user = known_person(request)
        code = data_of(request, CodeSerializer)["code"]
        check_second_factor(
            user, SecondFactor.TOTP, code, session_of=session_owner(request), clock=clock
        )
        return let_in(request, user)


class RecoveryCodeView(APIView):
    @documented(
        "auth_second_factor_recovery_code",
        SessionSerializer,
        body=CodeSerializer,
        problems=(400, 401, 429),
    )
    def post(self, request: Request) -> Response:
        user = known_person(request)
        code = data_of(request, CodeSerializer)["code"]
        check_second_factor(
            user, SecondFactor.RECOVERY_CODE, code, session_of=session_owner(request), clock=clock
        )
        return let_in(request, user)


class PasskeyOptionsView(APIView):
    @documented(
        "auth_second_factor_passkey_options",
        PasskeyOptionsSerializer,
        body=EmptySerializer,
        problems=(400, 401),
    )
    def post(self, request: Request) -> Response:
        user = known_person(request)
        data_of(request)
        options, challenge = begin_check(user)
        keep_challenge(request._request, CHECKING, challenge)
        return Response(options)


class PasskeyView(APIView):
    @documented(
        "auth_second_factor_passkey",
        SessionSerializer,
        body=PasskeyAnswerSerializer,
        problems=(400, 401, 429),
    )
    def post(self, request: Request) -> Response:
        user = known_person(request)
        answer: dict[str, Any] = data_of(request, PasskeyAnswerSerializer)["credential"]
        challenge = take_challenge(request._request, CHECKING)
        check_passkey(user, challenge, answer, session_of=session_owner(request), clock=clock)
        return let_in(request, user)


class EnrollmentView(APIView):
    @documented(
        "auth_enrollment_totp",
        EnrollmentSerializer,
        body=EmptySerializer,
        problems=(400, 401, 409),
    )
    def post(self, request: Request) -> Response:
        """The secret for the authenticator application, shown as a QR code."""
        user = known_person(request)
        data_of(request)
        return Response(EnrollmentSerializer(begin_enrollment(user)).data)


class ConfirmEnrollmentView(APIView):
    @documented(
        "auth_enrollment_totp_confirm",
        RecoveryCodesSerializer,
        body=CodeSerializer,
        problems=(400, 401, 409),
    )
    def post(self, request: Request) -> Response:
        """Finishes the first login. The recovery codes are shown only here."""
        user = known_person(request)
        code = data_of(request, CodeSerializer)["code"]
        codes = confirm_enrollment(user, code, clock=clock)
        let_in(request, user)
        return Response(RecoveryCodesSerializer({"codes": codes}).data)
