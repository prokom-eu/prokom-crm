"""One view for each thing that happens to a written offer."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.offers.api.answers import CHANGED, saved, with_mail
from apps.offers.api.incoming import (
    AcceptedSerializer,
    CopiedSerializer,
    MailWrittenSerializer,
    OfferChangeSerializer,
    OfferSendingSerializer,
    RejectedSerializer,
)
from apps.offers.api.outgoing import LinkSerializer, MailDraftSerializer
from apps.offers.application.commands import (
    accept_offer,
    copy_offer,
    make_link,
    mark_sent,
    reject_offer,
    send_mail,
    start_version,
)
from apps.offers.application.mailing import MailData, mail_draft
from apps.offers.permissions import OFFERS_EDIT, OFFERS_SEND
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import data_of, documented, own_account
from core.auth.api.serializers import EmptySerializer
from core.permissions.api.permissions import RequirePermission

_PROBLEMS = (400, 401, 404)


class OfferSendingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_SEND

    @documented(
        "offer_mark_sent", CHANGED, body=OfferSendingSerializer, problems=_PROBLEMS, with_key=True
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, OfferSendingSerializer), context_of(request)
        return saved(self, request, pk, lambda: mark_sent(ctx, offer_id=pk, **with_mail(given)))


class OfferLinkView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_SEND

    @documented("offer_make_link", LinkSerializer, body=EmptySerializer, problems=(401, 404, 409))
    def post(self, request: Request, pk: UUID, number: int) -> Response:
        """The address for the customer, the same one every time."""
        data_of(request)
        address = make_link(context_of(request), offer_id=pk, number=number)
        return Response(LinkSerializer({"address": address}).data)


class OfferMailView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_SEND

    @documented("offer_mail_draft", MailDraftSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID, number: int) -> Response:
        """What to start from, and the mails of this version that are already out."""
        return Response(MailDraftSerializer(mail_draft(own_account(request), pk, number)).data)

    @documented(
        "offer_send_mail",
        AddedSerializer,
        body=MailWrittenSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID, number: int) -> Response:
        """Of a version that is already sent; the first mail may go together with the sending."""
        mail = MailData(**data_of(request, MailWrittenSerializer))
        added = send_mail(context_of(request), offer_id=pk, number=number, mail=mail)
        return Response(AddedSerializer({"id": added}).data, status=201)


class OfferVersionsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented(
        "offer_start_version",
        CHANGED,
        body=OfferChangeSerializer,
        problems=_PROBLEMS,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, OfferChangeSerializer), context_of(request)
        return saved(self, request, pk, lambda: start_version(ctx, offer_id=pk, **given))


class OfferAcceptingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_accept", CHANGED, body=AcceptedSerializer, problems=_PROBLEMS)
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, AcceptedSerializer), context_of(request)
        return saved(self, request, pk, lambda: accept_offer(ctx, offer_id=pk, **given))


class OfferRejectingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented("offer_reject", CHANGED, body=RejectedSerializer, problems=_PROBLEMS)
    def post(self, request: Request, pk: UUID) -> Response:
        given, ctx = data_of(request, RejectedSerializer), context_of(request)
        return saved(self, request, pk, lambda: reject_offer(ctx, offer_id=pk, **given))


class OfferCopyingView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented(
        "offer_copy",
        AddedSerializer,
        body=CopiedSerializer,
        problems=(*_PROBLEMS, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, CopiedSerializer)
        added = copy_offer(context_of(request), offer_id=pk, **given)
        return Response(AddedSerializer({"id": added}).data, status=201)
