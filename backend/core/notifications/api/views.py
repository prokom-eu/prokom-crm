from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.api.base import clock, data_of, documented, own_account
from core.notifications.api.serializers import InboxSerializer, ReadSerializer, UnreadSerializer
from core.notifications.application.inbox import inbox_of, mark_read
from core.permissions.api.permissions import LoggedIn


class NotificationsView(APIView):
    """Messages for the logged-in person and nobody else."""

    permission_classes = (LoggedIn,)

    @documented("notifications", InboxSerializer, problems=(401,))
    def get(self, request: Request) -> Response:
        inbox = inbox_of(own_account(request))
        return Response(InboxSerializer({"unread": inbox.unread, "items": inbox.newest}).data)


class ReadNotificationsView(APIView):
    permission_classes = (LoggedIn,)

    @documented("notifications_read", UnreadSerializer, body=ReadSerializer, problems=(400, 401))
    def post(self, request: Request) -> Response:
        ids = data_of(request, ReadSerializer)["ids"]
        unread = mark_read(own_account(request), ids, clock=clock)
        return Response(UnreadSerializer({"unread": unread}).data)
