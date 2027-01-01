"""An offer with the owner of the company, and who stands in for them."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.offers.api.answers import CHANGED, saved, today, with_mail
from apps.offers.api.incoming import (
    AnswerDueSerializer,
    NewDeputySerializer,
    OfferChangeSerializer,
    OfferSendingSerializer,
    ReturnedSerializer,
    SeenUnapprovedSerializer,
    SentUnapprovedSerializer,
)
from apps.offers.api.outgoing import (
    DeputyDecisionSerializer,
    DeputySerializer,
    SentWithoutOwnerSerializer,
)
from apps.offers.application.commands import (
    approve_and_send,
    approve_offer,
    ask_approval,
    end_deputy,
    note_opening,
    note_unapproved_seen,
    return_offer,
    send_unapproved,
    set_answer_due,
    set_deputy,
    withdraw_approval,
)
from apps.offers.application.queries import decided_by_deputies, deputies, sent_without_owner
from apps.offers.permissions import OFFERS_APPROVE, OFFERS_EDIT, OFFERS_SEND_UNAPPROVED
from core.actions.api.context import context_of
from core.auth.api.base import data_of, documented, own_account
from core.auth.api.sessions import require_confirmation
from core.permissions.api.permissions import RequirePermission

_PROBLEMS = (400, 401, 404)


class ApprovalAskingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented(
        "offer_ask_approval", CHANGED, body=OfferChangeSerializer, problems=_PROBLEMS, with_key=True
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, OfferChangeSerializer), context_of(request)
        return saved(self, request, pk, lambda: ask_approval(ctx, offer_id=pk, **given))


class ApprovalWithdrawingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_withdraw_approval", CHANGED, body=OfferChangeSerializer, problems=_PROBLEMS)
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, OfferChangeSerializer), context_of(request)
        return saved(self, request, pk, lambda: withdraw_approval(ctx, offer_id=pk, **given))


class ApprovingView(APIView):
    """A deputy too, so the right to approve is checked by the action and not here."""

    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_approve", CHANGED, body=OfferChangeSerializer, problems=(*_PROBLEMS, 403))
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, OfferChangeSerializer), context_of(request)
        return saved(self, request, pk, lambda: approve_offer(ctx, offer_id=pk, **given))


class ApprovingAndSendingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented(
        "offer_approve_and_send",
        CHANGED,
        body=OfferSendingSerializer,
        problems=(*_PROBLEMS, 403),
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, OfferSendingSerializer), context_of(request)
        return saved(
            self, request, pk, lambda: approve_and_send(ctx, offer_id=pk, **with_mail(given))
        )


class ReturningView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_return", CHANGED, body=ReturnedSerializer, problems=(*_PROBLEMS, 403))
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, ReturnedSerializer), context_of(request)
        return saved(self, request, pk, lambda: return_offer(ctx, offer_id=pk, **given))


class UnapprovedSendingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_SEND_UNAPPROVED

    @documented(
        "offer_send_unapproved",
        CHANGED,
        body=SentUnapprovedSerializer,
        problems=_PROBLEMS,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, SentUnapprovedSerializer), context_of(request)
        return saved(
            self, request, pk, lambda: send_unapproved(ctx, offer_id=pk, **with_mail(given))
        )


class ApprovalOpeningView(APIView):
    """The screen calls it once, when somebody who may decide opens a waiting offer."""

    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_note_opening", CHANGED, problems=(401, 403, 404))
    def post(self, request: Request, pk: UUID) -> Response:
        ctx = context_of(request)
        return saved(self, request, pk, lambda: note_opening(ctx, offer_id=pk))


class AnswerDueView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_set_answer_due", CHANGED, body=AnswerDueSerializer, problems=_PROBLEMS)
    def put(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, AnswerDueSerializer), context_of(request)
        return saved(self, request, pk, lambda: set_answer_due(ctx, offer_id=pk, **given))


class SentWithoutOwnerView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_APPROVE

    @documented("offer_sent_without_owner", SentWithoutOwnerSerializer(many=True), problems=(401,))
    def get(self, request: Request) -> Response:
        """The newest hundred that nobody has marked as seen."""
        found = sent_without_owner(own_account(request))
        return Response(SentWithoutOwnerSerializer(found, many=True).data)


class UnapprovedSeenView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_APPROVE

    @documented(
        "offer_note_unapproved_seen", CHANGED, body=SeenUnapprovedSerializer, problems=_PROBLEMS
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, SeenUnapprovedSerializer), context_of(request)
        return saved(self, request, pk, lambda: note_unapproved_seen(ctx, offer_id=pk, **given))


class DeputiesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_APPROVE

    @documented("offer_deputies", DeputySerializer(many=True), problems=(401,))
    def get(self, request: Request) -> Response:
        return self._now(request)

    @documented(
        "offer_set_deputy",
        DeputySerializer(many=True),
        body=NewDeputySerializer,
        problems=(400, 401, 403, 409),
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        # why: a stolen session must not be enough to give away the right to approve.
        require_confirmation(request._request)
        set_deputy(context_of(request), **data_of(request, NewDeputySerializer))
        return self._now(request)

    def _now(self, request: Request) -> Response:
        found = deputies(own_account(request), day=today())
        return Response(DeputySerializer(found, many=True).data)


class DeputyEndingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_APPROVE

    @documented("offer_end_deputy", None, problems=(401, 403, 409), status=204)
    def post(self, request: Request, pk: UUID) -> Response:
        # No confirmation: it only takes a right away, and that has to be quick.
        end_deputy(context_of(request), deputy_id=pk)
        return Response(status=204)


class DeputyDecisionsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_APPROVE

    @documented("offer_deputy_decisions", DeputyDecisionSerializer(many=True), problems=(401,))
    def get(self, request: Request) -> Response:
        """The newest hundred."""
        found = decided_by_deputies(own_account(request))
        return Response(DeputyDecisionSerializer(found, many=True).data)
