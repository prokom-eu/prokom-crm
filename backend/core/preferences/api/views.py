from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.api.base import data_of, documented, own_account
from core.permissions.api.permissions import LoggedIn
from core.preferences.api.serializers import PreferencesChangeSerializer, PreferencesSerializer
from core.preferences.application.preferences import change_preferences, preferences_of


class PreferencesView(APIView):
    """The look chosen by the logged-in person. The address names nobody else."""

    permission_classes = (LoggedIn,)

    @documented("preferences", PreferencesSerializer, problems=(401,))
    def get(self, request: Request) -> Response:
        return Response(PreferencesSerializer(preferences_of(own_account(request))).data)

    @documented(
        "preferences_change",
        PreferencesSerializer,
        body=PreferencesChangeSerializer,
        problems=(400, 401),
    )
    def put(self, request: Request) -> Response:
        changes = data_of(request, PreferencesChangeSerializer)
        return Response(
            PreferencesSerializer(change_preferences(own_account(request), changes)).data
        )
