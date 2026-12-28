from uuid import UUID

from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from rest_framework.parsers import MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.actions.api.context import context_of
from core.api.middleware import CONTENT_SECURITY_POLICY
from core.auth.api.base import data_of, documented, own_account
from core.domain.ids import ObjectRef
from core.files.api.serializers import AddedFileSerializer, NewFileSerializer
from core.files.application.adding import add_file
from core.files.application.reading import open_file
from core.files.permissions import FILES_USE
from core.permissions.api.permissions import RequirePermission


class FilesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = FILES_USE
    parser_classes = (MultiPartParser,)

    @documented(
        "files_add",
        AddedFileSerializer,
        body=NewFileSerializer,
        problems=(400, 401, 409, 413, 429),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        data = data_of(request, NewFileSerializer)
        added = add_file(
            context_of(request),
            owner=ObjectRef(data["owner_kind"], data["owner_id"]),
            name=data["file"].name,
            content=data["file"],
        )
        return Response(AddedFileSerializer({"id": added}).data, status=201)


class FileView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = FILES_USE

    @documented("files_get", {(200, "*/*"): OpenApiTypes.BINARY}, problems=(401, 403))
    def get(self, request: Request, pk: UUID) -> FileResponse:
        """Always as an attachment: the browser saves the file and never runs it as our page."""
        file, content = open_file(own_account(request), pk)
        response = FileResponse(
            content, as_attachment=True, filename=file.name, content_type=file.media_type
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Security-Policy"] = f"{CONTENT_SECURITY_POLICY}; sandbox"
        return response
