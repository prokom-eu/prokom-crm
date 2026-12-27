"""The person's own account. Sensitive actions need the second factor given a moment ago."""

from uuid import UUID

from django.contrib.auth import logout
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.api.base import clock, data_of, documented, own_account
from core.auth.api.client_address import client_address
from core.auth.api.serializers import (
    ChangePasswordSerializer,
    EmptySerializer,
    MeSerializer,
    NewPasskeySerializer,
    PasskeyOptionsSerializer,
    PasskeySerializer,
    RecoveryCodesSerializer,
)
from core.auth.api.sessions import keep_challenge, require_confirmation, take_challenge
from core.auth.application.accounts import reset_second_factor
from core.auth.application.login import check_password
from core.auth.application.passkeys import add_passkey, begin_adding, remove_passkey
from core.auth.application.passwords import set_password
from core.auth.application.recovery_codes import replace_recovery_codes
from core.auth.models import Passkey
from core.permissions.api.permissions import LoggedIn
from core.permissions.application.access import lines_switched_on, permissions_of

ADDING = "adding"


class OwnAccountView(APIView):
    permission_classes = (LoggedIn,)


class MeView(OwnAccountView):
    @documented("auth_me", MeSerializer, problems=(401,))
    def get(self, request: Request) -> Response:
        user = own_account(request)
        me = {
            "id": user.pk,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "permissions": sorted(permissions_of(user)),
            "lines": sorted(lines_switched_on(user)),
        }
        return Response(MeSerializer(me).data)


class LogoutView(OwnAccountView):
    @documented("auth_logout", None, body=EmptySerializer, problems=(400, 401), status=204)
    def post(self, request: Request) -> Response:
        data_of(request)
        logout(request._request)
        return Response(status=204)


class PasswordView(OwnAccountView):
    @documented(
        "auth_password",
        None,
        body=ChangePasswordSerializer,
        problems=(400, 401, 403, 429, 503),
        status=204,
    )
    def post(self, request: Request) -> Response:
        """Ends every session of this person, this one too."""
        user = own_account(request)
        data = data_of(request, ChangePasswordSerializer)
        require_confirmation(request._request)
        address = client_address(request._request)
        check_password(user.email, data["current_password"], address=address, clock=clock)
        set_password(user, data["new_password"], actor=user, clock=clock)
        logout(request._request)
        return Response(status=204)


class RecoveryCodesView(OwnAccountView):
    @documented(
        "auth_recovery_codes",
        RecoveryCodesSerializer,
        body=EmptySerializer,
        problems=(400, 401, 403),
    )
    def post(self, request: Request) -> Response:
        """New codes cancel the old ones."""
        user = own_account(request)
        data_of(request)
        require_confirmation(request._request)
        codes = replace_recovery_codes(user, clock=clock)
        return Response(RecoveryCodesSerializer({"codes": codes}).data)


class ResetSecondFactorView(OwnAccountView):
    @documented(
        "auth_second_factor_reset",
        None,
        body=EmptySerializer,
        problems=(400, 401, 403),
        status=204,
    )
    def post(self, request: Request) -> Response:
        """For a replaced phone: the next login enrolls a new one."""
        user = own_account(request)
        data_of(request)
        require_confirmation(request._request)
        reset_second_factor(user, actor=user, clock=clock)
        logout(request._request)
        return Response(status=204)


class PasskeysView(OwnAccountView):
    @documented("auth_passkeys", PasskeySerializer(many=True), problems=(401,))
    def get(self, request: Request) -> Response:
        passkeys = Passkey.objects.filter(user=own_account(request)).order_by("created_at")
        return Response(PasskeySerializer(passkeys, many=True).data)

    @documented(
        "auth_passkeys_add",
        PasskeySerializer,
        body=NewPasskeySerializer,
        problems=(400, 401, 403),
        status=201,
    )
    def post(self, request: Request) -> Response:
        user = own_account(request)
        data = data_of(request, NewPasskeySerializer)
        require_confirmation(request._request)
        challenge = take_challenge(request._request, ADDING)
        passkey = add_passkey(user, data["name"], challenge, data["credential"], clock=clock)
        return Response(PasskeySerializer(passkey).data, status=201)


class NewPasskeyOptionsView(OwnAccountView):
    @documented(
        "auth_passkeys_options",
        PasskeyOptionsSerializer,
        body=EmptySerializer,
        problems=(400, 401, 403),
    )
    def post(self, request: Request) -> Response:
        user = own_account(request)
        data_of(request)
        require_confirmation(request._request)
        options, challenge = begin_adding(user)
        keep_challenge(request._request, ADDING, challenge)
        return Response(options)


class PasskeyDetailView(OwnAccountView):
    @documented("auth_passkeys_remove", None, problems=(401, 403), status=204)
    def delete(self, request: Request, pk: UUID) -> Response:
        user = own_account(request)
        require_confirmation(request._request)
        remove_passkey(user, pk, clock=clock)
        return Response(status=204)
