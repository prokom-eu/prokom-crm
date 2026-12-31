"""Two people over one offer: who leads, single lines and the talk of the team."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.offers.api.answers import CHANGED, LINE_CHANGED, saved
from apps.offers.api.incoming import (
    AddedLineSerializer,
    CommentsReadSerializer,
    CommentWrittenSerializer,
    HandedOverSerializer,
    LineWrittenSerializer,
    RemovedLineSerializer,
    SavedLineSerializer,
    line_of,
)
from apps.offers.api.outgoing import OfferCommentPageSerializer
from apps.offers.application.commands import (
    add_comment,
    add_line,
    hand_over,
    join_offer,
    remove_line,
    save_line,
    take_offer,
)
from apps.offers.application.queries import offer_comments
from apps.offers.permissions import OFFERS_EDIT, OFFERS_VIEW
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import data_of, documented, own_account
from core.permissions.api.permissions import RequirePermission
from core.permissions.application.access import require_permission

_PROBLEMS = (400, 401, 404)


class OfferLinesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented(
        "offer_line_add", CHANGED, body=AddedLineSerializer, problems=_PROBLEMS, with_key=True
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, AddedLineSerializer), context_of(request)
        line, variant_id = line_of(given["line"]), given["variant_id"]

        def change() -> None:
            add_line(ctx, offer_id=pk, variant_id=variant_id, line=line)

        return saved(self, request, pk, change)

    @documented("offer_line_save", LINE_CHANGED, body=SavedLineSerializer, problems=_PROBLEMS)
    def put(self, request: Request, pk: UUID) -> Response:
        """One line; `line.id` says which. A conflict brings what is saved and what was sent."""
        given, ctx = data_of(request, SavedLineSerializer), context_of(request)
        line, seen = line_of(given["line"]), given["line_version"]
        answer = saved(
            self, request, pk, lambda: save_line(ctx, offer_id=pk, line_version=seen, line=line)
        )
        if answer.data.get("code") == "offer_line_changed":
            _add_current_line(answer, line.id)
            answer.data["written_line"] = LineWrittenSerializer(given["line"]).data
        return answer


class OfferLineRemovingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_line_remove", LINE_CHANGED, body=RemovedLineSerializer, problems=_PROBLEMS)
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, RemovedLineSerializer), context_of(request)
        answer = saved(self, request, pk, lambda: remove_line(ctx, offer_id=pk, **given))
        if answer.data.get("code") == "offer_line_changed":
            _add_current_line(answer, given["line_id"])
        return answer


def _add_current_line(answer: Response, line_id: UUID | None) -> None:
    # From the card, which has already left out the costs that this person may not see.
    variants = answer.data["current"]["content"]["variants"]
    lines = [line for variant in variants for line in variant["lines"]]
    answer.data["current_line"] = next((one for one in lines if one["id"] == str(line_id)), None)


class OfferTakingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_take", CHANGED, problems=(401, 403, 404))
    def post(self, request: Request, pk: UUID) -> Response:
        """Whoever comes second gets the offer with the name of the first one."""
        ctx = context_of(request)
        return saved(self, request, pk, lambda: take_offer(ctx, offer_id=pk))


class OfferJoiningView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_join", CHANGED, problems=(401, 403, 404))
    def post(self, request: Request, pk: UUID) -> Response:
        ctx = context_of(request)
        return saved(self, request, pk, lambda: join_offer(ctx, offer_id=pk))


class OfferHandingOverView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_hand_over", CHANGED, body=HandedOverSerializer, problems=_PROBLEMS)
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, HandedOverSerializer), context_of(request)
        return saved(self, request, pk, lambda: hand_over(ctx, offer_id=pk, **given))


class OfferCommentsView(APIView):
    """Never for the customer: these answers have serializers of their own."""

    permission_classes = (RequirePermission,)
    required_permission = OFFERS_VIEW

    @documented("offer_comments", OfferCommentPageSerializer, problems=(400, 401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        """The newest first; `?before=` brings older ones."""
        asked = CommentsReadSerializer(data=request.query_params.dict())
        asked.is_valid(raise_exception=True)
        page = offer_comments(own_account(request), pk, **asked.validated_data)
        return Response(OfferCommentPageSerializer(page).data)

    @documented(
        "offer_comment_add",
        AddedSerializer,
        body=CommentWrittenSerializer,
        problems=_PROBLEMS,
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        require_permission(own_account(request), OFFERS_EDIT)
        given = data_of(request, CommentWrittenSerializer)
        added = add_comment(context_of(request), offer_id=pk, **given)
        return Response(AddedSerializer({"id": added}).data, status=201)
