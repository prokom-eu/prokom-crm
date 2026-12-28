from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.api.base import documented, own_account
from core.modules.api.serializers import MenuSerializer
from core.modules.application.menu import menu_of
from core.permissions.api.permissions import LoggedIn


class MenuView(APIView):
    """Everything the person can open. The panel shows nothing that is missing here."""

    permission_classes = (LoggedIn,)

    @documented("menu", MenuSerializer, problems=(401,))
    def get(self, request: Request) -> Response:
        areas = [
            {
                "code": found.area.name.lower(),
                "name": found.area.value,
                "items": [
                    {"module": module, "label": item.label, "path": item.path}
                    for module, item in found.items
                ],
            }
            for found in menu_of(own_account(request))
        ]
        return Response(MenuSerializer({"areas": areas}).data)
