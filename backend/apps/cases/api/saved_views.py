"""Filters that a person keeps under a name. The addresses name nobody else."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cases.api.incoming import NewSavedViewSerializer
from apps.cases.api.outgoing import SavedViewsSerializer
from apps.cases.application.saved_views import ViewData, remove_view, save_view, saved_views
from apps.cases.permissions import CASES_VIEW
from core.auth.api.base import data_of, documented, own_account
from core.permissions.api.permissions import RequirePermission


class SavedViewsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_VIEW

    @documented("case_views", SavedViewsSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        views = saved_views(own_account(request))
        return Response(SavedViewsSerializer({"views": views}).data)

    @documented(
        "case_view_save",
        None,
        body=NewSavedViewSerializer,
        problems=(400, 401, 403, 404, 409),
        status=204,
    )
    def put(self, request: Request) -> Response:
        """The same name replaces the view."""
        given = data_of(request, NewSavedViewSerializer)
        save_view(own_account(request), given.pop("name"), ViewData(**given))
        return Response(status=204)


class SavedViewView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CASES_VIEW

    @documented("case_view_remove", None, problems=(401, 403, 404), status=204)
    def delete(self, request: Request, pk: UUID) -> Response:
        remove_view(own_account(request), pk)
        return Response(status=204)
