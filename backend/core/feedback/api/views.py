from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.actions.api.context import context_of
from core.auth.api.base import data_of, documented
from core.feedback.api.serializers import NewFeedbackSerializer, SentFeedbackSerializer
from core.feedback.application.commands import send_feedback
from core.feedback.permissions import FEEDBACK_SEND
from core.permissions.api.permissions import RequirePermission


class FeedbackView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = FEEDBACK_SEND

    @documented(
        "feedback_send",
        SentFeedbackSerializer,
        body=NewFeedbackSerializer,
        problems=(400, 401, 409, 429),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        data = data_of(request, NewFeedbackSerializer)
        sent = send_feedback(context_of(request), screen=data["screen"], text=data["text"])
        return Response(SentFeedbackSerializer({"id": sent}).data, status=201)
