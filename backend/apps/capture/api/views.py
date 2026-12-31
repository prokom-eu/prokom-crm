"""Drafts: saved in a few seconds, finished, handed over or rejected later."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.capture.api.finishing import FinishedDraftSerializer, into_of
from apps.capture.api.serializers import (
    ChangedDraftSerializer,
    DraftHoldersSerializer,
    DraftPageSerializer,
    DraftSerializer,
    HolderSerializer,
    NewDraftSerializer,
    RejectionSerializer,
    ReminderHourSerializer,
)
from apps.capture.application.commands import (
    change_draft,
    finish_draft,
    hand_over,
    reject_draft,
    save_draft,
)
from apps.capture.application.dto import DraftData
from apps.capture.application.queries import (
    draft_card,
    drafts_to_finish,
    forgotten_drafts,
    possible_holders,
)
from apps.capture.application.reminders import change_reminder_hour, reminder_hour_of
from apps.capture.permissions import CAPTURE_OVERSEE, CAPTURE_USE
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import clock, data_of, documented, own_account
from core.permissions.api.permissions import RequirePermission

_PROBLEMS = (400, 401, 404, 409)


class DraftsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_USE

    @documented("drafts", DraftPageSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        return Response(DraftPageSerializer(drafts_to_finish(own_account(request))).data)

    @documented(
        "draft_save",
        AddedSerializer,
        body=NewDraftSerializer,
        problems=_PROBLEMS,
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        """The key is the identifier of the draft on the device."""
        given = data_of(request, NewDraftSerializer)
        author_id = given.pop("author_id", None)
        saved = save_draft(context_of(request), draft=DraftData(**given), author_id=author_id)
        return Response(AddedSerializer({"id": saved}).data, status=201)


class DraftView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_USE

    @documented("draft", DraftSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        return Response(DraftSerializer(draft_card(own_account(request), pk)).data)

    @documented("draft_change", None, body=ChangedDraftSerializer, problems=_PROBLEMS, status=204)
    def put(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, ChangedDraftSerializer)
        draft = DraftData(**given["draft"])
        change_draft(context_of(request), draft_id=pk, version=given["version"], draft=draft)
        return Response(status=204)


class DraftHolderView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_USE

    @documented("draft_hand_over", None, body=HolderSerializer, problems=_PROBLEMS, status=204)
    def put(self, request: Request, pk: UUID) -> Response:
        hand_over(context_of(request), draft_id=pk, **data_of(request, HolderSerializer))
        return Response(status=204)


class DraftRejectionView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_USE

    @documented("draft_reject", None, body=RejectionSerializer, problems=_PROBLEMS, status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        reject_draft(context_of(request), draft_id=pk, **data_of(request, RejectionSerializer))
        return Response(status=204)


class DraftFinishView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_USE

    @documented(
        "draft_finish",
        AddedSerializer,
        body=FinishedDraftSerializer,
        problems=_PROBLEMS,
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        """Gives the identifier of what the draft has become."""
        given = data_of(request, FinishedDraftSerializer)
        made = finish_draft(
            context_of(request), draft_id=pk, version=given["version"], into=into_of(given)
        )
        return Response(AddedSerializer({"id": made}).data, status=201)


class DraftHoldersView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_USE

    @documented("draft_possible_holders", DraftHoldersSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        holders = possible_holders(own_account(request))
        return Response(DraftHoldersSerializer({"holders": holders}).data)


class ForgottenDraftsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_OVERSEE

    @documented("drafts_forgotten", DraftPageSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        forgotten = forgotten_drafts(own_account(request), now=clock.now())
        return Response(DraftPageSerializer(forgotten).data)


class ReminderHourView(APIView):
    """Of the logged-in person; the address takes no identifier of anybody."""

    permission_classes = (RequirePermission,)
    required_permission = CAPTURE_USE

    @documented("draft_reminder_hour", ReminderHourSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        at = reminder_hour_of(own_account(request))
        return Response(ReminderHourSerializer({"at": at}).data)

    @documented(
        "draft_reminder_hour_change",
        None,
        body=ReminderHourSerializer,
        problems=(400, 401, 403, 404),
        status=204,
    )
    def put(self, request: Request) -> Response:
        change_reminder_hour(own_account(request), **data_of(request, ReminderHourSerializer))
        return Response(status=204)
